#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
完整还原脚本（包含占位符）
功能: 还原数据并包含占位符信息
"""

import csv
import json


def load_line_content_table(file_path):
    """加载行内容表"""
    line_table = {}
    with open(file_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            line_id = int(row['line_id'])
            line_table[line_id] = {
                'cn_line': row['cn_line'],
                'en_line': row['en_line'],
                'placeholder': row['placeholder']
            }
    return line_table


def load_mapping(file_path):
    """加载映射关系表"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def restore_record_with_params(line_ids, line_table):
    """还原单条记录（包含占位符）"""
    cn_lines = [line_table[lid]['cn_line'] for lid in line_ids]
    en_lines = [line_table[lid]['en_line'] for lid in line_ids]
    placeholders = [line_table[lid]['placeholder'] for lid in line_ids]

    cn_content = '\n'.join(cn_lines)
    en_content = '\n'.join(en_lines)

    # 合并占位符（去重）
    all_placeholders = []
    seen = set()
    for ph in placeholders:
        if ph and ph not in seen:
            all_placeholders.append(ph)
            seen.add(ph)

    # 合并为一个字符串
    placeholder_str = '; '.join(all_placeholders) if all_placeholders else ''

    return cn_content, en_content, placeholder_str


def main():
    """主函数"""
    line_table_file = "line_content_table.csv"
    mapping_file = "record_line_mapping.json"
    original_file = "MBB_trans_cleaned.csv"
    output_file = "restored_data_full.csv"

    print("="*80)
    print("完整还原数据（包含占位符）")
    print("="*80)
    print()

    # 加载数据
    print("正在加载数据...")
    line_table = load_line_content_table(line_table_file)
    mapping = load_mapping(mapping_file)

    # 加载原始数据
    original_data = {}
    encodings = ['utf-8-sig', 'utf-8', 'gbk', 'gb18030']

    for encoding in encodings:
        try:
            with open(original_file, 'r', encoding=encoding) as f:
                reader = csv.DictReader(f)
                for row in reader:
                    original_data[row['code_id']] = {
                        'cn': row['answer_cn'],
                        'en': row['answer_en'],
                        'params': row['en_params']
                    }
            print(f"原始数据加载成功 (编码: {encoding})")
            break
        except:
            continue

    print(f"  行内容表: {len(line_table)} 行")
    print(f"  映射关系: {len(mapping)} 条记录")
    print(f"  原始数据: {len(original_data)} 条记录")
    print()

    # 还原并保存
    print("正在还原数据...")
    restored_data = []

    for record_id in mapping:
        if record_id not in original_data:
            print(f"  警告: 记录 {record_id} 在原始数据中不存在")
            continue

        # 还原
        line_ids = mapping[record_id]
        restored_cn, restored_en, restored_params = restore_record_with_params(line_ids, line_table)

        # 原始数据
        original_cn = original_data[record_id]['cn']
        original_en = original_data[record_id]['en']
        original_params = original_data[record_id]['params']

        # 对比
        original_cn_clean = '\n'.join([line.strip() for line in original_cn.split('\n')])
        original_en_clean = '\n'.join([line.strip() for line in original_en.split('\n')])

        cn_match = restored_cn == original_cn_clean
        en_match = restored_en == original_en_clean

        # 对比占位符（去除空格后对比）
        restored_params_clean = restored_params.strip()
        original_params_clean = original_params.strip()
        params_match = restored_params_clean == original_params_clean

        restored_data.append({
            'record_id': record_id,
            'restored_cn': restored_cn,
            'restored_en': restored_en,
            'restored_params': restored_params,
            'original_cn': original_cn_clean,
            'original_en': original_en_clean,
            'original_params': original_params_clean,
            'cn_match': cn_match,
            'en_match': en_match,
            'params_match': params_match
        })

    # 保存还原数据
    print(f"\n正在保存还原数据到: {output_file}")
    with open(output_file, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow([
            'record_id',
            'restored_cn',
            'restored_en',
            'restored_params',
            'original_cn',
            'original_en',
            'original_params',
            'cn_match',
            'en_match',
            'params_match'
        ])
        for item in restored_data:
            writer.writerow([
                item['record_id'],
                item['restored_cn'],
                item['restored_en'],
                item['restored_params'],
                item['original_cn'],
                item['original_en'],
                item['original_params'],
                item['cn_match'],
                item['en_match'],
                item['params_match']
            ])

    print(f"还原数据已保存")

    # 统计
    cn_match_count = sum(1 for item in restored_data if item['cn_match'])
    en_match_count = sum(1 for item in restored_data if item['en_match'])
    params_match_count = sum(1 for item in restored_data if item['params_match'])
    all_match_count = sum(1 for item in restored_data if item['cn_match'] and item['en_match'] and item['params_match'])

    print(f"\n{'='*80}")
    print(f"对比结果")
    print(f"{'='*80}")
    
    # 校验restored_data非空
    if not restored_data or len(restored_data) == 0:
        print("  错误: 还原数据为空，无法进行对比统计")
        return
    
    print(f"  中文匹配: {cn_match_count}/{len(restored_data)} ({cn_match_count/len(restored_data)*100:.1f}%)")
    print(f"  英文匹配: {en_match_count}/{len(restored_data)} ({en_match_count/len(restored_data)*100:.1f}%)")
    print(f"  占位符匹配: {params_match_count}/{len(restored_data)} ({params_match_count/len(restored_data)*100:.1f}%)")
    print(f"  全部匹配: {all_match_count}/{len(restored_data)} ({all_match_count/len(restored_data)*100:.1f}%)")

    # 显示占位符不匹配的记录
    params_mismatches = [item for item in restored_data if not item['params_match']]

    if params_mismatches:
        print(f"\n{'='*80}")
        print(f"占位符不匹配的记录 ({len(params_mismatches)}条)")
        print(f"{'='*80}")

        for i, item in enumerate(params_mismatches[:10], 1):
            print(f"\n{i}. {item['record_id']}")
            print(f"   还原占位符: {item['restored_params'][:80]}")
            print(f"   原始占位符: {item['original_params'][:80]}")

    print(f"\n{'='*80}")


if __name__ == "__main__":
    main()
