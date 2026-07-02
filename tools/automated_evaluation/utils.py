import json
import logging
from dataclasses import dataclass


@dataclass
class EvalStats:
    # 全量统计
    correct_cnt: int
    error_cnt: int
    error_label_cnt: int
    # intent阶段统计
    intent_correct_cnt: int = None
    intent_error_cnt: int = None
    intent_error_label_cnt: int = None
    # react阶段统计
    react_correct_cnt: int = None
    react_error_cnt: int = None
    react_error_label_cnt: int = None


def add_errors(df, error_idx, i, reason, key):
    error_idx.append(i)
    df[f'{key}是否正确'].iloc[i] = 0
    df[f'{key}错误原因'].iloc[i] = reason
    return df, error_idx


def add_correct(df, correct_idx, i, key):
    correct_idx.append(i)
    df[f'{key}是否正确'].iloc[i] = 1
    return df, correct_idx


def build_real_query(history, query):
    """构建完整查询字符串"""
    return ("\n".join(f"{h['role']}: {h['content']}" for h in history) + f"\nuser: {query}").strip()


def save_result(df, key, save_path, stats: EvalStats):
    # 拼接历史多轮对话及当前轮次query
    df['real_query'] = [build_real_query(h, q) for h, q in zip(df['history'], df['query'])]

    # 计算平均输入输出token和平均react轮数
    avg_in_tokens, avg_out_tokens = round(df['input_token_num'].mean(), 2), round(df['output_token_num'].mean(), 2)
    avg_rounds = round(df['react_iteration'].mean(), 2) if key in ['two_stage', 'react'] else None

    # 计算分数
    score = round(stats.correct_cnt / (stats.correct_cnt + stats.error_cnt) * 100, 2)
    score_str = f"""{key}准确率：{score}%
{key}正确数：{stats.correct_cnt}
{key}错误数：{stats.error_cnt}
{key} label错误数：{stats.error_label_cnt}
平均输入token数：{avg_in_tokens}
平均输出token数：{avg_out_tokens}
"""
    if key in ['two_stage', 'react']:
        score_str += f"平均ReAct轮数：{avg_rounds}"
    logging.info(score_str)
    df['score'] = ''
    df['score'].iloc[0] = score_str

    # 两阶段时分开计算每阶段的准确率
    if key == 'two_stage':
        score = round(stats.intent_correct_cnt / (stats.intent_correct_cnt + stats.intent_error_cnt) * 100, 2)
        score_str = f"""intent准确率：{score}%
intent正确数：{stats.intent_correct_cnt}
intent错误数：{stats.intent_error_cnt}
intent label错误数：{stats.intent_error_label_cnt}"""
        logging.info("intent准确率：%s%", score)
        df['score'].iloc[1] = score_str

        score = round(stats.react_correct_cnt / (stats.react_correct_cnt + stats.react_error_cnt) * 100, 2)
        score_str = f"""react准确率：{score}%
react正确数：{stats.react_correct_cnt}
react错误数：{stats.react_error_cnt}
react label错误数：{stats.react_error_label_cnt}"""
        logging.info("react准确率：%s%", score)
        df['score'].iloc[2] = score_str

    logging.info("================================")

    if key == 'two_stage':
        columns = ['score', 'real_query', 'intent_label', 'intent_model', 'intent是否正确', 'intent错误原因', 'intent LLM分析',
                   'react_label', 'react_model', 'react是否正确', 'react错误原因', 'react LLM分析', 'react非最短轮数',
                   'rag_label', 'query_cn', 'query_en', 'history_en', 'input_token_num', 'output_token_num',
                   'time_usage', 'react_iteration']
    else:
        columns = ['score', 'real_query', f"{key}_label", f"{key}_model", f'{key}是否正确', f'{key}错误原因',
                   f'{key} LLM分析', 'query_cn', 'query_en', 'history_en', 'input_token_num', 'output_token_num',
                   'time_usage']
        if key == 'react':
            columns.extend(['react非最短轮数', 'intent_label', 'rag_label', 'react_iteration'])
    output_df = df[columns]

    json_columns = ['intent_label', 'intent_model', 'react_label', 'react_model', 'rag_label', 'history_en']
    for column in json_columns:
        if column in output_df.columns:
            output_df[column] = output_df[column].apply(lambda x: json.dumps(x, indent=4, ensure_ascii=False))

    output_df.to_excel(save_path.replace('.json', '.xlsx'), index=False)


def convert_str_to_bool(x):
    if isinstance(x, bool):
        return x
    elif x.lower() == 'true':
        return True
    else:
        return False
