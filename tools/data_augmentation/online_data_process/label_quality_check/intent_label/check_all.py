import json
import os
from pathlib import Path
import pandas as pd
from format_check import format_check
from language_check import language_check
from semantics_check import semantics_check
from tools.online_data_process.utils.file_processor import FileProcessor


def check_one(query, history, intent_tasks, language):
    intent_type, task_order, sub_tasks, intents = [], [], [], []
    for task in intent_tasks:
        task_order.append(task.get("task_num"))
        intent_type.append(task.get("intent"))
        sub_tasks.append(task.get("sub_task"))
        intents.append([task.get("intent"), task.get("sub_task")])
    total_history = ""
    for turn in history:
        total_history += "{}:{}\n".format(turn['role'], turn['content'])
    sub_tasks_text = "\n".join([f"{intent[0]}: {intent[1]}" for intent in intents])
    if_format_check, reason = format_check(task_order, intent_type, sub_tasks, language)
    if not if_format_check:
        wrong_reason = "Intent Label格式校验不通过"+","+reason
        wrong_records.append([language, query, total_history, sub_tasks_text, wrong_reason])
        return False
    if_language_check, reason = language_check(language, sub_tasks)
    if not if_language_check:
        wrong_reason = "Intent Label语言校验不通过"+","+reason
        wrong_records.append([language, query, total_history, sub_tasks_text, wrong_reason])
        return False
    if_semantics_check, reason = semantics_check(sub_tasks_text, query, total_history)
    if not if_semantics_check:
        wrong_reason = "Intent Label语义校验不通过"+","+reason
        wrong_records.append([language, query, total_history, sub_tasks_text, wrong_reason])
        return False
    return True


def output_records(wrong_records, correct_items, wrong_items, json_name):
    columns = ["language", "query", "history", "intent", "wrong_reason"]
    df = pd.DataFrame(wrong_records, columns=columns)
    output_dir = "./output"
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "{}_wrong_record.xlsx".format(json_name))
    df.to_excel(output_path, index=False)

    output_path = Path("./output/{}_correct_data.json".format(json_name))
    output_path.write_text(
        json.dumps(correct_items, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    output_path = Path("./output/{}_wrong_data.json".format(json_name))
    output_path.write_text(
        json.dumps(wrong_items, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

if __name__ == '__main__':
    input_dir = r"D:\work\MBB_有网\补充数据_新增场景\新增2\5 intent_label_en_trans"
    json_files = [
        f
        for f in os.listdir(input_dir)
        if f.endswith((".json", ".jsonl"))
           and os.path.isfile(os.path.join(input_dir, f))
    ]

    output_dir = os.path.join(input_dir, "check_for_intent_label")
    os.makedirs(output_dir, exist_ok=True)

    for file in json_files:
        input_file = os.path.join(input_dir, file)
        # 读取文件
        file_processor = FileProcessor()
        records = file_processor.load_json_data(input_file)

        wrong_records, wrong_items, correct_items = [], [], []
        en_correct_cnt, ar_correct_cnt, en_total_cnt, ar_total_cnt = 0, 0, 0, 0
        len_of_records = len(records)
        for _, item in enumerate(records, 1):
            if_ar_correct, if_en_correct = 1, 1
            if "intent_label_en" in item:
                en_total_cnt += 1
                query_en = item.get("query_en", "")
                history_en = item.get("history_en", [])
                intent_tasks_en = item.get("intent_label_en", {}).get("task_decomposition", [])
                language_en = item.get("intent_label_en", {}).get("language", "")
                if_en_correct = check_one(query_en, history_en, intent_tasks_en, language_en)
                if if_en_correct:
                    en_correct_cnt += 1
            if "intent_label_ar" in item:
                ar_total_cnt += 1
                query_ar = item.get("query_ar", "")
                history_ar = item.get("history_ar", [])
                intent_tasks_ar = item.get("intent_label_ar", {}).get("task_decomposition", [])
                language_ar = item.get("intent_label_ar", {}).get("language", "")
                if_ar_correct = check_one(query_ar, history_ar, intent_tasks_ar, language_ar)
                if if_ar_correct:
                    ar_correct_cnt += 1
            if if_en_correct and if_ar_correct:
                correct_items.append(item)
            else:
                wrong_items.append(item)
        output_records(wrong_records, correct_items, wrong_items, file)
