import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from tools.online_data_process.data_produce.prompt import base_prompt_for_query_en, prompt_for_api_instruction, \
    prompt_for_api_non_instruction
from tools.online_data_process.utils.llm.request_model_api import RequestModelAPI
from tools.online_data_process.utils.load_data import get_categories

# 全局锁，用于文件写入
write_lock = threading.Lock()


def get_online_few_shot_prompt(category, num, intent, category_type, answer, param_explain):
    base_prompt = base_prompt_for_query_en
    output_structure = f'''【输出格式】
    [
        {{
            "query_en": "xxx"
        }},
        {{
            "query_en": "xxx"
        }},
        ...
    ]'''
    query_instance = f'''【query示例】
    {category}
    '''
    query_instance_with_category_type = f'''【query示例】
    {category}
    {category}{category_type}
    '''
    prompt_end = f'''请根据【生成规则】及【query示例】，生成{num}个简短清晰、多样化的**输出语言为英文的**口语化相关问题：'''

    prompt_end_with_answer = f'''请根据【生成规则】、【query示例】和【query回答】，生成{num}个简短清晰、多样化的**输出语言为英文的**口语化相关问题：'''

    query_answer = f'''
    提供【query示例】的操作指南回答如下
    【query回答】
    {answer}
    '''

    # 知识问答类
    if intent == "QA":
        if category_type == "确认":
            prompt = base_prompt + output_structure + query_instance + query_answer + prompt_end_with_answer
        elif category_type == "问题解决方法":
            prompt = base_prompt + output_structure + query_instance_with_category_type + prompt_end
        else:
            # category_type == "方法"
            prompt = base_prompt + output_structure + query_instance + prompt_end

    elif intent == "API":
        # intent = "API" and category_type = "指令"
        if param_explain:
            prompt = (prompt_for_api_instruction.replace("CATEGORY_STRING", category)
                      .replace("PARAM_EXPLAIN_STRING", param_explain)
                      .replace("NUM_STRING", num))
        else:
            prompt = (prompt_for_api_non_instruction
                      .replace("CATEGORY_STRING", category)
                      .replace("NUM_STRING", num))
    else:
        print(f"intention类型错误 {intent}")
        return None
    return prompt


def process_scene(sample, num, output_dir):
    """处理单个场景"""
    category = sample["category"]
    intent = sample["intent"]
    category_type = sample["category_type"]
    answer = sample["answer"]
    param_explain = sample["param_explain"]
    param_num = float(sample["param_num"])

    thread_name = threading.current_thread().name

    if intent == "QA":
        dataset = f"单轮单意图-需求范围知识问答类"
    else:
        dataset = f"单轮单意图-需求范围API类-{int(param_num)}参数"

    try:
        print(f"🔄 [{thread_name}] 开始处理: {category}")

        # 调用模型
        prompt = get_online_few_shot_prompt(category, num, intent, category_type, answer, param_explain)
        request_model = RequestModelAPI()
        response = request_model.request_retry(prompt)

        if not response:
            print(f"❌ [{thread_name}] 模型调用失败: {category}")
            return

        print(f"✅ [{thread_name}] 模型调用成功: {category}, 生成 {len(response)} 条")

        # 线程安全的文件写入
        timestamp = int(time.time() * 1000)  # 毫秒级时间戳避免文件名冲突
        safe_scene_name = category.replace("/", "_").replace("\\", "_").replace(":", "_")
        output_file_path = os.path.join(output_dir, f"{safe_scene_name}.json")

        with write_lock:  # 使用锁保护写入操作
            with open(output_file_path, 'w', encoding='utf-8') as f:
                for item in response:
                    if isinstance(item, dict) and 'query_en' in item:
                        item['categories'] = [category]
                        item['history_en'] = []
                        item['dataset'] = dataset
                        f.write(json.dumps(item, ensure_ascii=False) + "\n")
                f.flush()

        print(f"📄 [{thread_name}] 成功写入: {output_file_path}")

    except Exception as e:
        print(f"❌ [{thread_name}] 处理失败 {category}: {e}")


def filter_categories_with_flag(categories_data):
    # 只处理flag=1的数据
    categories_data_with_flag = []
    for item in categories_data:
        if item["flag"] == 1:
            categories_data_with_flag.append(item)
    return categories_data_with_flag


def produce_corpus(output_dir, categories_path, max_workers=3):
    """生成语料库"""
    # 泛化的语料的数量
    num = 50
    # 限定泛化语料的范围
    categories_data = get_categories(categories_path)
    # 过滤出flag=1的数据
    categories_data = filter_categories_with_flag(categories_data)

    print(f"🚀 开始多线程处理，共 {len(categories_data)} 个场景，{max_workers} 个线程")

    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)

    # 使用线程池
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = []
        for sample in categories_data:
            future = executor.submit(process_scene, sample, num, output_dir)
            futures.append(future)

        # 等待所有任务完成
        completed = 0
        for future in futures:
            try:
                future.result()  # 获取结果，如果有异常会抛出
                completed += 1
                print(f"✅ 进度: {completed}/{len(categories_data)}")
            except Exception as e:
                print(f"❌ 任务执行失败: {e}")

    print(f"🎉 所有任务完成！输出目录: {output_dir}")


def main():
    output_dir = r"./output/query生产"
    categories_path = r"./data/无网场景下的问题集梳理.xlsx" # 默认！！
    os.makedirs(output_dir, exist_ok=True)

    max_workers = 5  # 并发线程数，可以根据需要调整
    produce_corpus(output_dir, categories_path, max_workers)


if __name__ == "__main__":
    main()
