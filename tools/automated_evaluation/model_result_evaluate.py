import json
import logging
import os
import warnings

import pandas as pd
from tqdm import tqdm

from evaluation_function import evaluate_single_intent, evaluate_single_react
from utils import add_errors, add_correct, save_result, EvalStats
from request_model_api import RequestModelAPI

warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=pd.errors.SettingWithCopyWarning)


def evaluate_intent(df, save_path=None, llm=None):
    # 初始化列
    for col in ['intent是否正确', 'intent错误原因', 'intent LLM分析']:
        df[col] = ''
    correct_idx, error_idx, error_label_idx = [], [], []

    for i in tqdm(range(len(df))):
        sample = df.iloc[i]
        res = evaluate_single_intent(sample['intent_label'], sample['intent_model'], llm)

        # 根据状态处理结果
        if res['status'] == 'label_error':
            error_label_idx.append(i)
            df['intent错误原因'].iloc[i] = res['msg']
        elif res['status'] == 'model_error':
            df, error_idx = add_errors(df, error_idx, i, res['msg'], 'intent')
        elif res['status'] == 'correct':
            df, correct_idx = add_correct(df, correct_idx, i, 'intent')

        if res.get('analysis'):
            df['intent LLM分析'].iloc[i] = res['analysis']

    # 如果save_path不为空，则保存结果文件
    if save_path:
        stats = EvalStats(len(correct_idx), len(error_idx), len(error_label_idx))
        save_result(df, 'intent', save_path, stats)

    return df, correct_idx, error_idx, error_label_idx


def evaluate_react(df, save_path=None, llm=None):
    for col in ['react是否正确', 'react错误原因', 'react非最短轮数', 'react LLM分析']:
        df[col] = ''
    correct_idx, error_idx, error_label_idx = [], [], []

    for i in tqdm(range(len(df))):
        sample = df.iloc[i]
        res = evaluate_single_react(sample['react_label'], sample['react_model'],
                                    sample['react_iteration'], sample['intent_label'], llm)

        if res['warning']:
            df['react非最短轮数'].iloc[i] = res['warning']

        if res['status'] == 'label_error':
            error_label_idx.append(i)
            df['react错误原因'].iloc[i] = res['msg']
        elif res['status'] == 'model_error':
            df, error_idx = add_errors(df, error_idx, i, res['msg'], 'react')
        elif res['status'] == 'correct':
            df, correct_idx = add_correct(df, correct_idx, i, 'react')

        if res.get('analysis'):
            df['react LLM分析'].iloc[i] = res['analysis']

    # 如果save_path不为空，则保存结果文件
    if save_path:
        stats = EvalStats(len(correct_idx), len(error_idx), len(error_label_idx))
        save_result(df, 'react', save_path, stats)

    return df, correct_idx, error_idx, error_label_idx


def evaluate_all(df, save_path=None, llm=None):
    df, intent_correct_idx, intent_error_idx, intent_error_label_idx = evaluate_intent(df, llm=llm)
    df, react_correct_idx, react_error_idx, react_error_label_idx = evaluate_react(df, llm=llm)

    # 计算两阶段结果都正确的数据idx
    two_stage_correct_idx = [i for i in intent_correct_idx if i in react_correct_idx]

    # 计算至少一阶段label错误的数据idx
    two_stage_label_error_idx = list(set(intent_error_label_idx + react_error_label_idx))

    # 计算错误数量
    two_stage_error_cnt = len(df) - len(two_stage_correct_idx) - len(two_stage_label_error_idx)

    if save_path:
        stats = EvalStats(len(two_stage_correct_idx), two_stage_error_cnt, len(two_stage_label_error_idx),
                          len(intent_correct_idx), len(intent_error_idx), len(intent_error_label_idx),
                          len(react_correct_idx), len(react_error_idx), len(react_error_label_idx))
        save_result(df, 'two_stage', save_path, stats)


def main(eval_stage, input_dir, output_dir, llm_eval=False):
    files = os.listdir(input_dir)

    output_folder = os.path.join(input_dir, output_dir)
    os.makedirs(output_folder, exist_ok=True)
    already_files = os.listdir(str(output_folder))

    if llm_eval:
        llm = RequestModelAPI()
    else:
        llm = None

    for file in files:
        if not file.endswith('.json'):
            continue
        if f"{file.split('.')[0]}.xlsx" in already_files:
            continue

        try:
            logging.info("Evaluating %s", file)
            with open(os.path.join(input_dir, file), 'r', encoding='utf-8') as f:
                data = json.load(f)
            df = pd.DataFrame(data)

            if eval_stage == 'intent':
                evaluate_intent(df, os.path.join(str(output_folder), file), llm)
            elif eval_stage == 'react':
                evaluate_react(df, os.path.join(str(output_folder), file), llm)
            else:
                evaluate_all(df, os.path.join(str(output_folder), file), llm)

        except Exception as e:
            logging.error(e)
            logging.error("==========================================")
            continue


if __name__ == "__main__":
    evaluate_stage = 'two_stage'       # intent-意图识别, react, two_stage-意图识别+react
    llm_evaluate = True

    input_path = r'data'
    input_folders = ['test']
    output_path = '评测结果'

    logging.basicConfig(level=logging.WARNING)

    for input_folder in input_folders:
        logging.info("Evaluating %s ...", input_folder)
        main(evaluate_stage, os.path.join(input_path, input_folder), output_path, llm_evaluate)
