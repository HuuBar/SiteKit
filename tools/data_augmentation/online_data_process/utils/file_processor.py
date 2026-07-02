import os
import json
import time

from tqdm import tqdm
from threading import Lock
from typing import List, Callable, Tuple, Any
from concurrent.futures import ThreadPoolExecutor, as_completed


class FileProcessor:
    def __init__(self):
        # 全局锁，用于线程安全的打印和文件写入
        self.print_lock = Lock()
        self.file_lock = Lock()

    def safe_print(self, message: str):
        """线程安全的打印函数"""
        with self.print_lock:
            print(message)

    def load_json_data(self, file_path: str) -> List[dict]:
        """
        智能读取文件，自动兼容标准 JSON 数组和 JSONL 格式。
        """
        if not os.path.exists(file_path):
            self.safe_print(f"⚠️ 文件不存在: {file_path}")
            return []

        self.safe_print(f"📖 正在读取文件: {file_path}")
        data = []
        try:
            with open(file_path, 'r', encoding='utf-8-sig') as f:
                content = f.read().strip()
                if not content:
                    return []

                if content.startswith('[') and content.endswith(']'):
                    # 标准 JSON 数组
                    data = json.loads(content)
                    self.safe_print(f"📋 检测到 JSON 数组格式，共 {len(data)} 条数据")
                else:
                    # JSONL 格式
                    for line_num, line in enumerate(content.split('\n'), 1):
                        line = line.strip()
                        if line:
                            try:
                                data.append(json.loads(line))
                            except json.JSONDecodeError as e:
                                self.safe_print(f"⚠️ 第{line_num}行JSON解析失败: {e}")
                    self.safe_print(f"📋 检测到 JSONL 格式，共 {len(data)} 条有效数据")
        except Exception as e:
            self.safe_print(f"❌ 读取文件失败 {file_path}: {e}")
        return data

    def safe_append_jsonl(self, item: dict, output_file: str) -> bool:
        """线程安全地将单条数据追加为 JSONL 格式"""
        with self.file_lock:
            try:
                os.makedirs(os.path.dirname(output_file), exist_ok=True)
                with open(output_file, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(item, ensure_ascii=False) + '\n')
                return True
            except Exception as e:
                self.safe_print(f"❌ 写入文件失败: {e}")
                return False

    def clear_or_create_file(self, file_path: str):
        """清空或创建一个空文件（用于每次处理前重置输出文件）"""
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            pass

    def json_to_jsonl(self, input_json: str, output_jsonl: str):
        """将标准 JSON 数组文件转换为 JSONL 文件"""
        self.safe_print(f"🔄 开始格式转换: JSON -> JSONL")
        data = self.load_json_data(input_json)
        if not data:
            self.safe_print("⚠️ 无数据可转换。")
            return
        self.clear_or_create_file(output_jsonl)
        for item in data:
            self.safe_append_jsonl(item, output_jsonl)
        self.safe_print(f"✅ 转换完成，已保存至: {output_jsonl}")

    def get_unprocessed_files(self, input_dir: str, output_dir: str, file_ext: tuple = ('.json', '.jsonl'),
                              suffix: str = "") -> List[str]:
        """
        扫描输入目录，根据输出目录判断是否已处理，返回待处理文件列表。
        suffix: 用于匹配特定的输出文件后缀，如 '_checked.jsonl'
        """
        all_files = [
            f for f in os.listdir(input_dir) if f.endswith(file_ext) and os.path.isfile(os.path.join(input_dir, f))
        ]
        files_to_process = []
        skipped_files = []

        for file in all_files:
            filename, _ = os.path.splitext(file)
            # 统一校验对应的 .jsonl 文件是否已存在
            expected_output = f"{filename}{suffix}.jsonl" 
            expected_path = os.path.join(output_dir, expected_output)
            if os.path.exists(expected_path):
                skipped_files.append(file)
            else:
                files_to_process.append(file)

        print(f"🔍 扫描到 {len(all_files)} 个文件 | 需处理: {len(files_to_process)} 个 | 已跳过: {len(skipped_files)} 个")
        if skipped_files:
            print("⏭️ 跳过的文件: " + ", ".join(skipped_files[:3]) + ("..." if len(skipped_files) > 3 else ""))
        
        return files_to_process

    def process_single_file(self, input_file: str, output_file: str, process_item_func: Callable, 
                            error_file: str = None, max_workers: int = 8) -> Tuple[int, int]:
        """
        单文件内的多线程处理框架
        自动接管文件读取、并发分发、进度打印和成功/错误分流写入。

        process_item_func: 你的纯业务逻辑函数，必须返回 (is_success: bool, result_item_or_error_msg)
        """
        # 1. 自动接管读取
        data = self.load_json_data(input_file)
        if not data:
            self.safe_print(f"⚠️ 文件为空或读取失败，跳过: {input_file}")
            return 0, 0

        # 2. 自动准备环境
        self.clear_or_create_file(output_file)
        if error_file:
            self.clear_or_create_file(error_file)

        total = len(data)
        success_count, error_count = 0, 0
        self.safe_print(f"🚀 开始多线程处理 [{os.path.basename(input_file)}]，共 {total} 条数据...")

        # 3. 自动执行并发
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_index = {executor.submit(process_item_func, item): i for i, item in enumerate(data, 1)}

            for future in as_completed(future_to_index):
                i = future_to_index[future]
                try:
                    is_success, result = future.result()
                    if is_success:
                        self.safe_append_jsonl(result, output_file)
                        success_count += 1
                        self.safe_print(f"✅ [{i}/{total}] 处理成功")
                    else:
                        if error_file:
                            self.safe_append_jsonl(result, error_file)
                        error_count += 1
                        self.safe_print(f"⚠️ [{i}/{total}] 处理异常/失败")
                except Exception as e:
                    self.safe_print(f"❌ [{i}/{total}] 抛出未捕获异常: {e}")
                    error_count += 1

        # 4. 自动清理空的错误文件
        if error_file and error_count == 0 and os.path.exists(error_file):
            os.remove(error_file)

        self.safe_print(f"🎯 [{os.path.basename(input_file)}] 完成! 成功: {success_count}, 失败: {error_count}")
        return success_count, error_count


    def process_batch_files(self, file_tasks: List[Tuple], process_file_func: Callable, max_workers: int = 3):
        """
        多文件批量处理框架 (File 级并发)

        file_tasks: 传递给 process_file_func 的参数列表 (tuple 形式)
        process_file_func: 包装单文件处理逻辑的函数
        """
        if not file_tasks:
            print("⚠️ 没有需要处理的任务。")
            return

        print(f"\n🚀 开始并发处理 {len(file_tasks)} 个文件，目录级线程数: {max_workers}")
        start_time = time.time()
        success_count = 0
        results = []

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有任务
            future_to_task = {executor.submit(process_file_func, *args): args for args in file_tasks}

            for future in as_completed(future_to_task):
                args = future_to_task[future]
                task_name = str(args[0]) if args else "Unknown Task"
                try:
                    result_msg = future.result()
                    results.append(result_msg)
                    if "✅" in result_msg or "成功" in result_msg:
                        success_count += 1
                    self.safe_print(f"\n🎉 目录任务反馈: {result_msg}")
                except Exception as e:
                    error_msg = f"❌ 失败: {task_name} - 处理异常: {str(e)}"
                    results.append(error_msg)
                    self.safe_print(f"\n💥 目录任务反馈: {error_msg}")

        total_time = time.time() - start_time
        print(f"\n{'=' * 80}")
        print(f"🎉 批量处理全部完成!")
        print(f"📊 统计: 总文件 {len(file_tasks)} | 成功 {success_count} | 失败 {len(file_tasks) - success_count}")
        print(f"⏱️ 耗时: {total_time:.2f}秒 (平均每文件: {total_time / len(file_tasks):.2f}秒)")
        print(f"{'=' * 80}")
