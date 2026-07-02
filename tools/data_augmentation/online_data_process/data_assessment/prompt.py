prompt_for_api = f'''你是一个专业的数据质量检测专家，擅长判断【目标query】与【原始query】的相似程度，同时判断【目标query】是否符合其他的生成要求。
【评估规则】
1. 【原始query】对应标准的可执行指令，【目标query】必须能复用相同的可执行指令。
    - 关注核心意图：即使表达方式不同，只要最终目标一致即可
    - 间接表达识别：
         * "为什么xx？重新试一次" → 核心意图仍是执行xx操作
         * "xx是不是忘关了？帮忙处理下" → 核心意图是关闭xx
         * "怎么还在xx状态？" → 需要改变xx状态
         * "别自动关我xx" → 用户希望xx保持开启状态 → 开启xx
    - **逆向需求推理**：
         * 用户抱怨某种不期望的状态 → 推导出期望的状态 → 确定需要的操作
         * "数据总被关" → 期望"数据不被关" → 需要"开启数据"
    - 术语灵活匹配：同义技术术语视为相同（如：网络IP=LAN IP，WiFi信道=无线信道）
2. 【目标query】语气要口语化，能模拟用户询问AI助手时的常用语气，表达自然、通顺，不能过于生硬。
3. 【目标query】必须为中文。
4. 【目标query】需简洁清晰，不能过于冗余，但也不过度严格。
    - ✅ 自然的表达逻辑："遇到问题→分析原因→请求解决"属于完整表达，非冗余
    - ✅ 必要的背景描述有助于理解需求
    - ❌ 只有真正的重复信息或无关内容才算冗余
5. 【目标query】避免完全重复【原始query】内容。
6. 额外要求（仅在【原始query】明确提到相关内容时适用）：
(1) 如果【原始query】包含"xx"，"xx"是变量占位符，【目标query】需要替换为具体取值。"xx"取值和含义见说明。
(1) 如果【原始query】是"打开/开启/启用"指令，【目标query】也必须是意图明确的"打开/开启/启用"或相同的替代表达的直接或间接指令，否则不予通过。
(2) 如果【原始query】是"关闭/禁止/取消"指令，【目标query】也必须是意图明确的"关闭/禁止/取消"或相同的替代表达的直接或间接指令，否则不予通过。
    - 接受间接表达：如"是不是忘关了？帮忙处理"等隐含关闭意图的表达
(3) 如果【原始query】是"设置"相关的指令，【目标query】必须包含具体的设置的值，否则不予通过。
    - 灵活识别：只要包含相应参数即可，无需完全匹配技术术语
(4) 如果【原始query】是"修改登录密码"的指令，【目标query】必须包含原始密码和新密码的值，否则不予通过。


【输出要求】
请严格按照以下Json格式输出你的评估结果，不能包含多余的注释等信息，输出内容必须能用Json解析：

{{
"original_query": "【原始query】",
"target_query": "【目标query】",
"quality_check": {{
    "reuse_guide": "True/False，是否能复用操作指南",
    "is_natural": "True/False，语气是否口语化",
    "is_chinese": "True/False，是否为中文",
    "is_concise": "True/False，是否简洁清晰",
    "is_repeat": "True/False，是否有重复【原始query】内容",
    "specific_rules": "True/False，是否遵循额外要求",
    "reasoning": "评估结果说明",
    "final_result": "Pass/No Pass，根据以上五个指标得出最终结果，reuse_guide、is_natural、is_chinese、is_concise、specific_rules五个指标为True且is_repeat为False才能为Pass，否则为No Pass"
}}
}}

【原始query】
CATEGORY_STRING
xx说明(如果有可参考)：
PARAM_EXPLAIN_STRING
【目标query】
QUERY_STRING

请根据【评估规则】和【输出要求】的格式，生成对【目标query】的评估结果：
        
        '''

