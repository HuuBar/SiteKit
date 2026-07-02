import pandas as pd
import os


def get_categories(categories_path):
    categories_data = {}
    try:
        if not os.path.exists(categories_path):
            raise FileNotFoundError(f"有网场景下的问题列表文件 不存在: {categories_path}")
        # 读取文件
        df = pd.read_excel(categories_path, sheet_name="有网场景下问题列表")
        # 遍历并保存DataFrame每一行
        for _, row in df.iterrows():
            category = str(row['归类']).strip() if pd.notna(row['归类']) else ''
            intent = str(row['intent']).strip() if pd.notna(row['intent']) else '' # 取值: QA/API
            category_type = str(row['问题类型']).strip() if pd.notna(row['问题类型']) else '' # 取值: 方法/ 确认/ 问题解决方法/ 指令
            answer = str(row['答复']).strip() if pd.notna(row['答复']) else ''
            param_explain = str(row['参数']).strip()# 参数说明，给api类需要澄清参数是接口使用
            param_num = str(row['参数个数']).strip()# 参数说明，给api类需要澄清参数是接口使用
            output_item = {
                "intent":intent,
                "category_type":category_type,
                "answer":answer,
                "param_explain":param_explain,
                "param_num":param_num
            }
            categories_data[category] = output_item
        print(f"成功读取 有网场景下的问题列表 {len(categories_data)} 条有效记录")
        return categories_data
    except Exception as e:
        print(f"读取有网场景下的问题列表 文件时发生错误: {str(e)}")
        return None
