# -*- coding: utf-8 -*-
import os
import asyncio
import gradio as gr
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai.chat_models import ChatOpenAI
from config import TEMPLATE_DIR
from agent_core.graph import create_report_agent_graph
from prompts.manufacture_of_automotive_parts_and_accessories_prompts import prompts, section_orders
from utils.docx_generate_utils import generate_word_report_tool 
from utils.excel_utils import convert_excel_to_html
from utils.llm_utils import call_llm
from utils.rag_utils import milvus_search
from utils.validator_utils import validate_air_quality, validate_water_quality, validate_generic
from utils.logic_analysis_utils import (
    get_combined_text_from_df,
    analyze_waste_gas_logic,
    analyze_noise_logic,
    analyze_solid_waste_logic
)
import pandas as pd
import math

# 加载环境变量
load_dotenv()

# 【修复Connection Error】强制清除Python进程的代理设置
# 许多国内API无法通过系统代理访问，需直连
os.environ.pop("HTTP_PROXY", None)
os.environ.pop("HTTPS_PROXY", None)
os.environ.pop("http_proxy", None)
os.environ.pop("https_proxy", None)

def read_initial_html(filename):
    """读取初始HTML模板内容，用于默认值"""
    path = os.path.join(TEMPLATE_DIR, "manufacture_of_automotive_parts_and_accessories", "content", filename)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return f"<!-- Template {filename} not found -->"

from agent_core.graph import create_report_agent_graph
from agent_core.state import ReportState

# 全局数据存储
# 增加文件路径存储
user_file_paths = {}

