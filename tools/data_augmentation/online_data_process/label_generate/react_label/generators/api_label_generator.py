import time
from langchain_core.messages import HumanMessage, AIMessage

from tools.online_data_process.label_generate.config.config import ALL_TOOLS
from tools.online_data_process.label_generate.react_label.helpers import clean_tool_name, check_tool_in_react_label, \
    get_tool_name
from tools.online_data_process.label_generate.react_label.llm.response_gen import ResponseGenerator
from tools.online_data_process.utils.llm.langchain_llm import RequestChatModel


class ApiReactLabelGenerator:
    '''
        根据intent_label生成react_label
    '''
    def __init__(self):
        llm = RequestChatModel()
        self.response_generator = ResponseGenerator(llm)

    def get_langchain_history(self, history):
        # 将字典格式的history转换为BaseMessage对象
        langchain_history = []
        if history:
            try:
                for i, item in enumerate(history):
                    role = item.get("role", "")
                    content = item.get("content", "")

                    if role == "user":
                        message_obj = HumanMessage(content=content)
                        langchain_history.append(message_obj)
                    elif role == "assistant":
                        message_obj = AIMessage(content=content)
                        langchain_history.append(message_obj)

            except Exception as e:
                print(f"❌ history转换失败: {str(e)}")
                langchain_history = []
        else:
            langchain_history = []
        return langchain_history

    def react_label_for_api(self, sub_task_info, history, categories, language) -> list:
        """为包含工具的item生成react标签"""
        try:
            react_label = []

            # 检查子任务信息
            sub_task = sub_task_info.get("sub_task", "")
            if not sub_task:
                print(f"⚠️ 子任务信息为空，无法调用API ({language})")
                return []

            # 检查工具映射
            tool_name = get_tool_name(categories)
            if not tool_name or not tool_name[0]:
                print(f"⚠️ 未找到分类 {categories[0] if categories else 'Unknown'} 对应的工具 ({language})")
                return []

            message = HumanMessage(content=sub_task)
            print(f"🔧 正在调用工具处理查询 ({language}): {sub_task[:50]}...")
            history = self.get_langchain_history(history)

            response = self.response_generator.run(message, tool_name, history)

            if not hasattr(response, 'react_tool_calls') or not response.react_tool_calls:
                print(f"⚠️ 工具调用结果为空 ({language})")
                return []

            tool_call = response.react_tool_calls[-1]  # 取倒数第一条工具调用结果

            react_message_for_call_tools = {
                "role": "assistant",
                "content": {
                    "thought": tool_call.get('thought', ''),
                    "tool_name": tool_call.get('name', ''),
                    "args": tool_call.get('args', {}),
                    "tool_result": tool_call.get('result', ''),
                }
            }

            react_message_for_final_answer = {
                "role": "assistant",
                "content": {
                    "thought": "I now know the final answer",
                    "final_answer": getattr(response, 'content', '')
                }
            }

            react_label.append(react_message_for_call_tools)
            react_label.append(react_message_for_final_answer)
            return react_label

        except Exception as e:
            print(f"❌ API调用失败 ({language}): {e}")
            return []

    def retry_react_label_for_api(self, sub_task_info, history, categories, language) -> list:
        max_retries = 10
        attempt = 0
        while attempt < max_retries:
            try:
                react_label = self.react_label_for_api(sub_task_info, history, categories, language)
                # 检查结果
                # 1. 失败重跑
                # 如何定义失败呢？-> 超轮次或执行异常
                if not react_label or len(react_label) != 2:
                    print(f"尝试 {attempt + 1}: 结果长度异常")
                    attempt += 1
                    time.sleep(1)
                    continue

                # 如何定义失败呢？-> "final_answer": "Agent stopped due to iteration limit or time limit."
                if react_label[1]["content"]["final_answer"] == "Agent stopped due to iteration limit or time limit.":
                    print(f"尝试 {attempt + 1}: Agent stopped due to iteration limit or time limit ")
                    attempt += 1
                    time.sleep(1)
                    continue

                # 刷新tool_name
                tool_name = react_label[0]["content"]["tool_name"]
                cleaned_name = clean_tool_name(tool_name)
                react_label[0]["content"]["tool_name"] = cleaned_name

                # 如何定义失败呢？-> tool_name不在正常的范围内
                if cleaned_name not in ALL_TOOLS:
                    print(f"尝试 {attempt + 1}: 工具名 {cleaned_name} 不在合法范围内")
                    attempt += 1
                    time.sleep(1)
                    continue

                # 2. 刷新args
                # 检查并更新工具参数
                tool_info = react_label[0]
                react_label[0] = check_tool_in_react_label(tool_info)
                return react_label
            except Exception as e:
                # 捕获可能的网络错误或代码解析错误
                print(f"尝试 {attempt + 1}: 发生异常 {e}")
                attempt += 1
                time.sleep(1)  # 异常后稍微停顿
        return []
