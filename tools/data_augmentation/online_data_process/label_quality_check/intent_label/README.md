## 目录结构介绍
```
.
├── intent_json               // 待质检的intent数据存放目录
├── output                    // 质检结果存放目录
│   ├── xx_correct_data.json  // 通过质检的数据
│   ├── xx_correct_data.json  // 未通过质检的数据
│   └── xx_wrong_record.xlsx  // 质检结果
├── check_all.py              // 质检脚本
├── format_check.py          // 格式质检实现
├── language_check.py          // 语言质检实现
└── semantics_check.py       // 语义质检实现
```

## 质检设计
Intent label是由大模型根据质检完的Query生成的，因此其格式、内容与合理性等方面都可能存在问题，Intent质检阶段使用python脚本对intent label的格式和其中的sub_task（子意图）进行硬性质检；使用大模型对sub_task的语义进软性质检。质检设计如下：
1. Intent label格式质检，此部分使用python脚本实现做硬性质检。
   - 字段完整性：intent label中需完整包含task_decomposition、task_num、intent、sub_task和language字段。
   - 枚举值匹配：intent取值为QA、API或OTHER，language取值为EN或AR，同一个intent label内的多个task_num从1开始依次编号。
2. Sub_task语言质检，此部分使用python脚本做硬性质检。
   - 英语语言正确性：对于language取值为EN的intent label中的sub_task，通过ASKII码校验严格判断是否所有字符都属于英文字母、英文符号或数字。（对于英文场景下偶现其他语言的名词或参数的情况，在质检后人工复核排除）
   - 阿语语言正确性：对于language取值为AR的intent label中的sub_task，通过unicode码点校验得到单条sub_task中阿语的比例，大于预设的阈值时认为语言正确。（sub_task中经常存在英文专有名词或用户命名，设定阈值以减少误判）
3. Sub_task语义质检，此部分基于大模型做软性质检。
   - Sub_task完整性：明确sub_task是一个独立可执行的完整指令，QA类型的sub_task应在理解对话的前提下输出完整问题，API类型的sub_task应不加修改地从query中提取API参数。
   - sub_task数量正确性：原始query中存在多个用户诉求时，应拆解成多个sub_task，各sub_task之间核心语义不重复且完整覆盖所有用户诉求。单个用户诉求不可拆分成多个sub_task。
   - sub_task顺序正确性：当多个sub_task的执行之间存在依赖关系时，确保被依赖的sub_task排在前面。
   - sub_task分类正确性：query为闲聊或与路由器、短信、Wi-Fi、网络等业务场景无关时，intent应设定为OTHER，query中用户提出疑问或描述遇到的问题并寻求解决方案时，intent应设定为QA；query中要求assistant帮助其完成任务或明确出现修改/打开/关闭等指令时，intent应设定为API。

## 代码运行说明
质检intent_json目录下的所有json文件：
```bash
python check_all.py
```


## 更新说明
| 时间         | 更新事项   |
|------------|--------|
| 2025/12/05 | 代码首次提交 |
