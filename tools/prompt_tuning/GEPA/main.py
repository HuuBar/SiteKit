import os

from config import HTTP_PROXY, QWEN_MODEL
from llm.request_llm import RequestLLM
from optimize.gepa import GEPAOpt
from optimize.judge import SubTaskJudge
from prompt.intent_prompt import INTENT_PROMPT


def gepa_run(dataset_folder: str):
    subtask_judge = SubTaskJudge(
        llm=RequestLLM(temperature=0)
    )
    optimizer = GEPAOpt(
        subtask_judge=subtask_judge,
        target_prompt=INTENT_PROMPT,
        qwen_target_model=QWEN_MODEL,
    )
    optimizer.run(dataset_folder)


def gepa_test(input_path: str, output_en: str, output_ar: str, prompt=INTENT_PROMPT, model=QWEN_MODEL):
    judge_llm = RequestLLM(temperature=0)
    optimizer = GEPAOpt(
        subtask_judge=SubTaskJudge(llm=judge_llm),
        target_prompt=prompt,
        target_model=model,
    )
    test_en, test_ar = optimizer.initial_testset(input_path)
    optimizer.test(test_set=test_en, output_path=output_en)
    optimizer.test(test_set=test_ar, output_path=output_ar, trans=True)


if __name__ == '__main__':
    os.environ["NO_PROXY"] = ""
    os.environ["http_proxy"] = HTTP_PROXY
    os.environ["https_proxy"] = HTTP_PROXY

    dataset_folder = "..."

    # run GEPA optimize
    gepa_run(dataset_folder)

    # evaluate optimized prompt
    test_folder = "..."
    input_path = os.path.join(test_folder, "xxx.json")
    output_en = os.path.join(test_folder, "xxx_EN.xlsx")
    output_ar = os.path.join(test_folder, "xxx_AR.xlsx")
    gepa_test(input_path, output_en, output_ar)
