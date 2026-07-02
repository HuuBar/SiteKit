import logging

from language_check import language_check
from prompt import get_sub_task_compare_prompt, get_api_final_answer_compare_prompt, get_qa_final_answer_compare_prompt
from utils import convert_str_to_bool


def perform_intent_validations(intent_label, intent_model):
    """执行所有前置校验步骤，返回校验结果"""
    # 1. 基础校验
    is_valid, err_type, err_msg = check_basic_validity(intent_label, intent_model)
    if not is_valid:
        return False, err_type, err_msg

    # 2. 语言一致性校验
    is_valid, err_type, err_msg = check_language_consistency(intent_label, intent_model)
    if not is_valid:
        return False, err_type, err_msg

    # 3. 任务结构校验
    is_valid, err_type, err_msg = check_task_structure(intent_label, intent_model)
    if not is_valid:
        return False, err_type, err_msg

    # 4. sub_task语言检查
    lang = intent_label.get('language', '').lower()
    sub_tasks = [t.get('sub_task', '') for t in intent_model.get('task_decomposition', [])]
    if not language_check(lang, sub_tasks)[0]:
        return False, 'model_error', 'sub_task语言错误'

    return True, None, None


def evaluate_single_intent(intent_label, intent_model, llm):
    """评估单个样本：先校验，后比对细节"""
    # 执行前置校验
    is_valid, err_type, err_msg = perform_intent_validations(intent_label, intent_model)
    if not is_valid:
        return {'status': err_type, 'msg': err_msg, 'analysis': ''}

    # 执行详细任务比对
    task_model = intent_model.get('task_decomposition', [])
    task_label = intent_label.get('task_decomposition', [])
    analysis = ''

    for j, (output, label) in enumerate(zip(task_model, task_label)):
        is_correct, error_info, analysis = compare_single_task(output, label, j, llm)
        if not is_correct:
            err_type, err_msg = error_info
            return {'status': err_type, 'msg': err_msg, 'analysis': analysis}

    return {'status': 'correct', 'msg': '', 'analysis': analysis}


def check_react_basics(react_label, react_model, react_iteration):
    """React基础校验：空值与长度"""
    # 1. 基础校验
    is_valid, err_type, err_msg = check_basic_validity(react_label, react_model)
    if not is_valid:
        return False, err_type, err_msg

    # 2. 长度校验
    if len(react_model) != len(react_label):
        return False, 'model_error', 'output和label长度不一致'

    warning = None
    if react_iteration != len(react_label):
        warning = f'output非最短react轮数，最短为{len(react_label)}，实际为{react_iteration}'
    return True, None, warning


def evaluate_single_react(react_label, react_model, react_iteration, intent_data, llm):
    """单样本完整评估流程"""
    # 1. 基础校验
    is_valid, err_type, warning = check_react_basics(react_label, react_model, react_iteration)
    if not is_valid:
        return {'status': err_type, 'msg': warning, 'warning': None, 'analysis': ''}

    # 2. 提取上下文
    task_decomp = intent_data.get('task_decomposition', [{}])
    context = {
        'intent': task_decomp[0].get('intent'),
        'sub_task': task_decomp[0].get('sub_task'),
        'language': intent_data.get('language')
    }
    tool_result = ''
    analysis = ''

    # 3. 遍历比对
    for j, (output, label) in enumerate(zip(react_model, react_label)):
        # 如果是最后一条数据，则必须为融合回复；或者是tool_name为空
        is_final = (j == len(react_label) - 1) or not label.get('content', {}).get('tool_name')

        # 融合回复
        if is_final:
            pair = {
                'output': output,
                'label': label,
            }
            is_correct, err_type, msg, analysis = compare_react_answer_round(pair, j, context, tool_result, llm)
        # 工具调用
        else:
            is_correct, err_type, msg, round_tool_result = compare_react_tool_round(output, label, j)
            if is_correct:
                tool_result += round_tool_result

        if not is_correct:
            return {'status': err_type, 'msg': msg, 'warning': warning, 'analysis': analysis if is_final else ''}

    return {'status': 'correct', 'msg': '', 'warning': warning, 'analysis': ''}


