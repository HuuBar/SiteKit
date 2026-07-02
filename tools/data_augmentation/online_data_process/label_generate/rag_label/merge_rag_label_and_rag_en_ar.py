import os
from tools.online_data_process.utils.file_processor import FileProcessor


def join_rag_label_and_rag_en_ar(rag_label, rag):
    """拼接rag_label和rag，去重后保持原有结构"""

    # Guard语句处理边界情况
    if not rag_label and not rag:
        return {}
    if not rag_label:
        return rag
    if not rag:
        return rag_label

    return {
        "knowledge": _merge_knowledge(rag_label, rag),
        "tools": _merge_tools(rag_label, rag)
    }


def _merge_knowledge(rag_label: dict, rag: dict) -> dict:
    """合并knowledge字段"""
    result = {}

    # 添加rag_label的knowledge
    knowledge_label = rag_label.get("knowledge", {})
    if isinstance(knowledge_label, dict):
        result.update(knowledge_label)

    # 添加/合并rag的knowledge
    knowledge_rag = rag.get("knowledge", {})
    if isinstance(knowledge_rag, dict):
        for key, value in knowledge_rag.items():
            result[key] = _merge_knowledge_value(result.get(key), value)

    return result


def _merge_knowledge_value(existing: str, new: str) -> str:
    """合并单个knowledge值"""
    if existing and existing != new:
        return f"{existing}\n{new}"
    return new or existing


def _merge_tools(rag_label: dict, rag: dict) -> list:
    """合并tools字段并去重"""
    result = []
    seen_tool_names = set()

    # 添加rag_label的tools
    for tool in rag_label.get("tools", []):
        if _try_add_tool(tool, result, seen_tool_names):
            continue

    # 添加rag的tools
    for tool in rag.get("tools", []):
        _try_add_tool(tool, result, seen_tool_names)

    return result


def _try_add_tool(tool: dict, result: list, seen_names: set) -> bool:
    """尝试添加工具，如果成功返回True"""

    if not isinstance(tool, dict):
        return False

    # 从function.name提取工具名
    tool_name = _extract_tool_name(tool)

    if tool_name:
        if tool_name not in seen_names:
            result.append(tool)
            seen_names.add(tool_name)
            return True
        return False  # 工具已存在，不添加

    # 非标准格式，检查完全相同性
    if tool not in result:
        result.append(tool)
        return True

    return False


def _extract_tool_name(tool: dict) -> str:
    """从工具中提取名称"""
    return tool.get("function", {}).get("name", "")


def process_file_wrapper(input_file: str, output_file: str, error_file: str, rag_file: str, processor: FileProcessor):
    """单文件处理包装器"""
    try:
        # 1. 提前读取并构建当前文件专属的 RAG 字典库
        processor.safe_print(f"📖 正在预加载 RAG 参照文件: {os.path.basename(rag_file)}")
        rag_file_data = processor.load_json_data(rag_file)

        rag_data_dict = {}
        for item in rag_file_data:
            history_en = item.get("history_en", [])
            query_en = item.get("query_en", "")
            if history_en:
                query_en += history_en[0].get("content", "")

            if query_en:
                rag_data_dict[query_en] = {
                    "rag_en": item.get("rag_en", {}),
                    "rag_ar": item.get("rag_ar", {})
                }

        processor.safe_print(f"📖 读取RAG数据: {len(rag_data_dict)} 条")

        # 2. 闭包函数：让单条处理逻辑可以随时访问上面构建好的 rag_data_dict
        def process_item(item: dict) -> tuple[bool, dict]:
            try:
                # 提取匹配用的 key
                history_en = item.get("history_en", [])
                query_en = item.get("query_en", "")
                if history_en:
                    query_en += history_en[0].get("content", "")

                # 去字典库里查询匹配项
                rag_en_ar = rag_data_dict.get(query_en, {})

                # 拼接去重并替换
                for lang in ["en", "ar"]:
                    rag_label_lang = item.get(f"rag_label_{lang}", {})
                    item[f"rag_{lang}"] = join_rag_label_and_rag_en_ar(
                        rag_label_lang, 
                        rag_en_ar.get(f"rag_{lang}", {})
                    )
                    if f"rag_label_{lang}" in item:
                        item.pop(f"rag_label_{lang}")
                return True, item

            except Exception as e:
                item["error_reason"] = f"合并字典失败: {str(e)}"
                return False, item

        # 3. 并发处理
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


def process_batch_files():
    """批量处理文件"""
    processor = FileProcessor()
    
    input_dir = r"D:\work\MBB_有网_测试\react测试\全量测试\0228_模糊单意图_更新prompt\generate_rag_label_en_ar"
    rag_dir = r"D:\work\MBB_有网_测试\react测试\全量测试\0228_模糊单意图_更新prompt\1 模糊单意图数据处理"
    output_dir = os.path.join(os.path.dirname(input_dir), "merge_rag_en_ar")
    os.makedirs(output_dir, exist_ok=True)

    # 1. 扫描所有的 input 文件
    all_input_files = [f for f in os.listdir(input_dir) if f.endswith(('.json', '.jsonl'))]
    # 假设 rag_files 和 input_files 的文件名完全一致
    file_tasks = []
    skipped_count = 0

    for filename in all_input_files:
        # 过滤掉已经是错误日志的文件
        if filename.startswith("error_"):
            continue

        base_name, _ = os.path.splitext(filename)
        output_file = os.path.join(output_dir, f"{base_name}.jsonl")

        # 2. 逐个检查该文件是否已处理
        if os.path.exists(output_file):
            skipped_count += 1
            continue

        input_file = os.path.join(input_dir, filename)
        error_file = os.path.join(output_dir, f"error_{base_name}.jsonl")
        rag_file = os.path.join(rag_dir, filename) 
        if not os.path.exists(rag_file):
            processor.safe_print(f"⚠️ 找不到对应的 RAG 文件，跳过: {rag_file}")
            continue

        file_tasks.append((input_file, output_file, error_file, rag_file, processor))

    processor.safe_print(f"🔍 扫描完毕 | 需处理: {len(file_tasks)} 个 | 已跳过: {skipped_count} 个")

    if not file_tasks:
        return

    # 3. 启动多文件并发处理
    processor.process_batch_files(
        file_tasks=file_tasks, 
        process_file_func=process_file_wrapper, 
        max_workers=2 
    )


if __name__ == '__main__':
    process_batch_files()
