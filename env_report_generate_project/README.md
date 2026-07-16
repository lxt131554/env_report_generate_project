### 一、工程整体架构

```
metal_env_assess/
├── main.py          # 主程序（Gradio界面+流程控制）
├── report_generator.py  # 报告生成核心（langchain_openai调用+内容组织）
├── docx_builder.py     # Word文档构建（python-docx封装）
├── prompts/            # 环评报告Prompt模板
│   ├── base_info_prompt.py    # 基本情况生成Prompt
│   ├── engineering_analysis_prompt.py  # 工程分析Prompt
│   └── env_protection_prompt.py # 环保措施Prompt
├── templates/          # 预设模板（可选，用于固定格式）
│   └── env_report_template.docx  # 环评报告Word模板
└── requirements.txt    # 依赖包清单
```

------

### 二、核心依赖（requirements.txt）

```
gradio>=4.0.0
python-docx>=0.8.11
langchain_openai>=0.1.0
openai>=1.0.0
python-dotenv>=1.0.0
numpy>=1.26.0
```

### 三、工程使用说明

1. 安装依赖：`pip install -r requirements.txt`

2. 配置环境变量：在 `.env` 文件中填入 OpenAI API 密钥

3. 启动程序：`python main.py`

4. 界面操作：

   - 依次填写 3 个标签页的项目信息（带占位符示例，可参考文档中的项目数据）
   - 点击「生成环评报告」按钮，自动生成 Word 文档
   - 下载生成的报告文件，可直接编辑修改

   
一、RAG（检索增强生成）与向量机制
为了解决大模型在生成环境影响评价报告时存在的“幻觉”以及法规/排放标准数据不准确的问题，项目搭建了完整的 RAG 检索子系统。

向量数据库（Milvus）：
项目选用了轻量级向量库 Milvus 作为存储载体（db_law_standard.py）。
创建了专用业务群集 collection_laws_standards，内含法律法规和行业标准的条库。每个条目包含：industry（行业）、type（类型，如标准/法律）、content（具体摘要）、number（标准编号）。
Embedding 嵌入模型：
取用了阿里云百炼的 DashScopeEmbeddings将行业与标准内容转化为 1024 维度的稠密向量（industry_embedding 字段）。
索引构建上，采用了 IVF_FLAT 以及 L2 距离度量（nlist=1024），确保检索的效率和准确率。
3.RAG 触发与上下文组装 (rag_utils.py & generation_tools.py)：
当针对特定章节发起处理时（配置中 type="rag-llm"），Agent 会先把项目上下文（如该工程所处市区、包含污染源名称）注入到检索 Query中。
发起 milvus_search() 取出前 5 条（limit=5）高相关性的法规标准。
知识整合： 获取的法律文献将被拼接到 LLM 的 Prompt 尾部：【参考法规标准资料】:\n{rag_context}。模型拿到这个增强后的 Prompt 即会被限制在此范围内生成符合标准的文本。

核心 Agent 架构（基于 LangGraph）
项目的串联核心是不依赖单一对话框的 Pipeline 结构的多智能体系统（StateGraph），代码分布在 agent_core 目录。

1. 全局状态容器 (ReportState)
继承自 TypedDict (state.py)。主要包含：

project_data（存储来自 UI/Excel 解析的核心结构字典）
file_paths（各 Excel 原文件路径）
task_queue & current_step（正在处理的章节管理）
messages（与 LLM 会话上下文记录）
通过传递这个统一“快照”，各个智能体节点实现了解耦协作。

2. 节点分离设计 (Graph Nodes)
manager_node (编排与路由)：
当前设计为任务分发调度节点。理论上由 LLM 分析 task_queue 判定后续路由，但现阶段做了确定性简化流转：manager -> engineer -> writer。
engineer_node (数据分析引擎)：
不负责文字大段生成，专注“算数与业务逻辑”。
提取 file_paths 中的 设备清单、原辅材料、气/水质现状监测表 等 Excel 表单。
调用下层 analysis_tools 工具库（结合 Pandas）提取工序，做污染源强核查公式计算（如废气治理、噪声核算等）。
将处理后的表格转换成标准的 Markdown / HTML 片段存放进 updates["equipment_table_content"] 等缓存键单里供生成使用。
writer_node (资深文字编写者)：
承接上游清洗后的全局字典，执行全文逐章生成（通过遍历 prompts 配置里的 section_orders）。通过下发给具体的工具函数进行最终文案定稿，并将 Markdown 留存在本地 results 目录下等待拼接成 Word。



三、LLM 框架（LangChain 集成）与策略生成
底层模型对接和调度主要由封装好的 LangChain 模块执行，并设置了灵活的多重生成策略，避免对 LLM 进行滥用（tools/generation_tools.py）：

统一模型调用网关 (llm_utils.py)：
构建了 ChatOpenAI 类封装，模型底层可以通过 OpenAI API 标准接口对接各类通用大模型（如通过代理 API_BASE 对接国内模型）。使用简单的 Prompt -> LLM -> StrOutputParser 责任链（Chain）处理调用。

多模式生成策略（三重门）：
在 generate_single_section 函数中，对要写出的章节设定了 3 种生成模式，既节省 Token 也确保格式：

half-auto（半自动占位填充）： 完全不需要 LLM 介入。适合如第一章等高度格式化的简介片段。代码执行简单的正则表达式 {key} 替换，未填写的补充以 【未填写:xxx】 提示。
rag-llm（检索+模型重写）： 主要用于环评报告中涉及政策符合性、污染源分析、工艺比对的章节。将 Prompt + RAG搜索结果 打包请求 LLM ，生成深度分析内容。
fixed（固定段落）： 部分章节如果内容严格不变（例如部分声明责任页等），直接读取并返回模板设定好的文本。