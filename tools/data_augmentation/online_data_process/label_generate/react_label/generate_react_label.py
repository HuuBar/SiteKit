import os
import re
import time
from langchain_core.messages import HumanMessage,AIMessage
from threading import Lock

from tools.online_data_process.label_generate.config.language_config import LanguageConfig
from tools.online_data_process.label_generate.react_label.generators.api_label_generator import ApiReactLabelGenerator
from tools.online_data_process.label_generate.react_label.generators.qa_label_generator import QaReactLabelGenerator
from tools.online_data_process.label_generate.react_label.helpers import get_sub_task_info
from tools.online_data_process.utils.file_processor import FileProcessor


# 全局锁，用于线程安全的打印和文件写入
print_lock = Lock()


# 默认语言配置 - 可以在这里修改默认行为
LANGUAGE_CONFIG = LanguageConfig.BOTH


def safe_print(message):
    """线程安全的打印函数"""
    with print_lock:
        print(message)


def process_api_item(item, language_config=None):
    """处理API类型的item"""
    if language_config is None:
        language_config = LANGUAGE_CONFIG

    try:
        categories = item.get("categories", [])
        if not categories:
            safe_print("⚠️ 缺少categories字段")
            # 根据配置初始化对应的字段
            for lang in LanguageConfig.get_languages(language_config):
                item[f"react_label_{lang}"] = []
            return

        languages = LanguageConfig.get_languages(language_config)

        for language in languages:
            safe_print(f"📝 处理API类型 - {language.upper()}")
            if categories[0] == "如何查看、修改Wi-Fi名称和密码" or categories[0] == "如何修改登录密码":
                react_label_generator = QaReactLabelGenerator()
                react_label = react_label_generator.react_label_for_qa_without_tool(categories, language)
                item[f"react_label_{language}"] = react_label
            else:
                # 获取对应语言的子任务信息和历史
                sub_task_info = get_sub_task_info(item.get(f"intent_label_{language}", {}))
                history = item.get(f"history_{language}", [])

                # 生成react_label
                react_label_generator = ApiReactLabelGenerator()
                react_label = react_label_generator.retry_react_label_for_api(sub_task_info, history, categories, language)
                item[f"react_label_{language}"] = react_label

    except Exception as e:
        safe_print(f"❌ 处理API类型item失败: {e}")
        # 出错时也要初始化对应字段
        for lang in LanguageConfig.get_languages(language_config):
            item[f"react_label_{lang}"] = []


def process_qa_item(item, language_config=None):
    """处理QA类型的item"""
    if language_config is None:
        language_config = LANGUAGE_CONFIG

    react_label_generator = QaReactLabelGenerator()

    try:
        categories = item.get("categories", [])
        if not categories:
            safe_print("⚠️ 缺少categories字段")
            # 根据配置初始化对应的字段
            for lang in LanguageConfig.get_languages(language_config):
                item[f"react_label_{lang}"] = []
            return

        languages = LanguageConfig.get_languages(language_config)

        for language in languages:
            safe_print(f"📝 处理QA类型 - {language.upper()}")
            react_label = react_label_generator.react_label_for_qa(categories, language)
            item[f"react_label_{language}"] = react_label

    except Exception as e:
        safe_print(f"❌ 处理QA类型item失败: {e}")
        # 出错时也要初始化对应字段
        for lang in LanguageConfig.get_languages(language_config):
            item[f"react_label_{lang}"] = []


def process_file_wrapper(input_file: str, output_file: str, error_file: str, language_config: any, processor: FileProcessor):
    """单文件处理包装器"""
    
    # 1. 定义闭包
    def process_item(item: dict) -> tuple[bool, dict]:
        try:
            # 判断类型（优先使用英语的intent_label，如果没有则使用阿拉伯语的）
            sub_task_info = get_sub_task_info(item.get("intent_label_en", {}))
            if not sub_task_info:
                sub_task_info = get_sub_task_info(item.get("intent_label_ar", {}))

            intent = sub_task_info.get("intent", "")

            if intent == "QA":
                process_qa_item(item, language_config)
            elif intent == "API":
                process_api_item(item, language_config)
            else:
                processor.safe_print(f"⚠️ 未知任务类型: {intent}")
                # 根据配置初始化对应的字段
                for lang in LanguageConfig.get_languages(language_config):
                    item[f"react_label_{lang}"] = []

            return True, item

        except Exception as e:
            # 即使出错也保存原始item
            for lang in LanguageConfig.get_languages(language_config):
                item[f"react_label_{lang}"] = []

            item["error_reason"] = f"处理异常: {str(e)}"
            # 返回 False，分流到 error_xxx.jsonl 中
            return False, item

    try:
        # 2. 调用底层并发引擎，传入闭包函数
        success_count, error_count = processor.process_single_file(
            input_file=input_file,
            output_file=output_file,
            error_file=error_file,
            process_item_func=process_item,
            max_workers=4
        )
        return f"✅ 成功: {os.path.basename(input_file)} (成功:{success_count}, 失败:{error_count})"
    except Exception as e:
        return f"❌ 失败: {os.path.basename(input_file)} - {str(e)}"


def process_batch_files(language_config=None):
    """批量处理文件主入口"""
    if language_config is None:
        language_config = LANGUAGE_CONFIG

    processor = FileProcessor()

    input_dir = r"D:\work\MBB_有网\补充数据_新增场景\2 check_for_intent_label\correct"
    output_dir = os.path.join(os.path.dirname(input_dir), "generate_react_label")
    os.makedirs(output_dir, exist_ok=True)

    # 1. 获取所有需要处理的文件
    # input_files = processor.get_unprocessed_files(
    #     input_dir=input_dir, 
    #     output_dir=output_dir, 
    #     file_ext=('.json', '.jsonl'), 
    #     suffix='' 
    # )
    input_files = ["如何修改CPE的 IP 地址_checked_checked.jsonl_correct_data.json"]

    if not input_files:
        processor.safe_print("⚠️ 没有需要处理的文件。")
        return

    # 2. 准备批处理任务参数
    file_tasks = []
    for filename in input_files:
        if filename.startswith("error_"):
            continue

        input_file = os.path.join(input_dir, filename)
        base_name, _ = os.path.splitext(filename)
        # 统一输出格式为 .jsonl
        output_file = os.path.join(output_dir, f"{base_name}.jsonl")
        error_file = os.path.join(output_dir, f"error_{base_name}.jsonl")

        file_tasks.append((input_file, output_file, error_file, language_config, processor))

    # 3. 启动多文件并发处理
    processor.process_batch_files(
        file_tasks=file_tasks, 
        process_file_func=process_file_wrapper, 
        max_workers=3
    )

if __name__ == '__main__':
    # 调用示例: 指定需要生成的label类型
    # process_batch_files(LanguageConfig.EN_ONLY)  # 只生成英语
    # process_batch_files(LanguageConfig.AR_ONLY)  # 只生成阿拉伯语
    process_batch_files(LanguageConfig.BOTH)     # 生成两种语言
