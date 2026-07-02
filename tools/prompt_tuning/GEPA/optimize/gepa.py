import os
import json
import time
import random
import logging
import dspy
import litellm
import pandas as pd

from tqdm import tqdm
from dspy.teleprompt.gepa import GEPA
from dspy.teleprompt.gepa.gepa_utils import ScoreWithFeedback

from config import *
from utils import dict_to_message, message_to_str, translate_ar
from llm.request_llm import RequestLLM
from llm.lite_custom import LiteCustomLLM
from optimize.judge import SubTaskJudge
from prompt.intent_prompt import INTENT_PROMPT

logging.basicConfig(level=LOG_LEVEL)
logger = logging.getLogger(__name__)
litellm.ssl_verify = False


class IntentRewrite(dspy.Signature):
    history = dspy.InputField(desc="历史对话记录")
    question = dspy.InputField(desc="用户问题")
    output = dspy.OutputField()


class SubtaskJudge(dspy.Signature):
    gold_subtask = dspy.InputField()
    pred_subtask = dspy.InputField()
    output = dspy.OutputField()


class RateLimitLM(dspy.LM):
    def __init__(
        self,
        model,
        max_retries: int = 10,
        retry_delay: int = 10,
        **kwargs
    ) -> None:
        super().__init__(model, **kwargs)
        self.max_retries = max_retries
        self.retry_delay = retry_delay

    def __call__(self, prompt=None, messages=None, **kwargs):
        retry = 0
        while True:
            try:
                return super().__call__(prompt=prompt, messages=messages, **kwargs)
            except Exception as e:
                if "auth" in str(e).lower():
                    raise e
                logger.warning(f"[RateLimitLM] {str(e)}")
                retry += 1
                if retry > self.max_retries:
                    logger.error("[RateLimitLM] Max retries exceeded.")
                    raise e
                time.sleep(self.retry_delay)


