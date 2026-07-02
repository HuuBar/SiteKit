from tools.online_data_process.utils.file_processor import FileProcessor
from tools.online_data_process.utils.translate.translate_api import tranlate_cn_2_ar, tranlate_cn_2_en, tranlate_en_2_ar
import os


def check_query_en(query_cn, query_en):
    return tranlate_cn_2_en(query_cn, query_en) if query_cn else ""


def check_query_ar(query_ori, query_ar, ori_lang):
    if not query_ori:
        return ""
    if ori_lang == "en":
        return tranlate_en_2_ar(query_ori, query_ar)
    elif ori_lang == "cn":
        return tranlate_cn_2_ar(query_ori, query_ar)
    return ""


def check_for_history_en(history_cn, history_en):
    res = []
    for index, item in enumerate(history_cn):
        content_cn = item.get("content", "")
        # 修复IndexError：安全获取对应的英文内容
        content_en = ""
        if index < len(history_en):
            content_en = history_en[index].get("content", "")

        en_content = tranlate_cn_2_en(content_cn, content_en)
        res.append({
            "role": item["role"],
            "content": en_content
        })
    return res


def check_for_history_ar(history_ori, history_ar, ori_lang):
    res = []
    for index, item in enumerate(history_ori):
        content_ori = item.get("content", "")
        # 修复IndexError：安全获取对应的阿拉伯语内容
        content_ar = ""
        if index < len(history_ar):
            content_ar = history_ar[index].get("content", "")

        if ori_lang == "en":
            ar_content = tranlate_en_2_ar(content_ori, content_ar)
        elif ori_lang == "cn":
            ar_content = tranlate_cn_2_ar(content_ori, content_ar)
        else:
            ar_content = ""

        res.append({
            "role": item["role"],
            "content": ar_content
        })
    return res


def check_translation_quality(item):
    """
    校验翻译质量，检查是否包含"翻译次数已达上限"
    返回: (is_valid: bool, error_fields: list)
    """
    error_fields = []

    # 检查query_en
    query_en = item.get("query_en", "")
    if query_en and "翻译次数已达上限" in query_en:
        error_fields.append("query_en")

    # 检查query_ar
    query_ar = item.get("query_ar", "")
    if query_ar and "翻译次数已达上限" in query_ar:
        error_fields.append("query_ar")

    # 检查history_en
    history_en = item.get("history_en", [])
    for i, hist_item in enumerate(history_en):
        content = hist_item.get("content", "")
        if content and "翻译次数已达上限" in content:
            error_fields.append(f"history_en[{i}].content")

    # 检查history_ar
    history_ar = item.get("history_ar", [])
    for i, hist_item in enumerate(history_ar):
        content = hist_item.get("content", "")
        if content and "翻译次数已达上限" in content:
            error_fields.append(f"history_ar[{i}].content")

    is_valid = len(error_fields) == 0
    return is_valid, error_fields


def check_query(item):
    # 检查query
    query_cn = item.get("query_cn") or item.get("query", "")
    query_en = item.get("query_en", "")
    query_ar = item.get("query_ar", "")

    if query_cn:
        query_en = check_query_en(query_cn, query_en)
        query_ar = check_query_ar(query_cn, query_ar, "cn")
    else:
        query_ar = check_query_ar(query_en, query_ar, "en")

    item["query_cn"] = query_cn
    item["query_en"] = query_en
    item["query_ar"] = query_ar


def check_history(item):
    # 检查history
    history_cn = item.get("history_cn") or item.get("history", [])
    history_en = item.get("history_en", [])
    history_ar = item.get("history_ar", [])

    if history_cn:
        history_en = check_for_history_en(history_cn, history_en)
        history_ar = check_for_history_ar(history_cn, history_ar, "cn")
    else:
        history_ar = check_for_history_ar(history_en, history_ar, "en")
    item["history_cn"] = history_cn
    item["history_en"] = history_en
    item["history_ar"] = history_ar


def check_for_history_ar_for_qa2api(history_ori, history_ar, ori_lang):
    res = []
    for index, item in enumerate(history_ori):
        if index == 0:
            content_ori = item.get("content", "")
            # 修复IndexError：安全获取对应的阿拉伯语内容
            content_ar = ""
            if index < len(history_ar):
                content_ar = history_ar[index].get("content", "")

            if ori_lang == "en":
                ar_content = tranlate_en_2_ar(content_ori, content_ar)
            elif ori_lang == "cn":
                ar_content = tranlate_cn_2_ar(content_ori, content_ar)
            else:
                ar_content = ""

            res.append({
                "role": item["role"],
                "content": ar_content
            })
        else:
            # 使用的是history_ar的信息
            ar_content = history_ar[index].get("content", "")
            res.append({
                "role": item["role"],
                "content": ar_content
            })
    return res


def check_history_for_qa2api(item):
    # 检查history
    history_cn = item.get("history_cn") or item.get("history", [])
    history_en = item.get("history_en", [])
    history_ar = item.get("history_ar", [])

    if history_cn:
        history_en = check_for_history_en(history_cn, history_en)
        history_ar = check_for_history_ar_for_qa2api(history_cn, history_ar, "cn")
    else:
        history_ar = check_for_history_ar_for_qa2api(history_en, history_ar, "en")
    item["history_cn"] = history_cn
    item["history_en"] = history_en
    item["history_ar"] = history_ar


def process_item(item):
    # 检查query
    check_query(item)
    # 检查history
    check_history(item)
    is_valid, error_fields = check_translation_quality(item)
    return is_valid, error_fields


def process_file_wrapper(input_file: str, output_file: str, error_file: str, processor: FileProcessor):
    """适配 FileProcessor.process_batch_files 的单文件处理包装器"""
    try:
        success_count, error_count = processor.process_single_file(
            input_file=input_file,
            output_file=output_file,
            error_file=error_file,
            process_item_func=process_item,
            max_workers=8
        )
        return f"✅ 成功处理: {os.path.basename(input_file)} (成功:{success_count}, 失败:{error_count})"
    except Exception as e:
        return f"❌ 处理失败: {os.path.basename(input_file)} - {str(e)}"


def process_batch_files():
    """批量处理文件"""
    processor = FileProcessor()
    
    input_dir = r"D:\work\MBB_有网\补充数据_新增场景\新增2\translate"
    output_dir = os.path.join(os.path.dirname(input_dir), "translate_quality_check")
    os.makedirs(output_dir, exist_ok=True)

    # 1. 自动扫描JSON文件 (自动跳过已存在的 _checked.jsonl)
    files_to_process = processor.get_unprocessed_files(
        input_dir=input_dir,
        output_dir=output_dir,
        suffix='_checked',
    )

    if not files_to_process:
        processor.safe_print("⚠️ 没有需要处理的文件。")
        return

    # 2. 准备批处理任务参数
    file_tasks = []
    for filename in files_to_process:
        input_file = os.path.join(input_dir, filename)
        base_name, _ = os.path.splitext(filename)
        
        # 统一输出为 .jsonl 格式
        output_file = os.path.join(output_dir, f"{base_name}_checked.jsonl")
        error_file = os.path.join(output_dir, f"error_{base_name}_checked.jsonl")
        
        file_tasks.append((input_file, output_file, error_file, processor))

    # 3. 启动多文件并发处理 (File级并发)
    processor.process_batch_files(
        file_tasks=file_tasks, 
        process_file_func=process_file_wrapper, 
        max_workers=3
    )

if __name__ == "__main__":
    process_batch_files()
