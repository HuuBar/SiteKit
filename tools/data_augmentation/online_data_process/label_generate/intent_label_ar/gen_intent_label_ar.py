from tools.online_data_process.utils.file_processor import FileProcessor
from tools.online_data_process.utils.translate.translate_api import tranlate_en_2_ar

import os
import concurrent.futures
from threading import Lock


# 用于线程安全的打印
print_lock = Lock()


def safe_print(message):
    """线程安全的打印函数"""
    with print_lock:
        print(message)


def process_item(item):
    try:
        task_decomposition_en = item["intent_label_en"]["task_decomposition"]
        task_decomposition_ar = []

        for task in task_decomposition_en:
            sub_task = task.get("sub_task", "")
            sub_task_ar = tranlate_en_2_ar(sub_task)

            if sub_task_ar == "翻译次数已达上限":
                return True  # 返回错误标志

            task_decomposition_ar.append({
                "task_num": task["task_num"],
                "intent": task["intent"],
                "sub_task": sub_task_ar
            })

        # 只有在所有翻译都成功时才设置结果
        item["intent_label_ar"] = {
            "task_decomposition": task_decomposition_ar,
            "language": "AR"
        }
        return False  # 成功处理

    except Exception as e:
        print(f"处理item时出错: {e}")
        return True  # 出错


def process_single_file(input_file, output_file):
    """多线程处理 item"""
    processor = FileProcessor()
    data = processor.load_json_data(input_file)
    if not data:
        print(f"文件 {input_file} 为空或读取失败")
        return

    # 创建带 error 前缀的新路径
    dir_name = os.path.dirname(output_file)
    file_name = os.path.basename(output_file)
    error_output_path = os.path.join(dir_name, f"error_{file_name}")

    # 【新增】多线程处理 items
    max_workers = 8  # 可以调整

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 提交所有 item 处理任务
        future_to_index = {
            executor.submit(process_item, item): (i, item)
            for i, item in enumerate(data, 1)
        }

        # 收集结果并保存
        for future in concurrent.futures.as_completed(future_to_index):
            i, item = future_to_index[future]
            try:
                is_error = future.result()
                if is_error:
                    processor.safe_append_jsonl(item, error_output_path)  # 改为 jsonl
                else:
                    processor.safe_append_jsonl(item, output_file)  # 改为 jsonl

            except Exception as e:
                print(f"处理第{i}条记录时出错: {e}")


def process_file_wrapper(file_info):
    """包装函数，用于处理单个文件并提供进度反馈"""
    input_file, output_file, file = file_info
    try:
        safe_print(f"开始处理文件: {file}")
        process_single_file(input_file, output_file)
        safe_print(f"完成处理文件: {file}")
        return f"成功处理: {file}"
    except Exception as e:
        error_msg = f"处理文件 {file} 时出错: {str(e)}"
        safe_print(error_msg)
        return error_msg


def filter_files(all_files:list, output_dir):
    # 自动扫描JSON文件，并过滤已处理的文件
    files = []
    skipped_files = []

    for file in all_files:
        filename, ext = os.path.splitext(file)
        checked_file = f"{filename}_checked{ext}"
        checked_file_path = os.path.join(output_dir, checked_file)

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


def filter_error_files(all_files:list):
    filtered_files = []
    for file in all_files:
        if not file.startswith("error"):
            filtered_files.append(file)
    return filtered_files


def process_batch_files_by_multithread():
    input_dir = r"D:\work\MBB_有网\补充数据_新增场景\新增2\add_intent_label"
    output_dir = os.path.join(os.path.dirname(input_dir), "intent_label_en_trans")
    os.makedirs(output_dir, exist_ok=True)

    # 自动扫描JSON文件
    files = [f for f in os.listdir(input_dir) if f.endswith(('.json', '.jsonl'))]

    if not files:
        print("未找到JSON文件")
    else:
        # 准备文件信息列表
        file_tasks = []
        for file in files:
            input_file = os.path.join(input_dir, file)
            filename, ext = os.path.splitext(file)
            output_file = os.path.join(output_dir, f"{filename}_checked{ext}")
            file_tasks.append((input_file, output_file, file))

        print(f"找到 {len(files)} 个文件，开始并行处理...")

        # 使用ThreadPoolExecutor进行并行处理
        # max_workers可以根据你的系统性能调整，None表示使用默认值
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            # 提交所有任务
            future_to_file = {
                executor.submit(process_file_wrapper, task): task[2]
                for task in file_tasks
            }

            # 等待所有任务完成并收集结果
            completed_count = 0
            for future in concurrent.futures.as_completed(future_to_file):
                file = future_to_file[future]
                try:
                    result = future.result()
                    completed_count += 1
                    safe_print(f"进度: {completed_count}/{len(files)} - {result}")
                except Exception as exc:
                    safe_print(f"文件 {file} 产生了异常: {exc}")

        print("所有文件处理完成！")


if __name__ == '__main__':
    process_batch_files_by_multithread()
