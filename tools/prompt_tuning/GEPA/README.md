# GEPA Prompt 自动化调优

## 目录
|- llm
|--- lite_custom.py     dspy通用 litellm 的class
|--- request_llm.py     restful调用LLM的通用class
|- optimize
|--- gepa.py            GEPA主流程
|--- judge.py           通过LLM评估subtask质量的class
|- prompt
|--- intent_prompt.py   待优化意图识别prompt & subtask评估prompt
|
|- config.py            全局配置文件
|- utils.py             通用函数
|- main.py              GEPA 优化执行函数 & 结果评测函数
