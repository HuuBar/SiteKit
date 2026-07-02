import json
import pandas as pd
import os
import logging

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import BaseMessage

from tools.online_data_process.label_generate.config.config import LOG_LEVEL
from tools.online_data_process.utils.file_processor import FileProcessor
from tools.online_data_process.utils.langchain_message_adapter import message_to_dict, message_to_str, dict_to_message
from tools.online_data_process.utils.llm.request_llm import RequestLLM
from prompt import INTENT_PROMPT


logging.basicConfig(level=LOG_LEVEL)
logger = logging.getLogger(__name__)


class IntentGenerator:
    def __init__(
        self,
        llm: RequestLLM,
        intent_prompt: str = INTENT_PROMPT,
    ) -> None:
        self.llm = llm
        self.intent_prompt = intent_prompt

    def run(self, query: str, history: list[BaseMessage] = None) -> str:
        history_str = "无"
        if history:
            history_str = ""
            for hist in history:
                history_str += (message_to_str(hist) + "\n")
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", self.intent_prompt),
            ("human", "问题: {input}\n输出:\n"),
        ])
        prompt_value = prompt_template.invoke({
            "history": history_str,
            "input": query,
        })
        messages = [message_to_dict(msg) for msg in prompt_value.to_messages()]
        return self.llm.get_response(messages)


def check_data(data):
    """检查dict中是否包含 翻译次数已达上限"""
    if "翻译次数已达上限" in str(data):
        return False
    else:
        return True


def apply_intent(input_path: str, output_path: str):
    llm = RequestLLM(temperature=0.2)
    ig = IntentGenerator(llm=llm)
    processor = FileProcessor()
    dataset = processor.load_json_data(input_path)

    success_data = []
    error_data = []
    for data in dataset:
        if not check_data(data):
            # 校验失败
            print("跳过 翻译次数已达上限 数据")
            error_data.append(data)
            continue

        # 删掉intent_label_cn属性
        data.pop("intent_label_cn", None)

        query = data.get("query_en")
        history = data.get("history_en")
        memory = [dict_to_message(h) for h in history] if history else []
        try:
            intent = ig.run(query=query, history=memory)
            data["intent_label_en"] = json.loads(intent)
            success_data.append(data)
        except Exception as e:
            logger.error(f"parse error for\n{query}\n{intent}: {e}")
    df = pd.DataFrame(success_data)
    df.to_json(output_path, orient='records', indent=4, force_ascii=False)
    # 创建带 error 前缀的新路径
    dir_name = os.path.dirname(output_path)
    file_name = os.path.basename(output_path)
    error_output_path = os.path.join(dir_name, f"error_{file_name}")
    error_df = pd.DataFrame(error_data)
    error_df.to_json(error_output_path, orient='records', indent=4, force_ascii=False)


def filter_files(all_files:list, output_dir):
    # 自动扫描JSON文件，并过滤已处理的文件
    files = []
    skipped_files = []
    check_dir = os.path.join(output_dir, "pass")

    for file in all_files:
        filename, ext = os.path.splitext(file)
        checked_file = f"{filename}{ext}"
        checked_file_path = os.path.join(check_dir, checked_file)

        if os.path.exists(checked_file_path):
            skipped_files.append(file)
        else:
            files.append(file)

    print(f"总共找到 {len(all_files)} 个文件")
    print(f"需要处理: {len(files)} 个文件")
    print(f"已跳过: {len(skipped_files)} 个文件")

    if skipped_files:
        print("跳过的文件列表:")
        for file in skipped_files:
            print(f"  - {file}")
    return files

if __name__ == '__main__':
    input_dir = r"D:\work\MBB_有网\补充数据_新增场景\3 translate_quality_check"
    output_dir = os.path.join(os.path.dirname(input_dir), "add_intent_label")
    os.makedirs(output_dir, exist_ok=True)
    files = [f for f in os.listdir(input_dir) if os.path.isfile(os.path.join(input_dir, f))]
    files = filter_files(files, output_dir)

    for file in files:
        input_file = os.path.join(input_dir, file)
        output_file = os.path.join(output_dir, file)
        apply_intent(input_file, output_file)