def check_basic_validity(intent_label, intent_model):
    """
    检查基础字段是否为空
    return: (is_valid, error_info)
    error_info: (error_type, error_msg) or (None, None)
    """
    # label为空
    if not intent_label:
        return False, 'label_error', 'label为空'

    # 输出为空
    if not intent_model:
        return False, 'model_error', '输出为空'

    return True, None, None


def check_language_consistency(intent_label, intent_model):
    """
    检查语言提取是否准确
    return: (is_valid, error_msg or None)
    """
    language_label = intent_label.get('language')
    language_model = intent_model.get('language')

    if not language_label:
        return False, 'label_error', 'label语种为空'  # 特殊错误类型，需主函数处理

    if not language_model:
        return False, 'model_error', '未提取语种'

    if language_model.lower() != language_label.lower():
        return False, 'model_error', '语种判断错误'

    return True, None, None


def check_task_structure(intent_label, intent_model):
    """
    检查任务数量和意图列表是否一致
    return: (is_valid, error_msg or None)
    """
    # 任务数量是否一致
    task_label = intent_label.get('task_decomposition')
    task_model = intent_model.get('task_decomposition')

    if not task_label:
        return False, 'label_error', 'label任务拆解为空'

    if len(task_model) != len(task_label):
        return False, 'model_error', 'output和label任务数量不一致'

    # 判断任务中意图是否一致(打乱顺序)
    task_intent_label = sorted([t.get('intent', '') for t in task_label])
    task_intent_model = sorted([t.get('intent', '') for t in task_model])

    if task_intent_model != task_intent_label:
        return False, 'model_error', '意图识别错误'

    return True, None, None


def evaluate_subtask_with_llm(output_subtask, label_subtask, llm):
    """
    使用LLM评估sub_task
    return: (is_correct, error_reason, llm_analysis)
    """
    prompt = get_sub_task_compare_prompt(output_subtask, label_subtask)
    logging.debug("以下是模型输入：\n%s", prompt)

    response = llm.request_retry(prompt)
    logging.debug("以下是模型输出：\n%s", response)
    logging.debug("============================\n")

    check_result = response.get('quality_check', {})
    llm_analysis = check_result.get('reasoning', '')

    # LLM判断正确
    if check_result.get('final_result') == 'Correct':
        return True, None, llm_analysis

    # LLM判断错误的具体分支
    if not convert_str_to_bool(check_result.get('same_intent')):
        return False, 'sub_task意图错误', llm_analysis

    if convert_str_to_bool(check_result.get('hallucination')):
        return False, 'sub_task存在幻觉', llm_analysis

    if not convert_str_to_bool(check_result.get('comprehensive_information')):
        return False, 'sub_task信息缺失', llm_analysis

    return False, 'sub_task内容错误', llm_analysis


def compare_single_task(output_task, label_task, task_idx, llm):
    """
    比对单个任务详情
    return: (is_correct, error_info, llm_analysis)
    """
    # 全比对
    if output_task == label_task:
        return True, None, None

    # 判断intent是否匹配
    label_intent = label_task.get('intent')
    output_intent = output_task.get('intent')

    if not label_intent:
        return False, ('label_error', f"label第{task_idx}个intent为空"), None

    if output_intent != label_intent:
        return False, ('model_error', f"第{task_idx + 1}个intent错误"), None

    # 判断label subtask是否为空
    label_subtask = label_task.get('sub_task')
    if not label_subtask:
        return False, ('label_error', f"label第{task_idx + 1}个sub_task为空"), None

    # 判断output subtask是否为空
    output_subtask = output_task.get('sub_task')
    if not output_subtask:
        return False, ('model_error', f"第{task_idx + 1}个sub_task为空"), None

    # 判断模型subtask是否完全匹配
    if output_subtask == label_subtask:
        return True, None, None

    # 不能直接匹配，且不调用大模型评测
    if not llm:
        return False, ('model_error', f"第{task_idx + 1}个sub_task错误"), None

    # 调用大模型评测
    is_correct, reason, analysis = evaluate_subtask_with_llm(output_subtask, label_subtask, llm)
    if not is_correct:
        return False, ('model_error', f"第{task_idx + 1}个{reason}"), analysis

    return True, None, analysis


