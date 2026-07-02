from tools.online_data_process.label_generate.rag_label.processors.rag_label_generator import RagLabelGenerator


class RagLabelProcessor:
    """RAG标签处理器"""
    def __init__(self):
        self.rag_label_generator = RagLabelGenerator()

    def _generate_labels_for_category(self, category: str) -> dict:
        """为单个category生成多语言标签"""
        return {
            lang: self.rag_label_generator.generate_rag_label(category, lang)
            for lang in ["en", "ar"]
        }

    def process_item_by_first_category(self, item: dict) -> tuple[bool, dict]:
        """只处理第一个category"""
        try:
            categories = item.get("categories", [])
            if categories:
                item["rag_labels"] = self._generate_labels_for_category(categories[0])
            return True, item
        except Exception as e:
            item["rag_labels"] = {"en": [], "ar": []}
            return True, item

    def process_item_by_all_categories(self, item: dict) -> tuple[bool, dict]:
        """处理所有categories"""
        try:
            categories = item.get("categories", [])
            item["rag_labels"] = [
                self._generate_labels_for_category(cat)
                for cat in categories
            ]
            return True, item
        except Exception as e:
            item["rag_labels"] = []
            return True, item
