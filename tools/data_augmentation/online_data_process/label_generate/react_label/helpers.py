import re
from tools.online_data_process.label_generate.config.config import zero_param_tools, one_param_tools, \
    SCENARIO_API_MAPPING
from tools.online_data_process.utils.rag_data_loader import RagDataLoader


def get_sub_task_info(intent_label):
    """获取第一个非OTHER的sub_task、intent、task_num"""
    try:
        if not intent_label or "task_decomposition" not in intent_label:
            return {}

        task_decomposition = intent_label["task_decomposition"]
        for item in task_decomposition:
            intent = item.get("intent", "")
            if intent.upper() != "OTHER":
                return item
        return {}
    except Exception as e:
        print(f"❌ 获取子任务信息失败: {e}")
        return {}


def get_tool_name(categories):
    """获取tool_name"""
    if not categories:
        return [None]
    return [SCENARIO_API_MAPPING.get(categories[0])]


def get_answer(categories, language):
    """获取答案"""
    data_loader = RagDataLoader()
    try:
        if not categories:
            return ""
        category = categories[0]
        knowledge = data_loader.category_knowledges.get(category, "")
        if knowledge:
            if language == "en":
                return knowledge.get("answer_en", "")
            elif language == "ar":
                return knowledge.get("answer_ar", "")
        return ""
    except Exception as e:
        print(f"❌ 获取答案失败: {e}")
        return ""


def check_tool_in_react_label(tool_info, label_name=""):
    """检查并修复react_label中的工具调用"""
    try:
        tool_name = tool_info["content"].get("tool_name", "")
        args = tool_info["content"].get("args", {})

        print(f"🔧 {label_name} 检查工具: {tool_name}, 参数: {args}")

        # 判断工具参数个数
        if tool_name in zero_param_tools:
            # 参数列表应该为空
            print(f"📋 {label_name} 零参数工具，清空参数")
            args = {}
        elif tool_name in one_param_tools.keys():
            # 参数名替换
            if len(args.keys()) == 1:
                value = list(args.values())[0]
                key_name = one_param_tools.get(tool_name, "")
                if key_name:
                    args = {key_name: value.strip()}
                    print(f"✏️ {label_name} 单参数工具，参数名修正为: {key_name}={value}")

        # 更新参数
        tool_info["content"]["args"] = args
        return tool_info

    except Exception as e:
        print(f"❌ {label_name} 工具检查出错: {e}")
        return tool_info

def clean_tool_name(tool_name):
    """清理工具名，移除括号等格式错误"""
    if not isinstance(tool_name, str):
        return tool_name

    # 移除括号和其他可能的格式问题
    cleaned = re.sub(r'\(\)', '', tool_name)  # 移除空括号
    cleaned = re.sub(r'\(.*?\)', '', cleaned)  # 移除带参数的括号
    cleaned = cleaned.strip()  # 移除前后空格

    return cleaned
