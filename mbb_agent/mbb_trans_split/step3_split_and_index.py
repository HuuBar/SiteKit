#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
步骤3: 中文行拆分与索引
功能: 
1. 将中文内容按行拆分
2. 去重并建立索引
3. 生成行内容表和映射关系表
"""

import csv
import json
import re
import os


def parse_en_params(en_params_str):
    """
    解析en_params字段，构建占位符映射
    
    Args:
        en_params_str: en_params字段内容
        例如: "%1$s=Advanced Settings\n%2$s=Wi-Fi"
    
    Returns:
        dict: {'%1$s': 'Advanced Settings', '%2$s': 'Wi-Fi'}
    """
    mapping = {}
    if not en_params_str or not en_params_str.strip():
        return mapping
    
    for line in en_params_str.split('\n'):
        line = line.strip()
        if '=' in line:
            parts = line.split('=', 1)
            placeholder = parts[0].strip()
            value = parts[1].strip()
            mapping[placeholder] = value
    
    return mapping


def extract_placeholders(text):
    """
    提取文本中的占位符
    
    Args:
        text: 输入文本
    
    Returns:
        list: 占位符列表，例如 ['%1$s', '%2$s']
    """
    # 匹配 %1$s, %2$s, %s 等格式
    placeholders = re.findall(r'%\d+\$s|%s', text)
    # 去重并保持顺序
    seen = set()
    result = []
    for ph in placeholders:
        if ph not in seen:
            seen.add(ph)
            result.append(ph)
    return result


def build_placeholder_str(placeholders, param_mapping):
    """
    构建占位符备注字符串
    
    Args:
        placeholders: 占位符列表
        param_mapping: en_params映射字典
    
    Returns:
        str: "%1$s=value1; %2$s=value2"
    """
    if not placeholders:
        return ""
    
    ph_list = []
    for ph in placeholders:
        if ph in param_mapping:
            ph_list.append(f"{ph}={param_mapping[ph]}")
        else:
            ph_list.append(ph)
    
    return "; ".join(ph_list)


def process_records(input_file):
    """
    处理所有记录，拆分行并建立索引
    
    Args:
        input_file: 输入CSV文件路径
    
    Returns:
        tuple: (line_dict, mapping_dict)
            line_dict: {cn_line: {line_id, cn_line, en_line, placeholder}}
            mapping_dict: {record_id: [line_ids]}
    """
    line_dict = {}  # {cn_line: line_info}
    line_id_counter = 1
    mapping_dict = {}
    
    # 尝试不同编码读取
    encodings = ['utf-8-sig', 'utf-8', 'gbk', 'gb18030']
    
    for encoding in encodings:
        try:
            with open(input_file, 'r', encoding=encoding) as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    record_id = row['code_id']
                    answer_cn = row['answer_cn']
                    answer_en = row['answer_en']
                    en_params = row['en_params']
                    
                    # 解析en_params
                    param_mapping = parse_en_params(en_params)
                    
                    # 拆分中英文行
                    cn_lines = [l.strip() for l in answer_cn.split('\n') if l.strip()]
                    en_lines = [l.strip() for l in answer_en.split('\n') if l.strip()]
                    
                    # 校验中英文行数是否一致
                    if len(cn_lines) != len(en_lines):
                        print(f"  警告: 记录 {record_id} 中英文行数不一致，可能存在数据丢失 (中文: {len(cn_lines)}, 英文: {len(en_lines)})")
                        continue
                    
                    # 处理每行
                    line_ids = []
                    for cn_line, en_line in zip(cn_lines, en_lines):
                        # 提取占位符
                        placeholders = extract_placeholders(cn_line + en_line)
                        
                        # 构建placeholder备注
                        placeholder_str = build_placeholder_str(placeholders, param_mapping)
                        
                        # 去重（以完整中文行为主键）
                        if cn_line not in line_dict:
                            line_dict[cn_line] = {
                                'line_id': line_id_counter,
                                'cn_line': cn_line,
                                'en_line': en_line,
                                'placeholder': placeholder_str
                            }
                            line_id_counter += 1
                        
                        line_ids.append(line_dict[cn_line]['line_id'])
                    
                    mapping_dict[record_id] = line_ids
                
                print(f"成功使用编码: {encoding}")
                break
                
        except Exception as e:
            print(f"使用编码 {encoding} 读取失败: {str(e)}")
            continue
    
    return line_dict, mapping_dict


def save_line_content_table(line_dict, output_file):
    """
    保存行内容表
    
    Args:
        line_dict: 行字典
        output_file: 输出文件路径
    """
    # 按line_id排序
    sorted_lines = sorted(line_dict.values(), key=lambda x: x['line_id'])
    
    with open(output_file, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(['line_id', 'cn_line', 'en_line', 'placeholder'])
        
        for line in sorted_lines:
            writer.writerow([
                line['line_id'],
                line['cn_line'],
                line['en_line'],
                line['placeholder']
            ])
    
    print(f"行内容表已保存: {output_file}")
    print(f"  唯一行数: {len(sorted_lines)}")


def save_mapping_json(mapping_dict, output_file):
    """
    保存映射关系表（JSON格式）
    
    Args:
        mapping_dict: 映射字典
        output_file: 输出文件路径
    """
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(mapping_dict, f, indent=2, ensure_ascii=False)
    
    print(f"映射关系表已保存: {output_file}")
    print(f"  记录数: {len(mapping_dict)}")


def main():
    """主函数"""
    input_file = "MBB_trans_cleaned.csv"
    output_line_table = "line_content_table.csv"
    output_mapping = "record_line_mapping.json"
    
    print("=" * 80)
    print("步骤3: 中文行拆分与索引")
    print("=" * 80)
    print()
    
    # 处理记录
    print("正在处理数据...")
    line_dict, mapping_dict = process_records(input_file)
    
    # 统计信息
    total_lines = sum(len(line_ids) for line_ids in mapping_dict.values())
    print(f"\n数据统计:")
    print(f"  总记录数: {len(mapping_dict)}")
    print(f"  总行数: {total_lines}")
    print(f"  唯一行数: {len(line_dict)}")
    print(f"  压缩率: {len(line_dict)/total_lines*100:.1f}%")
    print()
    
    # 保存输出
    print("正在保存输出文件...")
    save_line_content_table(line_dict, output_line_table)
    save_mapping_json(mapping_dict, output_mapping)
    
    print()
    print("=" * 80)
    print("处理完成!")
    print("=" * 80)


if __name__ == "__main__":
    main()
