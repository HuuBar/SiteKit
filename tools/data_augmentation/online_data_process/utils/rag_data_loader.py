from tools.online_data_process.label_generate.config.config import KNOWLEDGE_FILE_PATH, TOOLS_FILE_PATH
from tools.online_data_process.utils.file_processor import FileProcessor
from typing import Dict


class RagDataLoader:
    def __init__(self):
        self.category_knowledges = self._load_category_knowledge()
        self.tools_desc = self._load_tools_description()
        self.processor = FileProcessor()

    def _load_category_knowledge(self) -> Dict:
        """加载分类知识库"""
        try:
            knowledges = self.processor.load_json_data(KNOWLEDGE_FILE_PATH)
            category_knowledges = {}
            for item in knowledges:
                if "category" in item:
                    category_knowledges[item["category"]] = item
            print(f"✅ 成功加载 {len(category_knowledges)} 个分类知识")
            return category_knowledges
        except Exception as e:
            print(f"❌ 加载知识库失败: {e}")
            return {}

    def _load_tools_description(self) -> Dict:
        """加载工具描述"""
        try:
            tools_info = self.processor.load_json_data(TOOLS_FILE_PATH)
            tools_description = {}
            for item in tools_info:
                tool_name = item['description']['function']['name']
                tools_description[tool_name] = item['description']
            return tools_description
        except Exception as e:
            print(f"❌ 加载工具描述失败: {e}")
            return {}
