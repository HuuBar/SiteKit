#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
步骤2: 对比中英文行数（更新版）
功能: 对比每行中英文内容的行数，输出差异报告
"""

import csv
import os

def count_lines(text):
    """
    统计文本行数（去除空行）
    
    Args:
        text: 输入文本
    
    Returns:
        有效行数
    """
    if not text or not text.strip():
        return 0
    # 按换行符分割，去除空行
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    return len(lines)


def compare_line_counts(input_file, report_file):
    """
    对比中英文行数并生成报告
    
    Args:
        input_file: 输入CSV文件路径（清洗后的数据）
        report_file: 差异报告输出文件路径
    
    Returns:
        差异列表
    """
    # 读取清洗后的数据
    data = []
    with open(input_file, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            data.append(row)
    
    print(f"总数据行数: {len(data)}")
    print("\n开始对比每行中英文内容的行数...\n")
    
    # 对比分析
    differences = []
    match_count = 0
    
    for item in data:
        row_num = item['row_num']
        code_id = item['code_id']
        answer_en = item['answer_en']
        answer_cn = item['answer_cn']
        
        en_lines = count_lines(answer_en)
        cn_lines = count_lines(answer_cn)
        
        if en_lines != cn_lines:
            differences.append({
                'row_num': row_num,
                'code_id': code_id,
                'en_lines': en_lines,
                'cn_lines': cn_lines,
                'diff': abs(en_lines - cn_lines),
                'answer_en': answer_en[:100] + '...' if len(answer_en) > 100 else answer_en,
                'answer_cn': answer_cn[:100] + '...' if len(answer_cn) > 100 else answer_cn
            })
        else:
            match_count += 1
    
    print(f"行数匹配: {match_count} 条")
    print(f"行数不匹配: {len(differences)} 条")
    
    # 校验data非空
    if not data or len(data) == 0:
        print("错误: 数据为空，无法计算匹配率")
        return differences
    
    print(f"匹配率: {match_count/len(data)*100:.1f}%")
    
    # 输出差异详情
    if differences:
        print("\n" + "="*80)
        print("行数差异详情:")
        print("="*80)
        
        for i, diff in enumerate(differences, 1):
            print(f"\n【差异 {i}】")
            print(f"  Excel行号: {diff['row_num']}")
            print(f"  ID: {diff['code_id']}")
            print(f"  英文行数: {diff['en_lines']}")
            print(f"  中文行数: {diff['cn_lines']}")
            print(f"  差异: {diff['diff']} 行")
            print(f"\n  英文内容预览:")
            print(f"    {diff['answer_en']}")
            print(f"\n  中文内容预览:")
            print(f"    {diff['answer_cn']}")
            print("-" * 80)
        
        # 保存差异报告
        with open(report_file, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(['序号', 'Excel行号', 'ID', '英文行数', '中文行数', '差异数', '英文预览', '中文预览'])
            for i, diff in enumerate(differences, 1):
                writer.writerow([
                    i, 
                    diff['row_num'], 
                    diff['code_id'], 
                    diff['en_lines'], 
                    diff['cn_lines'], 
                    diff['diff'],
                    diff['answer_en'],
                    diff['answer_cn']
                ])
        print(f"\n差异报告已保存到: {report_file}")
    else:
        print("\n[OK] 所有行的中英文行数完全匹配!")
    
    return differences


if __name__ == "__main__":
    input_file = "MBB_trans_cleaned.csv"
    report_file = "line_count_diff_report.csv"
    
    differences = compare_line_counts(input_file, report_file)
