from typing import List, Optional, Dict
from tools.online_data_process.label_generate.config.config import TOOL_CATEGORY_MAPPING, SCENARIO_API_MAPPING
from tools.online_data_process.utils.rag_data_loader import RagDataLoader


class RagLabelGenerator:
    def __init__(self):
        self.data_loader = RagDataLoader()

    def generate_rag_label(self, category: str, language: str) -> Dict:
        """生成RAG标签"""
        category_for_answer = TOOL_CATEGORY_MAPPING.get(category, category)
        answer = self._get_answer(category_for_answer, language)
        tool_names = self._get_tool_names(category)

        return {
            "knowledge": {category_for_answer: answer},
            "tools": [self._get_tool_info(tool_name) for tool_name in tool_names if tool_name]
        }

    def _get_answer(self, category: str, language: str) -> str:
        """获取答案"""
        try:
            knowledge = self.data_loader.category_knowledges.get(category, {})
            if knowledge:
                if language == "en":
                    return knowledge.get("answer_en", "")
                elif language == "ar":
                    return knowledge.get("answer_ar", "")
            return ""
        except Exception as e:
            print(f"❌ 获取答案失败: {e}")
            return ""

    def _get_tool_names(self, category: str) -> List[Optional[str]]:
        """获取工具名列表"""
        if not category:
            return [None]
        return [SCENARIO_API_MAPPING.get(category)]

    def _get_tool_info(self, tool_name: str) -> Optional[Dict]:
        """获取工具信息"""
        if tool_name:
            return self.data_loader.tools_desc.get(tool_name)
        return None