user_data = {
    # ------------------ 1. 基础信息默认值 (与UI保持一致) ------------------
    # 1.1 项目基本信息
    "project_name": "年产50万套汽车零部件项目",
    "project_no": "2023-440114-04-01-123456",
    "建设项目名称": "年产50万套汽车零部件项目",
    "项目代码": "2023-440114-04-01-123456",
    
    "建设地点": "广州市花都区新雅街工业园",
    "地理坐标": "东经113.1234，北纬23.1234",
    "建设性质": "新建",
    "国民经济行业类别": "C3670 汽车零部件及配件制造",
    "建设项目行业类别": "七十一、汽车制造业 36 - 71 汽车零部件及配件制造 367",
    "建设项目申报情形": "首次申报项目",
    
    "总投资万元": "1000",
    "环保投资万元": "50",
    "环保投资占比%": "5.0",
    "施工工期": "12个月",
    "用地用海面积㎡": "5000",
    "用地面积": "5000",
    "是否开工建设说明": "否，尚未开工",
    
    "项目审批核准备案部门": "花都区发改局",
    "项目审批核准备案文号": "花发改核[2023]100号",
    "建设单位联系人": "张三",
    "联系方式": "13800138000",
    
    # 1.2 关键参数
    "项目行业类别": "C3670汽车零部件及配件制造",
    "项目所在区域": "广州市花都区",
    "项目详细地址": "广州市花都区新雅街路号",
    "项目所在地址": "广州市花都区新雅街路号",
    "用地性质": "工业用地",
    "补充合规信息": "不属于两高项目，不在生态红线内",

    # 1.3 建设单位信息
    "construction_unit": "广州汽车零部件有限公司",
    "construction_credit_code": "91440100MA59XXXXXX",
    "construction_legal_rep": "李四",
    "construction_main_responsible": "李四",
    "construction_manager": "王五",
    "建设单位": "广州汽车零部件有限公司", # 中文映射
    "建设单位名称": "广州汽车零部件有限公司", # 映射 Prompt 变量

    # 1.4 编制单位信息
    "preparation_unit": "广州环境技术有限公司",
    "preparation_credit_code": "91440100MA4L654321",
    "preparation_legal_rep": "赵六",
    "preparation_host_name": "孙七",
    "preparation_host_cert_id": "2016035430350000003512340000",
    "preparation_host_credit_id": "BH012345",
    "main_compiler_name": "周八",
    "main_compiler_content": "第一章、第二章",
    "main_compiler_credit_id": "BH012346",
    "环评单位名称": "广州环境技术有限公司", # 映射 Prompt 变量

    # ------------------ 2. 工程分析默认值 ------------------
    # 2.1
    "现有项目情况": "无现有项目",
    "项目建设缘由": "为满足市场需求，建设新生产线",
    
    # 2.2
    "建筑面积": "5000",
    "建设内容详情": "建设生产车间1栋，仓库1栋，办公楼1栋",
    
    # 2.3
    "主体工程详情": "拟建注塑生产线2条，组装生产线4条",
    "辅助工程详情": "原材料仓库、成品仓库、模具维修间",
    "公用工程详情": "供水、供电依托市政管网",
    "环保工程详情": "注塑废气采用UV光解+活性炭吸附处理",
    "表格编号": "2-3",

    # 2.7
    "总用水量": "1000t/a",
    "污水处理厂名称": "新华污水处理厂",
    "生产废水处理工艺": "隔油沉淀+三级化粪池",
    "废气类型": "VOCs、破碎粉尘",
    "收集处理工艺": "集气罩+活性炭吸附",
    "排气筒高度": "15m",

    # ------------------ 3. 补充及表格默认值 ------------------
    # 3.1 & 3.2
    "声环境功能区类别": "2类",
    "项目建设方式": "租用已建成厂房进行生产",
    "地面处理措施": "地面已全面硬底化，并采取防渗防腐处理",
    "污染物排放情况": "不产生重金属、持久性有机污染物等有毒有害物质，无生产废水产生，生活污水经预处理后间接排入市政管网，大气污染物不含毒有害组分，无土壤、地下水沉降污染风险",

    "extra_compliance_content": "",  # 1.4 其他符合性分析补充
    "project_origin_content": "",    # 2.1 项目由来及概况补充
    "engineering_content": "",        # 2.2 工程内容
    "project_composition_content": "",           # 2.3 项目组成
    # Excel转HTML默认值
    "material_table_html": read_initial_html("second/主要原辅材料.html"),
    "properties_table_html": read_initial_html("second/原辅材料理化性质.html"),
    "equipment_table_html": read_initial_html("second/主要生产设备清单.html"),
    "air_quality_table_html": read_initial_html("third/环境空气质量现状评价表.html"),
    "water_quality_table_html": read_initial_html("third/水环境质量现状评价表.html"),
    "environmental_protection_target_table_html" : read_initial_html("third/环境保护目标一览表.html"),
    "water_pollutant_standard_table_html" : read_initial_html("third/水污染物排放控制标准表.html"),
    "air_pollutant_standard_table_html" : read_initial_html("third/大气污染物排放控制标准表.html"),
    "domestic_sewage_table_html" : read_initial_html("fourth/生活污水排放情况表.html"),
    "waste_gas_table_html" : read_initial_html("fourth/废气收集效率参考值表.html"),
    
    # 移除默认填充内容，逻辑生成后直接覆盖，避免重复定义

    "noise_table_html" : read_initial_html("fourth/噪声预测结果表.html"),
    "solid_waste_table_html" : read_initial_html("fourth/固体废物产生及处置一览表.html"),
    "supervision_checklist_table_html" : read_initial_html("fifth/环境保护措施监督检查清单表.html"),
    
    # 3. 结论默认值
    "air_quality_conclusion": "根据监测结果，项目所在区域各监测因子浓度均满足相关标准限值要求，区域环境空气质量良好。",
    "water_quality_conclusion": "根据监测结果，纳污水体各监测因子浓度均满足相关标准限值要求，水环境质量现状良好。",
}




