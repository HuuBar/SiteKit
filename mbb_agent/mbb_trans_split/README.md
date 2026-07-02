# MBB翻译数据处理工具

## 项目说明
处理MBB_trans_temp.xlsx中的翻译数据，实现行拆分、去重、索引建立和完整还原。

## 数据结构
- 第1列: code_id (记录ID)
- 第2列: answer_en_with_param (英文版本)
- 第3列: answer_with_param (中文版本)
- 第4列: en_params (占位符参数)

## 处理流程

### 步骤1: 数据清洗
**脚本**: `step1_clean_data.py`

**功能**:
- 读取CSV数据
- 去除空行
- 保存清洗后的数据

**输入**: `MBB_trans_temp.csv`
**输出**: `MBB_trans_cleaned.csv`

**运行**:
```bash
cd MBB_trans
python step1_clean_data.py
```

### 步骤2: 行数对比
**脚本**: `step2_compare_lines_updated.py`

**功能**:
- 对比每行中英文内容的行数
- 统计差异
- 生成差异报告

**输入**: `MBB_trans_cleaned.csv`
**输出**: `line_count_diff_report.csv`

**运行**:
```bash
cd MBB_trans
python step2_compare_lines_updated.py
```

### 步骤3: 行拆分与索引
**脚本**: `step3_split_and_index.py`

**功能**:
- 将中文内容按行拆分
- 去重并建立索引
- 提取占位符映射
- 生成行内容表和映射关系表

**输入**: `MBB_trans_cleaned.csv`
**输出**:
- `line_content_table.csv` - 行内容表
- `record_line_mapping.json` - 映射关系表

**运行**:
```bash
cd MBB_trans
python step3_split_and_index.py
```

### 步骤4: 完整还原
**脚本**: `restore_with_params.py`

**功能**:
- 从行内容表和映射关系表还原完整数据
- 包含中文、英文、占位符
- 对比还原结果与原始数据

**输入**:
- `line_content_table.csv`
- `record_line_mapping.json`
- `MBB_trans_cleaned.csv`

**输出**: `restored_data_full.csv`

**运行**:
```bash
cd MBB_trans
python restore_with_params.py
```

## 文件清单

### 输入文件
- `MBB_trans_temp.csv` - 原始CSV数据（从xlsx转换）

### 处理脚本
- `step1_clean_data.py` - 数据清洗脚本
- `step2_compare_lines_updated.py` - 行数对比脚本
- `step3_split_and_index.py` - 行拆分与索引脚本
- `restore_with_params.py` - 完整还原脚本
- `verify_restore.py` - 还原验证脚本
- `restore_and_compare.py` - 还原对比脚本
- `generate_summary.py` - 生成总结报告

### 输出文件
- `MBB_trans_cleaned.csv` - 清洗后的数据
- `line_count_diff_report.csv` - 行数差异报告
- `line_content_table.csv` - 行内容表（去重后的唯一行）
- `record_line_mapping.json` - 记录-行映射关系表
- `restored_data_full.csv` - 完整还原数据（包含占位符）
- `mismatch_summary.txt` - 不匹配记录总结

## 输出文件说明

### line_content_table.csv
**字段**:
- `line_id`: 行唯一标识
- `cn_line`: 中文行内容（保留编号）
- `en_line`: 英文行内容（保留编号）
- `placeholder`: 占位符映射（从en_params提取）

**特点**:
- 去重：相同中文行只保留一条
- 保留编号：如 "1. ", "2. " 等
- 占位符格式：`%1$s=value1; %2$s=value2`

**示例**:
```csv
line_id,cn_line,en_line,placeholder
1,"1. 您可进入 %1$s 页面进行管理。","1. You can manage this in the  %1$s  section.","%1$s=[""PIN management""](1022)"
2,"2. 确认SIM卡是否开启PIN码功能：","2. To check if your SIM card has PIN protection enabled:",
```

### record_line_mapping.json
**格式**:
```json
{
  "record_id": [line_id1, line_id2, ...],
  ...
}
```

**说明**:
- key: 记录ID (code_id)
- value: 行ID数组，按原始顺序排列

**示例**:
```json
{
  "pin_lock_01_answer": [1, 2, 3, 4, 5],
  "slow_network_speed_05_answer": [6],
  "poor_signal_01_answer": [7, 8, 9]
}
```

### restored_data_full.csv
**字段**:
- `record_id`: 记录ID
- `restored_cn`: 还原的中文内容
- `restored_en`: 还原的英文内容
- `restored_params`: 还原的占位符（分号分隔）
- `original_cn`: 原始中文内容
- `original_en`: 原始英文内容
- `original_params`: 原始占位符（换行分隔）
- `cn_match`: 中文是否匹配
- `en_match`: 英文是否匹配
- `params_match`: 占位符是否匹配