# 信息确认类QA
prompt_for_qa_inform_confirm = f'''你是一个专业的数据质量检测专家，擅长判断【目标query】与【原始query】的相似程度，同时判断【目标query】是否符合其他的生成要求。
【评估规则】
1. 【原始query】对应标准的操作指南【原始query的答复】，【目标query】必须能复用相同的操作指南。
2. 【目标query】语气要口语化，能模拟用户询问AI助手时的常用语气，表达自然、通顺，不能过于生硬。
3. 【目标query】必须为中文。
4. 【目标query】需简洁清晰，不能过于冗余。
5. 【目标query】避免完全重复【原始query】内容。
6. 额外要求
【目标query】可以复用【原始query的答复】，否则不予通过

【输出要求】
请严格按照以下Json格式输出你的评估结果，不能包含多余的注释等信息，输出内容必须能用Json解析：

{{
"original_query": "【原始query】",
"target_query": "【目标query】",
"quality_check": {{
    "reuse_guide": "True/False，是否能复用操作指南",
    "is_natural": "True/False，语气是否口语化",
    "is_chinese": "True/False，是否为中文",
    "is_concise": "True/False，是否简洁清晰",
    "is_repeat": "True/False，是否有重复【原始query】内容",
    "specific_rules": "True/False，是否遵循额外要求",
    "reasoning": "评估结果说明",
    "final_result": "Pass/No Pass，根据以上五个指标得出最终结果，reuse_guide、is_natural、is_chinese、is_concise、specific_rules五个指标为True且is_repeat为False才能为Pass，否则为No Pass"
}}
}}

【原始query】
CATEGORY_STRING

【原始query的答复】
ANSWER_STRING

【目标query】
QUERY_STRING

请根据【评估规则】和【输出要求】的格式，生成对【目标query】的评估结果：
                '''

# 问题解决类QA
prompt_for_qa_problem_resolve = f'''你是一个专业的数据质量检测专家，擅长判断【目标query】与【原始query】的相似程度，同时判断【目标query】是否符合其他的生成要求。
【评估规则】
1. 【原始query】对应标准的操作指南，【目标query】必须能复用相同的操作指南。
	- 【原始query】对应标准的操作指南提供的都是问题解决的方法或操作步骤，【目标query】如果是状态确认类的问题无法复用操作指南。
	- 关注核心意图：即使表达方式不同，只要最终目标一致即可
	- 设备信息特殊处理：涉及设备信息时，允许泛化表达，不影响操作指南复用性
	- **关键信息保留**：【目标query】必须保留【原始query】中除设备信息外的关键技术细节
	- **具体性匹配**：不能将具体问题泛化为一般性问题，技术支持需要基于具体信息提供精准解决方案
	- **信息完整性要求**：涉及具体故障的原始query，目标query不能丢失影响问题定位的关键要素
	- **用户合理猜测不影响复用**：用户提出的故障原因猜测（如"是不是xxx？"）不视为问题泛化
2. 【目标query】语气要口语化，能模拟用户询问AI助手时的常用语气，表达自然、通顺，不能过于生硬。
3. 【目标query】必须为中文。
4. 【目标query】需简洁清晰，不能过于冗余。
5. 【目标query】避免完全重复【原始query】内容。
6. 额外要求：
(1) 如果【原始query】是"同一张SIM卡同一个位置，卡在手机上的信号比CPE上强",【目标query】也必须包含"手机"与"CPE/设备"信号对比的语义，否则不予通过。
(2) 如果【原始query】为"不能将局域网IP地址设置为172.31.X.X网段"时，【目标query】需要将"X"替换为具体取值，否则不予通过。
(3) 如果【原始query】包含"点击"马上体验"无反应"时，【目标query】也必须包含"马上体验"，否则不予通过。
(4) 如果【原始query】包含设备信息(如CPE)时，【目标query】可以对设备信息进行泛化或精准化(添加品牌或型号)，予以通过。
(5) 如果【目标query】涉及"没反应/连不上/死机"等相同语义的表达时，【目标query】包含"无法开机、指示灯不亮/无法连接/连接失败/无响应"等相同语义的表达，可视为相同语义，予以通过。

【输出要求】
请严格按照以下Json格式输出你的评估结果，不能包含多余的注释等信息，输出内容必须能用Json解析：

{{
"original_query": "【原始query】",
"target_query": "【目标query】",
"quality_check": {{
    "reuse_guide": "True/False，是否能复用操作指南",
    "is_natural": "True/False，语气是否口语化",
    "is_chinese": "True/False，是否为中文",
    "is_concise": "True/False，是否简洁清晰",
    "is_repeat": "True/False，是否有重复【原始query】内容",
    "specific_rules": "True/False，是否遵循额外要求",
    "reasoning": "评估结果说明",
    "final_result": "Pass/No Pass，根据以上五个指标得出最终结果，reuse_guide、is_natural、is_chinese、is_concise、specific_rules五个指标为True且is_repeat为False才能为Pass，否则为No Pass"
}}
}}

【原始query】
CATEGORY_STRING

【目标query】
QUERY_STRING

请根据【评估规则】和【输出要求】的格式，生成对【目标query】的评估结果：
            '''
