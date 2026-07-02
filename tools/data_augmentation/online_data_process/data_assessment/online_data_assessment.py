import json
import os
import time

from tqdm import tqdm

from concurrent.futures import ThreadPoolExecutor
from threading import Lock

from tools.online_data_process.data_assessment.prompt import prompt_for_api, prompt_for_qa_inform_confirm, \
    prompt_for_qa_problem_resolve
from tools.online_data_process.utils.llm.request_model_api import RequestModelAPI
from tools.online_data_process.utils.file_processor import FileProcessor
from tools.online_data_process.utils.load_data import get_categories

# 添加文件写入锁
file_write_lock = Lock()

request_model = RequestModelAPI()


def get_quality_assessment_prompt(query, category, category_inform):
    intent = category_inform.get("intent")  # QA/API
    category_type = category_inform.get("category_type")  # 方法/ 确认/ 问题解决方法/ 指令
    answer = category_inform.get("answer")  # 答复
    param_explain = category_inform.get("param_explain")  # 参数说明

    if intent == "API":
        prompt = (prompt_for_api.replace("CATEGORY_STRING", category)
                  .replace("PARAM_EXPLAIN_STRING", param_explain)
                  .replace("QUERY_STRING", query))
    else: # intent == "QA"
        if category_type == "确认":
            prompt = (prompt_for_qa_inform_confirm.replace("CATEGORY_STRING", category)
                  .replace("ANSWER_STRING", answer)
                  .replace("QUERY_STRING", query))
        else:
            # 方法/问题解决类
            prompt = (prompt_for_qa_problem_resolve.replace("CATEGORY_STRING", category).replace("QUERY_STRING", query))
    return prompt


def quality_assessment(sample, category_inform, output_dir, input_file, index=None):
    query = sample.get('query_en')
    category = sample.get('categories')

    try:
        # 生成提示词
        prompt = get_quality_assessment_prompt(query, category, category_inform)
        print(f"[{index}] 质量评估中...")

        # 请求API
        response = request_model.request_retry(prompt)
        quality_check = response.get('quality_check', None)

        # 判断结果
        save_folder_name = 'No_Pass'
        if quality_check is not None:
            sample['label_quality_check'] = quality_check
            if quality_check.get('final_result') == 'Pass':
                save_folder_name = 'Pass'
                print(f"[{index}] ✅ 通过质量检查")
            else:
                print(f"[{index}] ❌ 未通过质量检查")
        else:
            print(f"[{index}] ⚠️ API返回异常，默认为未通过")

        # 保存结果 添加文件写入锁
        filename = os.path.basename(input_file)
        output_file = os.path.join(output_dir, save_folder_name, filename)

        with file_write_lock:  # 添加锁避免多线程写入竞争
            with open(output_file, 'a', encoding='utf-8-sig') as f:
                f.write(json.dumps(sample, ensure_ascii=False) + "\n")

        print(f"[{index}] 保存到: {save_folder_name}/{filename}.json")
        time.sleep(2)
        return True
    except Exception as e:
        print(f"[{index}] 错误: 处理样本失败 - {e}")
        return False


def quality_assessment_for_single_file(input_file, output_dir, categories_path):
    processor = FileProcessor()
    data = processor.load_json_data(input_file)
    categories_data = get_categories(categories_path)

    workers = 5
    # 输出文件夹创建
    os.makedirs(os.path.join(output_dir, 'Pass'), exist_ok=True)
    os.makedirs(os.path.join(output_dir, 'No_Pass'), exist_ok=True)

    if not data:
        print("错误: 没有数据需要处理")
        return

    print(f"\n开始批量质量评估...")
    print(f"待处理数据: {len(data)} 条")
    print(f"使用线程数: {workers}")

    with ThreadPoolExecutor(max_workers=workers) as t:
        futures = []
        for i, sample in enumerate(data):
            # 添加安全的category检查
            categories = sample.get("categories")
            category = categories[0]
            if category not in categories_data:
                print(f"⚠️ 警告: 找不到category '{category}' 的配置信息，跳过处理")
                continue

            category_inform = categories_data[category]
            future = t.submit(quality_assessment, sample, category_inform, output_dir, input_file, i + 1)
            futures.append(future)

    success_count = 0
    error_count = 0
    for future in tqdm(futures, desc="处理进度"):
        try:
            result = future.result()
            if result:
                success_count += 1
            else:
                error_count += 1
        except Exception as e:
            print(f"任务执行错误: {e}")
            error_count += 1

    # 将统计打印移到循环外
    print(f"\n批量处理完成!")
    print(f"成功处理: {success_count} 条")
    print(f"处理失败: {error_count} 条")


def quality_check_start():
    categories_path = r"./data/无网场景下的问题集梳理.xlsx" # 默认！
    input_dir = r"./input_data"
    output_dir = r"./output"

    all_files = os.listdir(input_dir)
    json_files = [f for f in all_files if f.endswith((".json", ".jsonl"))
                  and os.path.isfile(os.path.join(input_dir, f))]

    for i, filename in enumerate(json_files, 1):
        print(f"\n{'=' * 60}")
        print(f"🚀 [{i}/{len(json_files)}] 开始处理: {filename}")
        print(f"{'=' * 60}")

        input_file = os.path.join(input_dir, filename)

        try:
            quality_assessment_for_single_file(input_file, output_dir, categories_path)
            print(f"✅ [{i}/{len(json_files)}] {filename} 处理完成")
        except Exception as e:

            print(f"❌ [{i}/{len(json_files)}] {filename} 处理失败: {e}")

if __name__ == '__main__':
    quality_check_start()
