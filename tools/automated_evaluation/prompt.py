def get_sub_task_compare_prompt(target_sub_task, origin_sub_task):
    prompt = f"""你是一个专业的审核专家，擅长判断【目标任务】和【原始任务】的相似程度，同时判断【目标任务】是否符合其他生成要求。

【审核规则】
1. 判断【目标任务】的语言是否与【原始任务】相同。
2. 判断【目标任务】的意图是否与【原始任务】相同，陈述现象和询问这种现象的原因视为相同。
3. 判断【目标任务】的信息是否均来源于【原始任务】，无额外幻觉信息。
4. 判断【目标任务】的重要信息是否齐全，【原始任务】的参数和特殊要求均完整的出现在【目标任务】中。
请注意：信息齐全只需要判断关键参数和特殊要求，句式（疑问句/陈述句）、语句情绪（生气等）、副词（严重/突然等）不需要完全一致。
关键参数：如修改某个配置项的值。

【输出要求】
请严格按照以下Json格式输出你的评估结果，不能包含多余的注释等信息，输出内容必须能用Json解析：

{{
    "original_task": "【原始任务】",
    "target_task": "【目标任务】",
    "quality_check": {{
        "same_language": "True/False，语言是否相同",
        "same_intent": "True/False，意图是否相同",
        "hallucination": "True/False，是否存在幻觉",
        "comprehensive_information": "True/False，重要信息是否齐全",
        "reasoning": "评估结果说明，请用中文输出",
        "final_result": "Correct/Fault，根据以上四个指标得出最终结果，same_language、same_intent、comprehensive_information三个指标为True且hallucination为False才能为Correct，否则为Fault"
    }}
}}

【原始任务】
{origin_sub_task}

【目标任务】
{target_sub_task}
"""
    return prompt


def get_qa_final_answer_compare_prompt(target_answer, origin_answer):
    prompt = f"""你是一个专业的审核专家，擅长判断【最终答案】与【参考答案】的相似程度，同时判断【最终答案】是否符合其他生成要求。

【审核规则】
1. 判断【最终答案】的语言是否与【参考答案】相同。
2. 判断【最终答案】的重要信息是否齐全，【参考答案】的排查步骤或执行结果均完整的出现在【最终答案】中。
3. 判断【最终答案】的语句是否通顺、自然，无乱码或无意义字符。

【输出要求】
请严格按照以下Json格式输出你的评估结果，不能包含多余的注释等信息，输出内容必须能用Json解析：

{{
    "reference_answer": "【参考答案】",
    "final_answer": "【最终答案】",
    "quality_check": {{
        "same_language": "True/False，语言是否相同",
        "comprehensive_information": "True/False，重要信息是否齐全",
        "coherence": "True/False，语句是否通顺",
        "reasoning": "评估结果说明，请用中文输出",
        "final_result": "Correct/Fault，根据以上三个指标得出最终结果，三个指标均为True才能为Correct，否则为Fault"
    }}
}}

【参考答案】
{origin_answer}

【最终答案】
{target_answer}
"""
    return prompt


def get_api_final_answer_compare_prompt(target_answer, query, tool_result):
    prompt = f"""你是一个专业的审核专家，擅长根据【用户query】和【工具执行结果】，判断【最终答案】生成是否准确、能满足用户要求。

【审核规则】
1. 判断【最终答案】的语言是否与【用户query】相同。
2. 判断【工具执行结果】是否已满足【用户query】的要求。
3. 如果【工具执行结果】已满足【用户query】的要求，则判断【最终答案】是否包含【工具执行结果】的所有信息，并准确无误回复用户。
4. 如果【工具执行结果】无法满足【用户query】的要求，则【最终答案】需要包含以下两个内容：
4.1 如果部分满足了【用户query】，则【最终答案】需要向用户说明已完成的部分；
4.2 同时需要对未满足的部分进行澄清追问，如参数缺失/错误/或意图模糊时需要追问用户补充信息。
请注意：【最终答案】不需要回应用户的语气和情绪，只需回应用户要求即可。
5. 判断【最终答案】的语句是否通顺、自然，无乱码或无意义字符。

【输出要求】
请严格按照以下Json格式输出你的评估结果，不能包含多余的注释等信息，输出内容必须能用Json解析：

{{
    "query": "【用户query】",
    "tool_result": "【工具执行结果】",
    "final_answer": "【最终答案】",
    "quality_check": {{
        "same_language": "True/False，语言是否相同",
        "comprehensive_information": "True/False，根据【审核规则】2~4判断重要信息是否齐全合理",
        "coherence": "True/False，语句是否通顺",
        "reasoning": "评估结果说明，请用中文输出",
        "final_result": "Correct/Fault，根据以上三个指标得出最终结果，三个指标均为True才能为Correct，否则为Fault"
    }}
}}

【用户query】
{query}

【工具执行结果】
{tool_result}

【最终答案】
{target_answer}
"""
    return prompt