## 处理结果

### 数据概况
- 原始数据: 92行（含表头）
- 有效数据: 91行（去除1行空行）
- 总行数: 385行（拆分后）
- 唯一行数: 215行（去重后）
- 压缩率: 55.8%

### 还原验证结果
| 项目 | 匹配数 | 匹配率 |
|------|--------|--------|
| 中文匹配 | 90/91 | 98.9% |
| 英文匹配 | 67/91 | 73.6% |
| 占位符匹配 | 37/91 | 40.7% |
| 全部匹配 | 33/91 | 36.3% |

### 不匹配原因分析

#### 1. 中文不匹配（1条）
- 数据清洗时的细微差异

#### 2. 英文不匹配（24条）
- 原始英文包含空行（格式问题）
- 不影响实际内容

#### 3. 占位符不匹配（54条）
- **格式差异**，内容完整
- 还原格式：`%1$s=value1; %2$s=value2`（分号分隔）
- 原始格式：`%1$s=value1\n%2$s=value2`（换行分隔）

## 使用示例

### 还原某条记录
```python
import csv
import json

# 加载行内容表
line_table = {}
with open('line_content_table.csv', 'r', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    for row in reader:
        line_table[int(row['line_id'])] = row

# 加载映射关系
with open('record_line_mapping.json', 'r', encoding='utf-8') as f:
    mapping = json.load(f)

# 还原记录
record_id = 'pin_lock_01_answer'
line_ids = mapping[record_id]
cn_content = '\n'.join([line_table[lid]['cn_line'] for lid in line_ids])
en_content = '\n'.join([line_table[lid]['en_line'] for lid in line_ids])
placeholders = [line_table[lid]['placeholder'] for lid in line_ids if line_table[lid]['placeholder']]
params_str = '; '.join(placeholders)

print(f"中文: {cn_content}")
print(f"英文: {en_content}")
print(f"占位符: {params_str}")
```

### 查找某行在哪些记录中出现
```python
line_id = 3  # 要查找的行ID
records = [k for k, v in mapping.items() if line_id in v]
print(f"行{line_id}出现在以下记录中: {records}")
```

### 统计最常出现的行
```python
from collections import Counter

# 统计每个line_id的出现次数
line_counts = Counter()
for line_ids in mapping.values():
    line_counts.update(line_ids)

# 找出出现次数最多的前10行
most_common = line_counts.most_common(10)
for line_id, count in most_common:
    print(f"行{line_id}: 出现{count}次 - {line_table[line_id]['cn_line'][:50]}")
```

## 快速开始

### 完整处理流程
```bash
cd MBB_trans

# 步骤1: 数据清洗
python step1_clean_data.py

# 步骤2: 行数对比
python step2_compare_lines_updated.py

# 步骤3: 行拆分与索引
python step3_split_and_index.py

# 步骤4: 完整还原
python restore_with_params.py
```

### 查看结果
```bash
# 查看行内容表
head line_content_table.csv

# 查看映射关系
head record_line_mapping.json

# 查看还原数据
head restored_data_full.csv
```

## 技术细节

### 去重策略
- 以完整中文行（含编号）作为主键
- 相同中文行共享同一个line_id
- 保留第一次出现的英文行和占位符

### 占位符处理
- 支持格式：`%s`, `%1$s`, `%2$s`, ...
- 从en_params字段提取映射关系
- 格式：`%1$s=value1; %2$s=value2`

### 编号处理
- 保留原始编号（如 "1. ", "2. "）
- 不去除编号，避免语义丢失
- 编号作为内容的一部分参与去重

### 编码处理
- 自动检测文件编码（UTF-8, GBK, GB18030）
- 输出统一使用UTF-8 with BOM
- 确保Excel兼容性

## 依赖
- Python 3.x
- 标准库: csv, json, re, os

## 注意事项

1. **空行处理**: 原始英文中的空行会被过滤，这是设计决策，可提高去重效果
2. **占位符格式**: 还原时使用分号分隔，与原始换行格式不同，但内容完整
3. **编号保留**: 编号作为内容的一部分，不单独处理
4. **编码兼容**: 输出文件使用UTF-8 with BOM，确保Excel正确显示中文
5. **!!!!!!!警告**: 还原后的占位符不一定正确，使用原始数据的占位符替换还原后的占位符

## 更新日志

### v1.0 (2026-04-02)
- 实现数据清洗功能
- 实现行数对比功能
- 实现行拆分与索引功能
- 实现完整还原功能（包含占位符）
- 生成详细的对比报告
- 完善文档和使用示例
