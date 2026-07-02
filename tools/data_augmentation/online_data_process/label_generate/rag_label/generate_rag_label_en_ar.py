import os
from threading import Lock

from tools.online_data_process.label_generate.rag_label.processors.rag_label_processor import RagLabelProcessor
from tools.online_data_process.utils.file_processor import FileProcessor

# 全局锁，用于线程安全的打印和文件写入
print_lock = Lock()

def safe_print(message):
    """线程安全的打印函数"""
    with print_lock:
        print(message)

def process_file_wrapper(input_file: str, output_file: str, error_file: str, processor: FileProcessor):
    """文件处理包装器"""
    try:
        success_count, error_count = processor.process_single_file(
            input_file=input_file,
            output_file=output_file,
            error_file=error_file,
            process_item_func=RagLabelProcessor.process_item_by_first_category,
            max_workers=4  
        )
        return f"✅ 成功: {os.path.basename(input_file)} (成功:{success_count}, 失败:{error_count})"
    except Exception as e:
        return f"❌ 失败: {os.path.basename(input_file)} - {str(e)}"


def process_batch_files():
    """批量处理文件"""
    processor = FileProcessor()
    input_dir = r""
    output_dir = os.path.join(os.path.dirname(input_dir), "generate_rag_label_en_ar")
    os.makedirs(output_dir, exist_ok=True)

    # 1. 扫描所有需要处理的文件
    files_to_process = processor.get_unprocessed_files(
        input_dir=input_dir, 
        output_dir=output_dir, 
        file_ext=('.json', '.jsonl'), 
        suffix='' 
    )

    if not files_to_process:
        processor.safe_print("⚠️ 没有需要处理的文件。")
        return

    # 2. 准备参数
    file_tasks = []
    for filename in files_to_process:
        # 排除已经是错误日志的文件
        if filename.startswith("error_"):
            continue

        input_file = os.path.join(input_dir, filename)
        base_name, _ = os.path.splitext(filename)

        # 统一输出格式为 .jsonl
        output_file = os.path.join(output_dir, f"{base_name}.jsonl")
        error_file = os.path.join(output_dir, f"error_{base_name}.jsonl")
        file_tasks.append((input_file, output_file, error_file, processor))

    # 3. 启动多文件并发处理, 最多使用3个线程
    processor.process_batch_files(
        file_tasks=file_tasks, 
        process_file_func=process_file_wrapper, 
        max_workers=3 
    )


if __name__ == '__main__':
    process_batch_files()     # 生成两种语言
