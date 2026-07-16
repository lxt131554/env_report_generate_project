# Agent 设计与输入规范文档 - 汽车零部件及配件制造

本文档定义了 Agent 如何处理从用户前端 (UI) 和文件上传 (Excel) 获取的数据，并在各章节中进行处理、计算与生成的详细逻辑。

## 核心数据流

1. **输入层 (Input)**: Gradio UI 表单 + Excel 文件上传。
2. **处理层 (Engineer)**: 数据清洗、结构化、数学计算、查表比对。
3. **生成层 (Writer)**: Prompt 填充 + RAG 检索 + LLM 润色。

---

## 章节详细实施方案

### 第一章 建设项目基本情况

| 输入项 (UI/File) | 变量名 (Key) | Engineer 处理逻辑 (Task) | Writer 生成策略 |
| :--- | :--- | :--- | :--- |
| 项目名称 | `project_name` | 无 | 模板填充 (1.1 节) |
| 建设地点 | `project_location` | 无 | 模板填充 |
| 行业类别 | `industry_category` | **RAG验证**: 查询此行业在《产业结构调整目录》中的状态 | RAG 生成 (1.4 符合性分析) |
| 用地性质 | `land_nature` | 无 | 模板填充 |
| 环保投资 | `env_investment` | 计算: `env_investment / total_investment` | 模板填充 |
| 专项评价选项 | `special_eval_flags` | **逻辑判定**: 若勾选"涉及生态红线" -> 需要填写; 否则生成"无需设置"模板文案 | 动态模板选择 (1.2 节) |

### 第二章 建设项目工程分析 (核心工程数据)

| 输入项 (UI/File) | 变量名 (Key) | Engineer 处理逻辑 (Task) | Writer 生成策略 |
| :--- | :--- | :--- | :--- |
| **设备清单 Excel** | `equipment_list_path` | **TableGen**: 读取 Excel，按(机加工/焊接/涂装)分类，统计数量，生成 Markdown 表格 | 注入 Prompt `{equipment_table}` (2.6 节) |
| **原辅材料 Excel** | `material_list_path` | **TableGen**: 读取 Excel，计算年用量，生成 Markdown 表格<br>**Enrich**: 根据材料名查库补全"理化性质" (密度、VOCs含量) | 注入 Prompt `{material_table}` (2.4 节)<br>注入 Prompt `{material_properties}` (2.5 节) |
| 工艺流程说明 | `process_desc` | **NLP**: 提取关键工序节点 (如"注塑", "喷涂") 及其产污环节 | LLM 重写扩充，生成"工艺流程简述" (2.3 节) |
| 建设内容 | `construction_content` | 无 | 模板填充 (2.2 节) |

### 第三章 区域环境质量现状

| 输入项 (UI/File) | 变量名 (Key) | Engineer 处理逻辑 (Task) | Writer 生成策略 |
| :--- | :--- | :--- | :--- |
| 所在行政区 | `project_region` | **DB Lookup**: 查询该区最新的环境质量公报数据 | 填充现状数据 (3.1 节) |
| 现状监测值 | `current_values` | **Math**: `占标率 = 监测值 / 标准值 * 100%`<br>**Logic**: 判断是否 > 100% (超标) | 生成表格及达标结论文字 |
| 环境功能区 | `env_func_zone` | **DB Lookup**: 获取对应的 GB3095/GB3838 标准限值 | 填充标准值 (3.3 标准章节) |

### 第四章 主要环境影响和保护措施 (计算核心)

| 输入项 (UI/File) | 变量名 (Key) | Engineer 处理逻辑 (Task) | Writer 生成策略 |
| :--- | :--- | :--- | :--- |
| 产污环节 | `pollution_nodes` | (来自 Ch2 分析) | 作为 Prompt 上下文 |
| 环保措施 | `env_measures` | **Logic**: 匹配措施的去除效率 (如: 活性炭吸附=50%~80%) | 描述治理措施可行性 (4.2.2 节) |
| **源强计算参数** | `source_params` | **Calc (废气)**: `产生量 = 原料用量 × 排放系数`<br>**Calc (排放)**: `排放量 = 产生量 × (1 - 去除率)` | 生成"源强核算过程"文本及"三本账"表格 |
| **噪声参数** | `noise_params` | **Calc (噪声)**: 点源衰减公式预测厂界噪声 | 生成噪声预测表 |

### 第五章 & 第六章 (汇总)

| 输入项 (UI/File) | 变量名 (Key) | Engineer 处理逻辑 (Task) | Writer 生成策略 |
| :--- | :--- | :--- | :--- |
| 全文结论 | `all_conclusions` | **Agg**: 汇总前四章的达标结论、排放总量 | 生成最终结论词 (6 节) |
| 环保验收清单 | `acceptance_list` | **Agg**: 提取 Ch4 提到的所有环保措施 | 生成"三同时"验收一览表 (5 节) |

---

## 开发优先级

1. **Phase 1 (基础数据链通)**: 
   - 完善 `hooks`，确保 UI 输入的 `project_name` 等基础信息能完整传入 `ReportState`。
   - 确保 `Writer` 能正确读取这些基础变量并填充 Ch1 模板。

2. **Phase 2 (工程数据解析)**:
   - 编写 `ExcelParser`，专门处理设备和材料表，输出 Markdown 表格。
   - 更新 `Engineer` 节点，把解析后的 Markdown 存入 `project_data`。

3. **Phase 3 (源强计算)**:
   - 编写 `EmissionCalculator`，实现基础的 `用量 * 系数` 计算逻辑。

