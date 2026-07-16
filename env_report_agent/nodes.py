from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
import json
import os
import pandas as pd
from dotenv import load_dotenv
from utils.excel_tools import convert_excel_to_html
from templates.base_templates import get_template  # 导入用户的“黄金模板”

# 加载环境变量
load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    pass

llm = ChatOpenAI(model="gpt-4o", temperature=0)

# --- 1. Engineer Node (升级版：不仅分析数据，还负责提取模板所需的变量) ---
def engineer_node(state):
    print("--- Engineer: 正在分析数据与提取变量 ---")
    
    files = state.get('file_paths', [])
    
    # 1. 基础数据提取 (保留原有逻辑)
    analyzed_data = {}
    html_tables = {}
    equipment_files = [f for f in files if "设备" in f or "清单" in f]
    equipment_list = []
    
    for file_path in equipment_files:
        if os.path.exists(file_path):
            try:
                section_name = os.path.basename(file_path).replace(".xlsx", "")
                html_tables[section_name] = convert_excel_to_html(file_path, section_name)
                df = pd.read_excel(file_path, engine='openpyxl')
                equipment_list.extend(df.to_dict(orient='records'))
            except Exception as e:
                print(f"Error processing {file_path}: {e}")

    # 2. 智能变量提取 (Smart Extraction)
    # Engineer 的核心职责转变为：理解数据，为 Writer 的模板准备“填空题”的答案
    extraction_prompt = f"""你是一名环评数据工程师。请分析以下设备清单：
    {str(equipment_list[:50])}
    
    请提取或推断以下关键参数，用于填充报告模板。如果无法直接找到，请根据设备类型进行合理推断（例如：有焊接设备推断有焊接烟尘，处理工艺推断为移动式烟尘净化器）：
    
    输出 JSON 格式：
    {{
        "pollution_source": "例如：焊接、涂装",
        "pollutant_type": "例如：颗粒物、VOCs",
        "treatment_method": "例如：布袋除尘、活性炭吸附",
        "collection_method": "例如：集气罩",
        "efficiency": "例如：90",
        "equipment_name": "例如：UV光解净化器",
        "air_volume": "例如：10000 (如无法推断填 '待定')",
        "emission_standard": "例如：大气污染物综合排放标准"
    }}
    """
    
    try:
        response = llm.invoke([HumanMessage(content=extraction_prompt)])
        content = response.content.replace('```json', '').replace('```', '')
        extracted_vars = json.loads(content)
        
        # 将基础分析也合并进去
        analyzed_data['template_vars'] = extracted_vars
        analyzed_data['equipment_summary'] = [x.get('设备名称') for x in equipment_list[:5]]
        
    except Exception as e:
        print(f"Variable Extraction Failed: {e}")
        analyzed_data['template_vars'] = {}

    return {
        "structured_data": analyzed_data,
        "html_tables": html_tables
    }

# --- 2. Writer Node (升级版：Template-Augmented Generation) ---
def writer_node(state):
    print("--- Writer: 正在基于标准模板撰写 ---")
    
    data = state.get('structured_data', {})
    template_vars = data.get('template_vars', {})
    html_tables = state.get('html_tables', {})
    
    # 获取用户的“黄金模板”
    # 注意：这里我们演示使用 section_4_2 的模板
    base_template = get_template("section_4_2_process_description")
    
    prompt = f"""你是一名环评报告助手。不需要你重新发明轮子，通过填充模板来生成报告。
    
    【任务】：
    请基于提供的【标准模板】和【项目参数】，生成《4.2 运营期环境影响保护措施》章节。
    
    【标准模板】（这是经过验证的高质量文本，请尽量保持其原有结构和专业表述）：
    {base_template}
    
    【项目参数】（由 Engineer 提取）：
    {json.dumps(template_vars, ensure_ascii=False)}
    
    【要求】：
    1. 将参数填入模板对应的 {{}} 占位符中。
    2. 如果模板中有参数在【项目参数】中缺失，请根据上下文合理补全，或标记为 [待确认]。
    3. 检查语句通顺性，确保填充后的文本逻辑严密。
    4. 如果有相关的表格 {list(html_tables.keys())}，请在文末附上引用说明。
    5. 不要改变模板的核心法律引用和专业论述风格。
    """
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        content = response.content
    except Exception as e:
        content = f"生成失败: {str(e)}"

    return {
        "draft_sections": {"chapter_4": content},
        "revision_count": state.get("revision_count", 0) + 1
    }

# --- 3. Reviewer Node ---
def reviewer_node(state):
    print("--- Reviewer: 正在审核 ---")
    
    draft = state.get('draft_sections', {}).get('chapter_4', "")
    
    prompt = f"""检查以下环评报告章节。
    重点检查：
    1. 是否有未填充的占位符（如 {{}} 或 [待确认]）？
    2. 逻辑是否通顺？
    
    Draft:
    {draft}
    
    如果通过，回复 "PASS"。否则给出修改建议。
    """
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        content = response.content
    except Exception as e:
        content = f"审核失败: {str(e)}"
        
    return {"review_feedback": content}