# -------------------------- 数据收集函数 --------------------------
def collect_project_info(
    project_name, project_no, project_location, project_coordinates, 
    construction_nature, national_industry_category, project_industry_category,
    declaration_status, total_investment, environmental_investment, 
    environmental_investment_ratio, construction_period, land_area,
    start_construction_desc, approval_department, approval_no,
    contact_person, contact_phone
):
    user_data.update({
        "project_name": project_name,
        "project_no": project_no,
        # 映射 Prompt 变量
        "建设项目名称": project_name,
        "项目代码": project_no,
        "建设地点": project_location,
        "地理坐标": project_coordinates,
        "建设性质": construction_nature,
        "国民经济行业类别": national_industry_category,
        "建设项目行业类别": project_industry_category,
        "建设项目申报情形": declaration_status,
        "总投资万元": str(total_investment),
        "环保投资万元": str(environmental_investment),
        "环保投资占比%": str(environmental_investment_ratio),
        "施工工期": construction_period,
        "用地用海面积㎡": str(land_area),
        "是否开工建设说明": start_construction_desc,
        "项目审批核准备案部门": approval_department,
        "项目审批核准备案文号": approval_no,
        "建设单位联系人": contact_person,
        "联系方式": contact_phone,
        # 补充映射 Prompt 所需的别名
        "用地面积": str(land_area),
        "项目所在地址": project_location, # 优先使用建设地点，或者 collect_gen_params 的详细地址覆盖
    })
    return "✅ 项目详细信息已保存"

def collect_gen_params(p_industry, p_region, p_address, p_land, p_compliance):
    user_data.update({
        "项目行业类别": p_industry,
        "项目所在区域": p_region,
        "项目详细地址": p_address,
        "用地性质": p_land,
        "补充合规信息": p_compliance,
        # 补充映射
        "项目所在地址": p_address, # 如果这里更详细，则覆盖上面的
    })
    return "✅ 关键参数已保存！"


def collect_construction_unit_info(
    construction_unit, construction_credit_code, construction_legal_rep,
    construction_main_responsible, construction_manager
):
    user_data.update({
        "construction_unit": construction_unit,
        "construction_credit_code": construction_credit_code,
        "construction_legal_rep": construction_legal_rep,
        "construction_main_responsible": construction_main_responsible,
        "construction_manager": construction_manager,
        # 映射中文键名
        "建设单位": construction_unit,
        "建设单位名称": construction_unit, # 补充映射
        "建设单位联系人": construction_manager,
        "联系方式": "（需补充联系方式）"  # 暂无输入框，给个默认值
    })
    return "✅ 建设单位信息已保存"

def collect_preparation_unit_info(
    preparation_unit, preparation_credit_code, preparation_legal_rep,
    preparation_host_name, preparation_host_cert_id, preparation_host_credit_id,
    main_compiler_name, main_compiler_content, main_compiler_credit_id
):
    user_data.update({
        "preparation_unit": preparation_unit,
        "preparation_credit_code": preparation_credit_code,
        "preparation_legal_rep": preparation_legal_rep,
        "preparation_host_name": preparation_host_name,
        "preparation_host_cert_id": preparation_host_cert_id,
        "preparation_host_credit_id": preparation_host_credit_id,
        "main_compiler_name": main_compiler_name,
        "main_compiler_content": main_compiler_content,
        "main_compiler_credit_id": main_compiler_credit_id,
        "环评单位名称": preparation_unit # 补充映射
    })
    return "✅ 编制单位信息已保存"

def collect_project_details_info(
    existing_project_condition, project_construction_reason,  # 2.1
    building_area, construction_content_detail,              # 2.2
    main_project_detail, auxiliary_project_detail,           # 2.3
    public_project_detail, environmental_project_detail,     # 2.3
    table_number,                                            # 2.3
    total_water_usage, sewage_plant_name, wastewater_process, # 2.7
    exhaust_gas_type, collection_process, chimney_height      # 2.7
):
    user_data.update({
        "现有项目情况": existing_project_condition,
        "项目建设缘由": project_construction_reason,
        "建筑面积": building_area,
        "建设内容详情": construction_content_detail,
        "主体工程详情": main_project_detail,
        "辅助工程详情": auxiliary_project_detail,
        "公用工程详情": public_project_detail,
        "环保工程详情": environmental_project_detail,
        "表格编号": table_number,
        "总用水量": total_water_usage,
        "污水处理厂名称": sewage_plant_name,
        "生产废水处理工艺": wastewater_process,
        "废气类型": exhaust_gas_type,
        "收集处理工艺": collection_process,
        "排气筒高度": chimney_height
    })
    return "✅ 第二章工程详细信息已保存"

def collect_chapter3_info(
    acoustic_environment_zone,
    project_construction_method,
    ground_treatment_measures,
    pollutant_discharge_situation
):
    user_data.update({
        "声环境功能区类别": acoustic_environment_zone,
        "项目建设方式": project_construction_method,
        "地面处理措施": ground_treatment_measures,
        "污染物排放情况": pollutant_discharge_situation
    })
    return "✅ 第三章关键参数已保存"