class GEPAOpt:
    def __init__(
        self,
        subtask_judge: SubTaskJudge,                # subtask评估模块
        custom_target_llm: RequestLLM = None,       # 自定义 优化目标LLM (与qwen_target_model二选一)
        custom_reflect_llm: RequestLLM = None,      # 自定义 反思LLM (与dashscope/qwen-max二选一)
        qwen_target_model: str = QWEN_MODEL,        # Qwen 优化目标LLM
        target_prompt: str = INTENT_PROMPT,         # 优化目标Prompt
        num_threads: int = 4,                       # 优化程序并行数
        history_size: int = 3,                      # 最大历史记录缓存数
        trace_size: int = 100,                      # 最大执行轨迹缓存数
    ) -> None:
        self.num_threads = num_threads
        self.history_size = history_size
        self.trace_size = trace_size
        self.subtask_judge = subtask_judge
        self.target_prompt = target_prompt
        self.qwen_target_model = qwen_target_model
        self._initial_lm(custom_target_llm, custom_reflect_llm)

    def _initial_lm(self, custom_target, custom_reflect):
        if custom_target and custom_reflect:
            # custom llm setup
            target_llm = LiteCustomLLM(custom_target)
            reflect_llm = LiteCustomLLM(custom_reflect)
            litellm.custom_provider_map = [
                {"provider": "target-llm", "custom_handler": target_llm},
                {"provider": "reflect-llm", "custom_handler": reflect_llm},
            ]
            self.target_lm = dspy.LM("target-llm/target_llm", cache=False)
            self.reflect_lm = dspy.LM("reflect-llm/reflect_llm", cache=False)
        else:
            # qwen dashscope LLM setup
            self.target_lm = RateLimitLM(
                f"dashscope/{self.qwen_target_model}",
                api_base=QWEN_API_BASE_INTL,
                api_key=QWEN_API_KEY_INTL,
                temperature=0.1,
                enable_thinking=False,
                cache=False,
            )
            self.reflect_lm = RateLimitLM(
                "dashscope/qwen-max",
                api_base=QWEN_API_BASE,
                api_key=QWEN_API_KEY,
                temperature=0.7,
                cache=False,
            )
        dspy.configure(
            lm=self.target_lm,
            adapter=dspy.ChatAdapter(),
            num_threads=self.num_threads,
            max_history_size=self.history_size,
            max_trace_size=self.trace_size,
        )

    def initial_dataset(self, folder: str, split_ratio: float = 0.7):
        """
        构建 train & validate 数据集 for EN and AR
        """
        input_data = []
        for dirpath, _, filenames in os.walk(folder):
            for filename in filenames:
                input_file = os.path.join(dirpath, filename)
                with open(input_file, "r", encoding="utf-8-sig") as file:
                    input_data += json.load(file)
        num = len(input_data)
        train_split_en = []
        train_split_ar = []
        for data in input_data:
            example_en = dspy.Example(
                question=data["query_en"],
                history="\n".join([message_to_str(s) for s in [dict_to_message(h) for h in data["history_en"]]]),
                output=json.dumps(data["intent_label_en"], ensure_ascii=False),
            ).with_inputs("question", "history")
            example_ar = dspy.Example(
                question=data["query_ar"],
                history="\n".join([message_to_str(s) for s in [dict_to_message(h) for h in data["history_ar"]]]),
                output=json.dumps(data["intent_label_ar"], ensure_ascii=False),
            ).with_inputs("question", "history")
            train_split_en.append(example_en)
            train_split_ar.append(example_ar)
        random.Random(0).shuffle(train_split_en)
        random.Random(0).shuffle(train_split_ar)
        train_set = train_split_en[:int(split_ratio * num)] + train_split_ar[:int(split_ratio * num)]
        val_set = train_split_en[int(split_ratio * num):] + train_split_ar[int(split_ratio * num):]
        return train_set, val_set

    def initial_testset(self, file: str):
        """
        构建 test 数据集 for EN and AR
        """
        test_en = []
        test_ar = []
        if file.endswith("jsonl"):
            with open(file, "r", encoding="utf-8-sig") as file:
                input_data = [json.loads(line) for line in file]
        else:
            with open(file, "r", encoding="utf-8-sig") as file:
                input_data = json.load(file)
        
        for data in input_data:
            example_en = dspy.Example(
                question=data["query_en"],
                history="\n".join([message_to_str(s) for s in [dict_to_message(h) for h in data["history_en"]]]),
                output=json.dumps(data["intent_label_en"], ensure_ascii=False),
            ).with_inputs("question", "history")
            example_ar = dspy.Example(
                question=data["query_ar"],
                history="\n".join([message_to_str(s) for s in [dict_to_message(h) for h in data["history_ar"]]]),
                output=json.dumps(data["intent_label_ar"], ensure_ascii=False),
            ).with_inputs("question", "history")
            test_en.append(example_en)
            test_ar.append(example_ar)
        return test_en, test_ar

    def intent_rewrite_predict(self, prompt: str):
        return dspy.Predict(IntentRewrite.with_instructions(prompt))

    def intent_rewrite_metric(
        self,
        reference: dspy.Example,
        prediction: dspy.Prediction,
        trace=None,
        pred_name=None,
        pred_trace=None,
    ) -> ScoreWithFeedback:
        """
        意图识别输出评估模块，为 reflect_llm 提供反馈
        """

        score = 1.0
        feedbacks = []
        # parse json
        gold_res = json.loads(reference["output"])
        try:
            pred_res = json.loads(prediction.output)
        except Exception as e:
            return ScoreWithFeedback(score=0.0, feedback=f"Predict output not valid JSON: {str(e)}")
        # check language
        if pred_res.get("language").lower() != gold_res.get("language").lower():
            score = 0.0
            feedbacks.append(f"Wrong language: expected {gold_res.get('language')}, got {pred_res.get('language')}")
        # check task number
        gold_task = gold_res.get("task_decomposition", [])
        pred_task = pred_res.get("task_decomposition", [])
        gold_all_other = all(intent == "other" for intent in [task.get("intent").lower() for task in gold_task])
        num_equal = len(pred_task) == len(gold_task)
        if (not num_equal) and (not gold_all_other):
            score = 0.0
            feedbacks.append(
                f"Number of task in task_decomposition mismatch: expected {len(gold_task)}, got {len(pred_task)}"
            )
        # check intent & sub_task
        for i, (g, p) in enumerate(zip(gold_task, pred_task)):
            if p.get("intent").lower() != g.get("intent").lower():
                score = 0.0
                feedbacks.append(f"Mismatch task_num {i+1} intent: expected {g.get('intent')}, got {p.get('intent')}")
            if (not num_equal) or (g.get("intent").lower() == "other"):
                continue
            gold_subtask = g.get("sub_task")
            pred_subtask = p.get("sub_task")
            judge = self.subtask_judge.run(gold_subtask, pred_subtask)
            if not judge.get("accepted"):
                reason = judge.get("reason")
                score = 0.0
                feedbacks.append(
                    f"Mismatch task_num {i+1} sub_task rewrite.\n   \
                    Gold sub_task: {gold_subtask}\n                 \
                    Predicted sub_task: {pred_subtask}\n            \
                    Reason: {reason}"
                )
        return ScoreWithFeedback(score=score, feedback="\n".join(feedbacks) if feedbacks else "OK")

    def optimize(self, dataset: str, budget: str = "medium", batch_size: int = 3):
        """
        GEPA 自动优化流程
        """

        def eval_metric(reference: dspy.Example, prediction: dspy.Prediction, trace=None,):
            result = self.intent_rewrite_metric(reference, prediction, trace)
            return result["score"]
        # 准确率评分器
        evaluator = dspy.Evaluate(
            devset=val_set,
            metric=eval_metric,
            num_threads=self.num_threads,
            display_progress=True,
        )

        student = self.intent_rewrite_predict(self.target_prompt)
        train_set, val_set = self.initial_dataset(dataset)
        gepa = GEPA(
            metric=self.intent_rewrite_metric,
            auto=budget,
            reflection_lm=self.reflect_lm,
            reflection_minibatch_size=batch_size,
            num_threads=self.num_threads,
            track_stats=True,
            track_best_outputs=True,
        )
        optimized = gepa.compile(
            student=student,
            trainset=train_set,
            valset=val_set,
        )
        final_score = evaluator(optimized)
        return optimized, final_score

    def test(self, test_set: list[dspy.Example], output_path, trans: bool = False):
        res = []
        predictor = self.intent_rewrite_predict(self.target_prompt)
        for example in tqdm(test_set):
            try:
                predict = predictor(**example.inputs())
                metric_res = self.intent_rewrite_metric(example, predict)
                score = int(getattr(metric_res, "score", 0.0))
                feedback = getattr(metric_res, "feedback", str(metric_res))
                if trans and score == 0:
                    feedback = translate_ar(feedback)
                res.append({
                    "question": example.question if not trans else translate_ar(example.question),
                    "history": example.history,
                    "gold_intent": example.output,
                    "predicted_output": predict.output,
                    "score": int(score),
                    "feedback_reason": feedback
                })
            except Exception as e:
                res.append({
                    "question": example.question,
                    "history": example.history,
                    "gold_intent": example.output,
                    "predicted_output": "Exception",
                    "score": 0,
                    "feedback_reason": f"Error: {str(e)}"
                })
        df = pd.DataFrame(res)
        df.to_excel(output_path, index=False)

    def run(self, dataset_folder: str):
        opt, score = self.optimize(dataset=dataset_folder, budget="medium")
        logger.info(f"=== Optimized Instructions ===\n{opt.signature.instructions}")
        logger.info(f"=== Optimized Score ===\n{score}")

        detailed_results = {
            "candidates": [cand.signature.instructions for cand in opt.detailed_results.candidates],
            "val_scores": opt.detailed_results.val_aggregate_scores
        }
        with open("./pipeline/optimize/detailed_results.json", "w") as file:
            json.dump(detailed_results, file, indent=4, ensure_ascii=False)