def compare_react_answer_round(pair, round_idx, context, tool_result, llm):
    """比对单轮最终回答"""
    output = pair.get('output')
    label = pair.get('label')
    c_out, c_lbl = output.get('content', {}), label.get('content', {})
    out_fa, lbl_fa = c_out.get('final_answer'), c_lbl.get('final_answer')
    analysis = ""

    if not lbl_fa:
        return False, 'label_error', f'label第{round_idx + 1}轮final_answer为空', analysis
    if lbl_fa == 'Agent stopped due to iteration limit or time limit.':
        return False, 'label_error', f"label第{round_idx + 1}轮final_answer超过轮次上限", analysis

    if c_out.get('tool_name') or c_out.get('args') or not out_fa:
        return False, 'model_error', f"第{round_idx + 1}轮融合回复时机判断错误", analysis
    if out_fa == 'Agent stopped due to iteration limit or time limit.':
        return False, 'model_error', f"第{round_idx + 1}轮final_answer超过轮次上限", analysis

    lang_result, _ = language_check(context.get('language', '').lower(), [out_fa])
    if not lang_result:
        return False, 'model_error', f'第{round_idx + 1}轮final_answer语言错误', analysis

    if llm:
        intent, sub_task = context.get('intent'), context.get('sub_task')
        if intent == "API":
            prompt = get_api_final_answer_compare_prompt(out_fa, sub_task, tool_result)
        else:
            prompt = get_qa_final_answer_compare_prompt(out_fa, lbl_fa)

        response = llm.request_retry(prompt)
        check = response.get('quality_check', {})
        analysis = check.get('reasoning', '')

        if check.get('final_result') != 'Correct':
            if not convert_str_to_bool(check.get('comprehensive_information')):
                return False, 'model_error', f"第{round_idx + 1}轮信息缺失", analysis
            if not convert_str_to_bool(check.get('coherence')):
                return False, 'model_error', f"第{round_idx + 1}轮语句不通顺", analysis
            return False, 'model_error', f"第{round_idx + 1}轮内容错误", analysis

    return True, None, None, analysis


def compare_react_tool_round(output, label, round_idx):
    """比对单轮工具调用"""
    c_out, c_lbl = output.get('content', {}), label.get('content', {})
    tool_result = c_out.get('tool_result')

    if c_out.get('final_answer'):
        return False, 'model_error', f"第{round_idx + 1}轮工具调用时机判断错误", tool_result
    if c_lbl.get('tool_name') == '_Exception':
        return False, 'label_error', f"label第{round_idx + 1}轮工具调用解析错误", tool_result
    if c_out.get('tool_name') == '_Exception':
        return False, 'model_error', f"第{round_idx + 1}轮工具调用解析错误", tool_result
    if c_out.get('tool_name') != c_lbl.get('tool_name'):
        return False, 'model_error', f"第{round_idx + 1}轮工具调用错误", tool_result

    # 参数比对
    args_out, args_lbl = c_out.get('args'), c_lbl.get('args')
    if args_out != args_lbl:
        if len(args_out) != len(args_lbl):
            return False, 'model_error', f"第{round_idx + 1}轮参数数量错误", tool_result
        if set(args_out.keys()) != set(args_lbl.keys()):
            return False, 'model_error', f"第{round_idx + 1}轮参数名错误", tool_result
        for k, v in args_out.items():
            if v != args_lbl[k]:
                return False, 'model_error', f"第{round_idx + 1}轮{k}参数值错误", tool_result

    return True, None, None, tool_result