def create_upload_handler(storage_key):
    """
    通用文件上传处理工厂函数
    :param storage_key: user_data 中用于存储文件内容的键名
    :return: 一个可以直接传给 gradio 的处理函数
    """
    def handler(file_obj):
        if not file_obj:
            return "没有上传文件"
        
        try:
            import docx
            doc = docx.Document(file_obj.name)
            full_text = []
            for para in doc.paragraphs:
                full_text.append(para.text)
            
            extracted_content = "\n".join(full_text)
            
            # 动态更新指定的键值
            user_data[storage_key] = extracted_content
            
            print(f"[Upload] Key: {storage_key} | Extracted: {len(extracted_content)} chars")
            
            return f"✅ 解析成功！已提取 {len(extracted_content)} 字到变量【{storage_key}】，将在生成时整合。"
        except Exception as e:
            return f"❌ 文件解析失败: {str(e)}"
            
    return handler

def get_excel_template(filename):
    """获取示例Excel模板路径"""
    template_path = os.path.join(TEMPLATE_DIR, "manufacture_of_automotive_parts_and_accessories", "data", filename)
    if os.path.exists(template_path):
        return template_path
    return None

def get_content_template(filename):
    """获取内容模板文件路径 (.docx)"""
    template_path = os.path.join(TEMPLATE_DIR, "manufacture_of_automotive_parts_and_accessories", "content", filename)
    if os.path.exists(template_path):
        return template_path
    return None

def update_logic_based_content():
    """触发基于数据的逻辑生成"""
    # 1. 废气逻辑 (需设备)
    if "raw_equipment_df" in user_data:
        try:
            content = analyze_waste_gas_logic(user_data["raw_equipment_df"])
            user_data["waste_gas_analysis_content"] = content
            print(f"[Logic] Waste Gas 4.2.3 Generated ({len(content)} chars)")
            
            # 2. 噪声逻辑 (需设备)
            noise_content = analyze_noise_logic(user_data["raw_equipment_df"])
            user_data["noise_analysis_content"] = noise_content
            print(f"[Logic] Noise 4.2.4 Generated ({len(noise_content)} chars)")
            
        except Exception as e:
            print(f"[Logic] Error generating equipment based content: {e}")

    # 3. 固废逻辑 (需设备 + 材料)
    # 即使只有设备或只有材料，也可以尝试跑一下
    df_eq = user_data.get("raw_equipment_df")
    df_mat = user_data.get("raw_material_df")
    
    if df_eq is not None or df_mat is not None:
        try:
            sw_content = analyze_solid_waste_logic(df_eq, df_mat)
            user_data["solid_waste_analysis_content"] = sw_content
            print(f"[Logic] Solid Waste 4.2.5 Generated ({len(sw_content)} chars)")
        except Exception as e:
             print(f"[Logic] Error generating solid waste content: {e}")

