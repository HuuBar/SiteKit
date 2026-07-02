#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
步骤1: 数据清洗
功能: 读取CSV数据，去除空行，保存清洗后的数据
"""

import csv
import os

def clean_data(input_file, output_file):
    """
    清洗CSV数据，去除空行
    
    Args:
        input_file: 输入CSV文件路径
        output_file: 输出CSV文件路径
    
    Returns:
        清洗后的数据列表
    """
    # 读取CSV数据
    data = []
    total_rows = 0  # 总行数计数器
    with open(input_file, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        header = next(reader)  # 读取表头
        print(f"表头: {header[:4]}")
        print(f"表头字段数: {len(header)}\n")
        
        for row_num, row in enumerate(reader, start=2):  # 从第2行开始(第1行是表头)
            total_rows += 1
            # 确保至少有4列
            while len(row) < 4:
                row.append('')
            
            code_id = row[0].strip()
            answer_en = row[1].strip()
            answer_cn = row[2].strip()
            en_params = row[3].strip()
            
            # 检查是否为空行(所有关键字段都为空)
            if code_id or answer_en or answer_cn:
                data.append({
                    'row_num': row_num,
                    'code_id': code_id,
                    'answer_en': answer_en,
                    'answer_cn': answer_cn,
                    'en_params': en_params
                })
    
    empty_rows = total_rows - len(data)  # 计算实际去除的空行数
    print(f"原始数据总行数: {total_rows + 1}")  # +1 是表头
    print(f"去除空行后有效数据: {len(data)} 行")
    print(f"去除的空行数: {empty_rows}")
    
    # 保存清洗后的数据到新文件
    with open(output_file, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(['row_num', 'code_id', 'answer_en', 'answer_cn', 'en_params'])
        for item in data:
            writer.writerow([item['row_num'], item['code_id'], item['answer_en'], item['answer_cn'], item['en_params']])
    
    print(f"\n已保存清洗后的数据到: {output_file}")
    print(f"文件大小: {os.path.getsize(output_file):,} 字节")
    
    return data


if __name__ == "__main__":
    input_file = "MBB_trans_temp.csv"
    output_file = "MBB_trans_cleaned.csv"
    
    data = clean_data(input_file, output_file)
    
    # 显示前3条数据
    print("\n前3条数据预览:")
    for i, item in enumerate(data[:3], 1):
        print(f"\n{i}. 行号: {item['row_num']}")
        print(f"   ID: {item['code_id']}")
        print(f"   英文长度: {len(item['answer_en'])} 字符")
        print(f"   中文长度: {len(item['answer_cn'])} 字符")
