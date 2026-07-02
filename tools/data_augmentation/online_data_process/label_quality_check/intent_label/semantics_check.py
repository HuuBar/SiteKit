import json
import logging
import os
import time
import httpx
from openai import OpenAI


def semantics_check(sub_tasks_text, query, history):
    # 构造 prompt
    prompt = f"""
你是一个语义校验助手，负责判断一组 sub_task 是否合理。这组sub_task是仅从query中拆解出来的一个或多个用户意图，同时history被作为背景补充以使得sub_task更加清晰，请根据以下四个维度进行判断：
1. **sub_task 完整性**：每个 sub_task 是否是一个独立可执行的完整指令？例如，只包含 "ON/OFF" 而没有操作对象，或操作对象是it这种代词而不是明确的实体。如果是API类型的sub_task是否包含必要的参数或打开、关闭等明确的动作意图？如果是QA类型的请求是否完整无歧义并可供回答？
2. **sub_task 数量正确性**：多个 sub_task 之间的核心语义（用户诉求）是否重复？是否完整覆盖了query中的所有诉求？是否将单个诉求拆成了多个sub_task？
3. **sub_task 顺序正确性**：多个 sub_task 之间是否有依赖关系（比如某个API的执行依赖于另外一个API先被执行）？如果存在依赖关系顺序是否为被依赖的sub_task在前？
4. **sub_task 分类正确性**：
   - 如果query是闲聊或或与路由器、短信、Wi-Fi、网络等路由器业务场景无关时，应识别为 OTHER 类型。
   - 并非OTHER类型的前提下，query为用户提问希望被解答或描述遇到的问题并寻求解决方案时，应识别为 QA 类型；
   - 并非OTHER类型的前提下，如果用户在query中要求帮助其完成某项任务或出现一个指令（如修改/打开/关闭等)和指令对应的实体（如某一功能、配置）时，应为 API 类型；
请根据以下输入判断是否通过语义校验，并严格按照以下Json格式输出你的评估结果，不能包含多余的注释等信息，输出内容必须能用Json解析：：
{{"is_valid": true 或 false，\n"reason": 从四个方面简要说明原因，例如，如果全部正确可以回答"sub_task的完整性、数量正确性、顺序正确性、分类正确性均校验通过"，如果存在校验不通过的维度可以回答"由于xxx原因，xx校验不通过"，\n}}
输入：
query: {query}\nhistory：{history}\nsub_tasks:{sub_tasks_text}
"""
    httpx_client = httpx.Client(verify=False, timeout=300)
    client = OpenAI(api_key="sk-00b0d6a2365d41c6b57087265fc61e8e", \
                    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",)
    response = None
    request_times = 0
    while not response and request_times < 100:
        request_times += 1
        if request_times > 1:
            time.sleep(10)
        try:
            response = client.chat.completions.create(
            model="qwq-32b",
            messages=[{"role": "user", "content": prompt}],
            stream=True
            )
            reasoning_content = ""  # 完整思考过程
            answer_content = ""  # 完整回复
            is_answering = False  # 是否进入回复阶段

            for chunk in response:
                delta = chunk.choices[0].delta

                # 只收集思考内容
                if hasattr(delta, "reasoning_content") and delta.reasoning_content is not None:
                    reasoning_content += delta.reasoning_content

                # 收到content，开始进行回复
                if hasattr(delta, "content") and delta.content:
                    if not is_answering:
                        is_answering = True
                    answer_content += delta.content
            response = answer_content



        except Exception as e:
            logging.error("模型请求异常，正在重试{}/100".format(request_times))

    # 解析模型输出
    try:
        json_response = json.loads(response.replace('```json', '').replace('```', ''), strict=False)
        return json_response.get("is_valid", False), json_response.get("reason")
    except Exception as e:
        return False, "模型返回格式错误，无法解析。"