#新增根据设备清单分析废气环节逻辑4.2.3（测试版本）
def create_excel_upload_handler(storage_key, col_widths=None, validator=None, conclusion_key=None):
    """创建并返回一个处理Excel上传的函数 closure"""
    def handler(file_obj):
        if not file_obj:
            return "❌ 请先上传文件"
        
        # 获取文件名（gradio temp path）
        file_path = file_obj.name 
        section_name = storage_key
        
        # [Agent Adaptor] 保存文件路径到全局变量，供 Agent 使用
        if "equipment" in storage_key or "设备" in storage_key:
            user_file_paths["equipment_list"] = file_path
            print(f"[Agent] Saved equipment list path: {file_path}")
        elif "material" in storage_key or "材料" in storage_key:
             user_file_paths["material_list"] = file_path
             print(f"[Agent] Saved material list path: {file_path}")
        
        # 转换
        html_content = convert_excel_to_html(file_path, section_name, col_widths)
        if html_content.startswith("错误") or html_content.startswith("Error"):
            return f"❌ {html_content}"
            
        # 存入 user_data
        user_data[storage_key] = html_content
        
        # [逻辑层接入] 保存原始DataFrame并触发逻辑分析
        try:
            # 尝试读取
            df_temp = pd.read_excel(file_path)
            
            # 根据 key 判别归档
            if "equipment" in storage_key or "设备" in storage_key:
                user_data["raw_equipment_df"] = df_temp
                update_logic_based_content() # 触发更新
            elif "material" in storage_key or "材料" in storage_key:
                user_data["raw_material_df"] = df_temp
                update_logic_based_content() # 触发更新

        except Exception as logic_e:
            print(f"[Upload] Logic update skipped: {logic_e}")

        # 验证逻辑
        validation_msg = ""
        if validator and conclusion_key:
            try:
                # 复用或重新读取
                df = df_temp if 'df_temp' in locals() else pd.read_excel(file_path) 
                conclusion = validator(df)
                user_data[conclusion_key] = conclusion
                validation_msg = f"\n✅ 数据验证已完成: {conclusion[:30]}..."
                print(f"[Validator] {conclusion_key} updated: {conclusion}")
            except Exception as e:
                print(f"[Validator] Error validating {storage_key}: {e}")
                validation_msg = "\n⚠️ 数据验证失败，将使用默认结论。"

        return f"✅ 表格已生成并更新 (Key: {storage_key}){validation_msg}"
    
    return handler

def get_compliance_template():
    """获取示例模板路径"""
    template_path = os.path.join(TEMPLATE_DIR, "manufacture_of_automotive_parts_and_accessories", "content", "其他相符性分析.docx")
    #template_path = os.path.join(os.path.dirname(__file__), "templates", "其他相符性分析.docx")
    if os.path.exists(template_path):
        return template_path
    return None

# -------------------------- 核心生成逻辑 --------------------------
def replace_placeholders(text, data_dict):
    """替换文本中的占位符"""
    for key, value in data_dict.items():
        placeholder = "{" + key + "}"
        if value is None:
            value = ""
        text = text.replace(placeholder, str(value))
    return text

