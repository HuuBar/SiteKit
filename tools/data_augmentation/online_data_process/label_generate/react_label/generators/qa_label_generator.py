from tools.online_data_process.label_generate.react_label.helpers import get_answer


class QaReactLabelGenerator:
    '''
        根据intent_label生成react_label
    '''
    def __init__(self):
        pass

    def react_label_for_qa_with_tool(self, categories, language):
        try:
            react_label = []
            answer = get_answer(categories, language)
            react_message_for_call_tools = {}
            if categories[0] == "SIM卡上网慢":
                react_message_for_call_tools = {
                    "role": "assistant",
                    "content": {
                        "thought": "检查当前网络信号",
                        "tool_name": "get_signal",
                        "args": {},
                        "tool_result": "当前网络信号质量良好。",
                    }
                }
            elif categories[0] == "网线连接电脑，通过DHCP或PPPOE上网时，测速低":
                react_message_for_call_tools = {
                    "role": "assistant",
                    "content": {
                        "thought": "检查当前网络速度",
                        "tool_name": "get_ethernet_speed",
                        "args": {},
                        "tool_result": "当前网络速度为300Mbps。",
                    }
                }
            if react_message_for_call_tools:
                react_label.append(react_message_for_call_tools)
                answer = react_message_for_call_tools["content"]["tool_result"] + answer

            react_message_for_final_answer = {
                "role": "assistant",
                "content": {
                    "thought": "当前信息充足，已能解决用户问题，直接生成答案回复用户。",
                    "final_answer": answer
                }
            }
            react_label.append(react_message_for_final_answer)
            return react_label
        except Exception as e:
            print(f"❌ 生成QA标签失败: {e}")
            return []

    def react_label_for_qa_without_tool(self, categories, language):
        """生成QA类型的react标签"""
        try:
            react_label = []
            answer = get_answer(categories, language)

            if not answer:
                print(f"⚠️ 未找到分类 {categories[0] if categories else 'Unknown'} 的 {language} 答案")
                return react_label

            react_message = {
                "role": "assistant",
                "content": {
                    "thought": "当前信息充足，已能解决用户问题，直接生成答案回复用户。",
                    "final_answer": answer
                }
            }
            react_label.append(react_message)
            print(f"✅ 直接使用知识库回答 ({language})")
            return react_label
        except Exception as e:
            print(f"❌ 生成QA标签失败: {e}")
            return []

    def react_label_for_qa(self, categories, language):
        if categories[0] == "SIM卡上网慢" or categories[0] == "网线连接电脑，通过DHCP或PPPOE上网时，测速低":
            react_label = self.react_label_for_qa_with_tool(categories, language)
        else:
            react_label = self.react_label_for_qa_without_tool(categories, language)
        return react_label
