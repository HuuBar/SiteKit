import json
import string
import logging
import pandas as pd

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage


from tools.online_data_process.utils.langchain_message_adapter import message_to_dict, message_to_str, dict_to_message


from tools.online_data_process.utils.llm.request_llm import RequestLLM
from tools.online_data_process.utils.tool_data import ToolData

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ReactJudge:
    def __init__(
        self,
        llm: RequestLLM,
        tool_data: ToolData,
        judge_prompt: str,
    ) -> None:
        self.llm = llm
        self.tool_data = tool_data
        self.judge_prompt = judge_prompt

    def get_trace(self, data: dict, lang: str, use_intent: bool, tool_info: list, tool_names: list, answer: list):
        react_data = data.get(f"react_label_{lang}", [])
        if len(react_data) < 1:
            return "", ""
        if len(react_data) == 1:
            trace = ""
            final_answer = react_data[0].get("content", {}).get("final_answer", "")
            answer.append(final_answer)
            if final_answer:
                trace = f"No Tool Call, Final answer: {final_answer}"
            return trace, ""
        try:
            category = data.get("categories")[0]
            if (not category) or (category in ["None", "unknown", "_Exception"]):
                return "", "Category Error"
            query = data.get(f"query_{lang}")
            history = data.get(f"history_{lang}", [])
            memory = [dict_to_message(h) for h in history] + [HumanMessage(content=query)]
            conversation = "\n".join([message_to_str(msg) for msg in memory])
            if use_intent:
                conversation = data.get(f"intent_label_{lang}").get("task_decomposition")[0].get("sub_task")
            trace = f"User Conversation:\n{conversation}\n\n"
            for idx, step in enumerate(react_data[:-1]):
                thought = step.get("content").get("thought")
                tool_name = step.get("content").get("tool_name")
                tool_args = step.get("content").get("args")
                tool_info.append({"name": tool_name, "args": tool_args})
                tool_args = json.dumps(tool_args, ensure_ascii=False) if isinstance(tool_args, dict) else tool_args
                tool_result = step.get("content").get("tool_result")
                trace += f"Tool Call step{idx + 1}:\n"
                trace += (f"thought: {thought}\ntool_name: {tool_name}\ntool_args: {tool_args}"
                          f"\ntool_result: {tool_result}\n\n")
                if tool_name and tool_name not in tool_names:
                    tool_names.append(tool_name)
            final_answer = react_data[-1].get("content").get("final_answer")
            answer.append(final_answer)
            trace += f"Final answer: {final_answer}"
            return trace, ""
        except Exception as e:
            return "", f"Input Data Error: {str(e)}"

    def run(self, data: dict, lang: str = "en", use_intent: bool = False) -> dict:
        res = True
        explanation = []
        tool_info = []
        tool_names = []
        answer = []
        trace, errmsg = self.get_trace(data, lang, use_intent, tool_info, tool_names, answer)
        if errmsg:
            return {"result": False, "explanation": errmsg}
        if not trace:
            return {"result": True, "explanation": ""}
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", self.judge_prompt),
            ("human", "Here is the execution trace to evaluate:\n{trace}\n\nEvaluate it now."),
        ])
        tool_desc = [self.tool_data.get_tool_description(name) for name in tool_names]
        prompt_value = prompt_template.invoke({
            "utils": "".join(tool_desc),
            "trace": trace,
        })
        try:
            messages = [message_to_dict(msg) for msg in prompt_value.to_messages()]
            response = json.loads(self.llm.get_response(messages))
            res = (response.get("tool_use_correctness", "").lower() == "pass") and \
                            (response.get("tool_arguments_validity", "").lower() == "pass") and \
                            (response.get("final_answer_quality", "").lower() == "pass")
            if not res:
                explanation.append(response.get("explanation", ""))
            if not self.args_check(tool_info):
                res = False
                explanation.append("Tool name or args are invalid.")
            lang_check_errmsg = self.lang_check(answer[0] if answer else "", lang)
            if lang_check_errmsg:
                res = False
                explanation.append(lang_check_errmsg)
        except Exception as e:
            res = False
            explanation.append(f"LLM Response Error: {str(e)}")
        return {"result": res, "explanation": "\n".join(explanation)}

    def args_check(self, tool_info: list[dict]) -> bool:
        tool_map = self.tool_data.tool_map
        for tool in tool_info:
            name = tool.get("name")
            if name not in tool_map:
                return False
            args = tool.get("args")
            if isinstance(args, dict):
                for k, _ in args.items():
                    if k not in tool_map.get(name).get(self.tool_data.tool_param_key):
                        return False
        return True

    def lang_check(self, answer: str, lang: str, en_threshold: float = 0.8, ar_threshold: float = 0.5) -> str:
        total_chars = 0
        if lang in ["en", "EN"]:
            allowed_chars = set(string.ascii_letters + string.digits + string.punctuation + " " + "、，。''"？")
            english_chars = 0
            for char in answer:
                total_chars += 1
                if char in allowed_chars:
                    english_chars += 1
            if total_chars == 0:
                return "当前 Answer 为空"
            english_ratio = english_chars / total_chars
            if english_ratio < en_threshold:
                return f"当前 Answer 中英语比例低于阈值{en_threshold}"
        elif lang in ["ar", "AR"]:
            arabic_chars = 0
            for char in answer:
                if char.isspace():
                    continue
                total_chars += 1
                code_point = ord(char)
                # 常见阿语 Unicode 区间：0600–06FF, 0750–077F, 08A0–08FF, FB50–FDFF, FE70–FEFF
                is_arabic = (
                    (0x0600 <= code_point <= 0x06FF) or
                    (0x0750 <= code_point <= 0x077F) or
                    (0x08A0 <= code_point <= 0x08FF) or
                    (0xFB50 <= code_point <= 0xFDFF) or
                    (0xFE70 <= code_point <= 0xFEFF) or
                    (0x1EE00 <= code_point <= 0x1EEFF)
                )
                if is_arabic or (char in string.digits):
                    arabic_chars += 1
            if total_chars == 0:
                return "当前 Answer 为空"
            arabic_ratio = arabic_chars / total_chars
            if arabic_ratio < ar_threshold:
                return f"当前 Answer 中阿拉伯语比例低于阈值{ar_threshold}"
        return ""