async def generate_section_content(section_name):
    """生成单章内容"""
    if section_name not in prompts:
        return f"错误：未找到章节配置 {section_name}"
        
    config = prompts[section_name]
    template_content = config["prompt"]
    
    # half-auto 类型直接替换占位符
    if config["type"] == "half-auto":
        # 1. 先进行替换
        final_content = replace_placeholders(template_content, user_data)
        
        # 2. 转义剩余的 { } 以防被誤認為 Prompt 變量
        # 注意：正常 Markdown 表格可能有 | {key} |，如果 key 没被替换，这里转义是安全的
        # 但如果本来就是想要保留的 {}，则比较麻烦。
        # LangChain 的 from_template 默认把 {variable} 当作变量。
        # 如果 user_data 缺数据，replace_placeholders 不会替换，
        # 导致 LangChain 报错 "Missing variable"。
        # 我们的策略是：如果没被替换，说明缺数据，我们把它们替换成 "【未填写】" 以避免报错。
        
        # 简单正则替换剩下的 {key} 为 "【未填写:key】"
        import re
        final_content = re.sub(r'\{([^{}]+)\}', r'【未填写:\1】', final_content)

        # 保存中间结果到 results 目录（模拟Type A架构）
        PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        results_dir = os.path.join(PROJECT_ROOT, "results")
        os.makedirs(results_dir, exist_ok=True)
        
        file_path = os.path.join(results_dir, f"{section_name}.md")
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                 f.write(final_content)
            print(f"[Generate] Saved {section_name} to {file_path}")
        except Exception as e:
            print(f"[Generate] Error saving {section_name}: {e}")
             
        return final_content
    
    elif config["type"] == "rag-llm":
        # RAG+LLM 生成
        # 1. 查询数据库
        all_rag_results = []
        if "query" in config:
            for q in config["query"]:
                query_text = replace_placeholders(q["query"], user_data)
                # 清理 query 中的未替换占位符，以免干扰 embedding
                import re
                query_text = re.sub(r'\{([^{}]+)\}', '', query_text)
                
                info_type = q.get("info_type")
                
                rag_result = await milvus_search(
                    config["db"], 
                    query=query_text, 
                    info_type=info_type,
                    limit=5  # 限制条数
                )
                if isinstance(rag_result, list):
                     all_rag_results.extend(rag_result)
                else:
                     all_rag_results.append(str(rag_result))
        
        # 组装RAG上下文
        rag_context = "\n".join(all_rag_results)
        
        # 2. 替换Prompt中的占位符
        filled_prompt = replace_placeholders(template_content, user_data)
        
        # 3. 将RAG结果注入Prompt
        final_prompt = f"{filled_prompt}\n\n【参考法规标准资料】:\n{rag_context}"
        
        # 4. 关键修正：LangChain 调用前，必须处理掉所有未替换的 { }
        # 否则 ChatPromptTemplate 会认为那是 input variable 并报错 missing variable
        final_prompt = re.sub(r'\{([^{}]+)\}', r'【未填写:\1】', final_prompt)
        # 另外，由于我们要直接传给 LLM 纯字符串，我们可以直接用 invoke(input={})，
        # 或者使用 ChatPromptTemplate.from_messages([("human", final_prompt)])
        # 上面的 call_llm 内部用了 ChatPromptTemplate.from_template(prompt)，它会解析 {}
        # 所以必须把所有 {} 转义或替换掉。
        # 如果 prompt 里本来就有 { } (比如 CSS 或者 JSON 示例)，那会被误伤。
        # 考虑到这是 LLM Prompt，通常是自然语言。
        # 我们用 {{ }} 转义那些不应该被解析的，或者直接全都替换成文本了。
        # 上面的正则 re.sub 已经把 {key} 变成了 【未填写:key】，所以没有 { } 了。
        
        # 4. 调用LLM
        generated_content = await call_llm(final_prompt)
        
        # 保存结果
        PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        results_dir = os.path.join(PROJECT_ROOT, "results")
        os.makedirs(results_dir, exist_ok=True)
        file_path = os.path.join(results_dir, f"{section_name}.md")
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                 f.write(generated_content)
        except Exception as e:
            print(f"[Generate] Error saving {section_name}: {e}")
            
        return generated_content
        
    elif config["type"] == "fixed":
        # 固定内容直接保存
        final_content = template_content
        
        PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        results_dir = os.path.join(PROJECT_ROOT, "results")
        os.makedirs(results_dir, exist_ok=True)
        
        file_path = os.path.join(results_dir, f"{section_name}.md")
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                 f.write(final_content)
            print(f"[Generate] Saved fixed section {section_name} to {file_path}")
        except Exception as e:
            print(f"[Generate] Error saving {section_name}: {e}")
            
        return final_content
        
    else:
        return "该章节暂未实现自动生成"

async def generate_full_report():
    """生成完整报告 (Agent驱动版)"""
    print("--- [Hooks] Starting Agent-Driven Report Generation ---")
    
    # 1. 构建初始状态
    initial_state = {
        "project_data": user_data,
        "file_paths": user_file_paths,
        "task_queue": [],  # 默认流程
        "messages": [],
        "current_step": "init",
        "error_logs": []
    }
    
    # 2. 初始化 Agent Graph
    try:
        app = create_report_agent_graph()
        
        # 3. 执行 Graph
        # invoke 会根据拓扑结构依次执行 Manager -> Engineer -> Writer
        final_state = await app.ainvoke(initial_state)
        
        # 4. 获取结果 & 更新 user_data
        # Engineer 产生的数据已经合并在 final_state['project_data'] 中
        # Writer 生成的中间文件已经在 results/ 下
        
        # 将 Agent 产生的新数据同步回 user_data (以便 Word 生成工具使用)
        # 主要是 waste_gas_analysis_content 等
        updated_data = final_state.get("project_data", {})
        user_data.update(updated_data)
        
        print("--- [Hooks] Agent Workflow Complete. Generating Word... ---")
        
        # 5. 生成最终 Word (Type A 架构：利用 results/ 下的 md 文件)
        output_file = generate_word_report_tool(user_data, "汽车零部件及配件制造环评报告.docx")
        
        return output_file
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        # 使用 gr.Error向前端反馈错误，避免返回字符串导致File组件解析失败
        raise gr.Error(f"Agent 运行或生成 Word 失败: {str(e)}")