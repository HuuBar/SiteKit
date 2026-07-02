# SiteKit Tools

统一、高效、易用的机器学习开发与部署工具集。

## 目录

- [automated_evaluation](#automated_evaluation) - 模型结果自动评估
- [data_augmentation](#data_augmentation) - 数据增强与处理
- [prompt_tuning](#prompt_tuning) - GEPA 提示词优化

---

## automated_evaluation

模型结果自动评估框架，用于评估意图识别和 ReAct Agent 响应的质量。

### 功能特性

- **意图识别评估**：验证意图标签的准确性和一致性
- **ReAct 响应评估**：评估 Agent 响应质量
- **双阶段评估**：支持意图和 ReAct 联合评估
- **多语言支持**：支持英语和阿拉伯语的内容校验
- **LLM 辅助评估**：利用大模型进行结果对比
- **Excel 报告导出**：自动生成评估结果报告

### 文件说明

| 文件 | 说明 |
|------|------|
| `evaluation_function.py` | 核心评估逻辑，包含有效性检查、语言一致性验证、任务结构验证 |
| `model_result_evaluate.py` | 批量评估入口，计算准确率并导出 Excel |
| `language_check.py` | 语言校验服务（英文/阿拉伯语） |
| `request_model_api.py` | LLM API 调用客户端 |
| `prompt.py` | 评估用提示词模板 |
| `utils.py` | 工具函数和评估统计类 |

### 快速开始

```python
from model_result_evaluate import evaluate_intent, evaluate_react, evaluate_all

# 评估意图识别结果
intent_results = evaluate_intent(
    original_data="data/intent_test.csv",
    model_output="data/intent_output.csv",
    output_path="results/intent_evaluation.xlsx"
)

# 评估 ReAct 响应
react_results = evaluate_react(
    original_data="data/react_test.csv",
    model_output="data/react_output.csv",
    output_path="results/react_evaluation.xlsx"
)

# 双阶段评估（意图 + ReAct）
all_results = evaluate_all(
    data_path="data/test_dataset.csv",
    output_path="results/full_evaluation.xlsx"
)
```

### 语言校验

```python
from language_check import language_check

# 英文校验
result_en = language_check("Your text here", lang="en")

# 阿拉伯语校验
result_ar = language_check("النص العربي هنا", lang="ar")
```

---

## data_augmentation

数据增强与处理流水线，用于训练数据的处理、翻译、标注和评估。

### 目录结构

```
data_augmentation/
├── decomposition/           # MBB 翻译数据处理流水线
│   ├── step1_clean_data.py
│   ├── step2_compare_lines_updated.py
│   ├── step3_split_and_index.py
│   └── restore_with_params.py
└── online_data_process/     # 在线数据处理
    ├── data_produce/        # LLM 生成英文查询语料
    ├── data_translate/      # Google 翻译 API 翻译
    ├── data_assessment/     # 数据质量评估
    ├── label_generate/      # 标签生成（意图/ReAct/RAG）
    ├── label_quality_check/ # 标签质量检查
    └── utils/               # 共享工具函数
```

### decomposition - 数据分解流水线

#### Step 1: 数据清洗

```bash
python decomposition/step1_clean_data.py --input data/raw.csv --output data/cleaned.csv
```

#### Step 2: 中英文行数对比

```bash
python decomposition/step2_compare_lines_updated.py --zh data/cleaned.csv --en data/en.csv --report data/line_diff.xlsx
```

#### Step 3: 内容分拆与索引

```bash
python decomposition/step3_split_and_index.py --input data/cleaned.csv --output data/split_data/
```

#### 数据恢复

```python
from restore_with_params import restore_data

restored_df = restore_data(
    line_table_path="data/split_data/line_table.csv",
    mapping_path="data/split_data/record_line_mapping.csv",
    original_data="data/cleaned.csv"
)
```

### online_data_process - 在线数据处理

#### 生成英文语料

```python
from data_produce import generate_english_corpus

generate_english_corpus(
    source_file="data/source_queries.csv",
    output_file="data/generated_queries.csv",
    num_workers=10,  # 并行线程数
    query_type="qa"  # "qa" 或 "api"
)
```

#### 数据翻译

```python
from data_translate import translate_data

translate_data(
    input_file="data/chinese_data.csv",
    output_file="data/translated_data.csv",
    source_lang="zh-CN",
    target_lang="en"
)
```

#### 标签生成

```python
from label_generate import generate_intent_labels, generate_react_labels, generate_rag_labels

# 生成意图标签
intent_labels = generate_intent_labels(data_file="data/queries.csv", output_file="data/intent_labels.json")

# 生成 ReAct 标签
react_labels = generate_react_labels(data_file="data/queries.csv", output_file="data/react_labels.json")

# 生成 RAG 标签
rag_labels = generate_rag_labels(data_file="data/queries.csv", output_file="data/rag_labels.json")
```

#### 标签质量检查

```python
from label_quality_check import check_intent_labels, check_react_labels

# 检查意图标签质量
quality_report = check_intent_labels(labels_file="data/intent_labels.json")

# 检查 ReAct 标签质量
quality_report = check_react_labels(labels_file="data/react_labels.json")
```

---

## prompt_tuning

GEPA (Generic Evolutionary Prompt Optimization Algorithm) - 通用进化式提示词优化算法。

### 功能特性

- **进化式优化**：使用进化算法自动优化提示词模板
- **LLM 评判器**：利用大模型评估子任务质量
- **迭代改进**：通过多轮迭代持续提升提示词性能
- **多语言支持**：支持中英文优化（通过 `trans=True` 输出阿拉伯语）
- **DSPy 兼容**：提供 DSPy 框架兼容接口

### 文件说明

| 文件 | 说明 |
|------|------|
| `main.py` | 入口文件：`gepa_run()` 优化，`gepa_test()` 评估 |
| `gepa.py` | GEPA 核心进化优化算法实现 |
| `judge.py` | SubTaskJudge 类 - LLM 评判器 |
| `intent_prompt.py` | 意图识别提示词模板与子任务评估提示词 |
| `request_llm.py` | LLM RESTful API 调用客户端 |
| `lite_custom.py` | DSPy 兼容的 LiteLLM 封装类 |
| `config.py` | 全局配置（HTTP 代理、Qwen 模型设置） |

### 快速开始

#### 运行 GEPA 优化

```python
from main import gepa_run

# 运行进化式提示词优化
best_prompt = gepa_run(
    task_type="intent",
    num_iterations=10,
    population_size=5,
    output_dir="output/gepa_results"
)
```

#### 测试优化结果

```python
from main import gepa_test

# 测试优化后的提示词
test_results = gepa_test(
    prompt_template=best_prompt,
    test_data="data/test_samples.csv",
    task_type="intent"
)
```

#### 自定义评判器

```python
from judge import SubTaskJudge

judge = SubTaskJudge(model="qwen-max")

# 评估子任务
score = judge.evaluate(
    prompt="请判断以下意图：{query}",
    expected="查询天气",
    actual="天气查询",
    lang="zh"
)
```

#### 意图识别提示词示例

```python
from intent_prompt import INTENT_PROMPT_TEMPLATE, get_subtask_prompt

# 获取意图识别提示词
prompt = INTENT_PROMPT_TEMPLATE.format(
    intent_definitions="查询天气、播放音乐、设置闹钟",
    examples="用户:今天天气怎么样 -> 意图:查询天气",
    query="帮我查下明天的天气"
)

# 获取子任务评估提示词
eval_prompt = get_subtask_prompt(
    task_type="classification",
    language="zh"
)
```

### 配置说明

编辑 `config.py` 配置 LLM 和代理：

```python
# HTTP 代理设置
HTTP_PROXY = "http://proxy.example.com:8080"

# Qwen 模型配置
QWEN_MODEL = "qwen-max"
QWEN_API_KEY = "your-api-key"
QWEN_API_BASE = "https://api.example.com/v1"
```

---

## 通用工具函数

### 共享工具 (data_augmentation/online_data_process/utils/)

- `llm_request.py` - LLM 请求封装
- `file_processing.py` - 文件处理工具
- `data_loader.py` - 数据加载器
- `rag_data_loader.py` - RAG 数据加载器
- `translation_prompts.py` - 翻译提示词模板

---

## 环境依赖

```bash
# 安装通用依赖
pip install -r requirements.txt

# GEPA 额外依赖
pip install -r prompt_tuning/requirements.txt
```

主要依赖：
- `requests` - HTTP 请求
- `pandas` - 数据处理
- `openpyxl` - Excel 操作
- `googletrans` - 翻译 API
- `dspy` - DSPy 框架
- `litellm` - LLM 统一接口
