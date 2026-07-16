import os
import pandas as pd
from config import TEMPLATE_DIR
from agent_core.state import ReportState
from utils.excel_utils import convert_excel_to_html
from agent_core.tools.analysis_tools import (
    analyze_waste_gas_tool,
    analyze_noise_tool,
    analyze_solid_waste_tool
)
from utils.validator_utils import validate_air_quality, validate_water_quality

def get_default_content_template_path(filename):
    """获取 content 目录下的默认 HTML 模板路径"""
    # 路径结构: templates/manufacture_of.../content/xxx.html
    return os.path.join(TEMPLATE_DIR, "manufacture_of_automotive_parts_and_accessories", "content", filename)

def read_html_template(filename):
    """读取默认 HTML 模板内容"""
    path = get_default_content_template_path(filename)
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"<div>Error reading default template: {e}</div>"

def engineer_node(state: ReportState):
    """
    工程工程师节点 (Engineer Node)
    职责：
    1. 处理 Excel 文件：
       - 若上传：转换为 HTML 表格。
       - 若未上传：读取默认 content/*.html 模板。
    2. 执行数据分析 (逻辑计算)。
    3. 将结果写入 State。
    """
    print("--- [Engineer] Starting Analysis ---")
    
    file_paths = state.get("file_paths", {})
    project_data = state.get("project_data", {})
    updates = {}

    # --- 1. 处理 2.6 主要生产设备 ---
    equipment_file = file_paths.get("equipment_list")
    
    if equipment_file and os.path.exists(equipment_file):
        # Case A: 用户上传 -> 转 HTML
        try:
            # 这里的 HTML 不像 Markdown 那样容易被 LLM "理解"，但适合 word 生成器
            # 我们尽量保持格式
            html_content = convert_excel_to_html(equipment_file, "主要生产设备清单")
            # 包裹一层，确保与旧逻辑一致
            # 旧逻辑在 hooks 里直接替换了 user_data['2.6 主要生产设备清单']
            # 这里我们把内容生成到 'equipment_table_content'
            updates["equipment_table_content"] = html_content
            print(f"--- [Engineer] Equipment Table Converted from Excel to HTML")
        except Exception as e:
            print(f"--- [Engineer] Error converting Equipment Excel: {e}")
            updates["equipment_table_content"] = f"<div>Excel转换失败: {e}</div>"
    else:
        # Case B: 无上传 -> 读默认 HTML 模板
        print(f"--- [Engineer] No Equipment file. Loading default HTML template.")
        # 模板位于 templates/.../content/second/ 下
        updates["equipment_table_content"] = read_html_template(os.path.join("second", "主要生产设备清单.html"))
    
    # --- 2. 处理 2.4 原辅材料 ---
    material_file = file_paths.get("material_list")
    
    if material_file and os.path.exists(material_file):
        try:
            html_content = convert_excel_to_html(material_file, "主要原辅材料")
            updates["material_table_content"] = html_content
            print(f"--- [Engineer] Material Table Converted from Excel to HTML")
        except Exception as e:
            print(f"--- [Engineer] Error converting Material Excel: {e}")
            updates["material_table_content"] = f"<div>Excel转换失败: {e}</div>"
    else:
        print(f"--- [Engineer] No Material file. Loading default HTML template.")
        # 注意：这里需要确保该目录下有 `主要原辅材料.html`
        updates["material_table_content"] = read_html_template(os.path.join("second", "主要原辅材料.html"))

    # --- 3. 逻辑分析 (废气/噪声/固废) ---
    # 只要有 Excel 文件 (用户上传的)，就跑逻辑分析
    # 如果没有上传，就无法进行真的逻辑分析，只能跳过，或者基于默认数据做 Mock
    # 鉴于之前用户的需求是“未上传则用模板”，那分析结果可能也应该是空的，或者模板里自带了
    
    valid_equip = equipment_file and os.path.exists(equipment_file)
    valid_mat = material_file and os.path.exists(material_file)
    
    if valid_equip:
        # 废气 & 噪声
        try:
            waste_gas_content = analyze_waste_gas_tool(equipment_file)
            updates["waste_gas_analysis_content"] = waste_gas_content
        except Exception: pass
            
        try:
            noise_content = analyze_noise_tool(equipment_file)
            updates["noise_analysis_content"] = noise_content
        except Exception: pass

    if valid_equip or valid_mat:
        # 固废
        try:
            sw_content = analyze_solid_waste_tool(
                equipment_file if valid_equip else None,
                material_file if valid_mat else None
            )
            updates["solid_waste_analysis_content"] = sw_content
        except Exception: pass

    # --- 4. 处理第三章 环境现状与标准 (智能完善) ---
    
    # helper: 尝试读取 DataFrame 进行分析
    def try_analyze_quality(file_path, validator_func):
        if file_path and os.path.exists(file_path):
            try:
                df = pd.read_excel(file_path)
                return validator_func(df)
            except Exception as e:
                print(f"Error validating {file_path}: {e}")
        return None

    # 3.1.1 空气质量
    # 优先使用上传文件
    air_quality_file = file_paths.get("air_quality_table")
    if air_quality_file and os.path.exists(air_quality_file):
        # 1. 转换表格
        updates["air_quality_table_html"] = convert_excel_to_html(air_quality_file, "3.1.1 环境空气质量")
        # 2. 生成结论
        conclusion = try_analyze_quality(air_quality_file, validate_air_quality)
        if conclusion:
            updates["air_quality_conclusion"] = conclusion
            print(f"--- [Engineer] Air Quality Conclusion Generated: {conclusion}")
    
    # 兜底逻辑：如果前面的操作没有生成 html 或 conclusion，加载默认
    if not updates.get("air_quality_table_html") and not project_data.get("air_quality_table_html"):
        updates["air_quality_table_html"] = read_html_template(os.path.join("third", "环境空气质量现状评价表.html"))

    if not updates.get("air_quality_conclusion") and not project_data.get("air_quality_conclusion"):
        updates["air_quality_conclusion"] = "本项目所在区域环境空气质量良好，各监测因子均符合二级标准要求。"
    
    # 3.1.2 水环境
    water_quality_file = file_paths.get("water_quality_table")
    if water_quality_file and os.path.exists(water_quality_file):
        updates["water_quality_table_html"] = convert_excel_to_html(water_quality_file, "3.1.2 水环境质量")
        conclusion = try_analyze_quality(water_quality_file, validate_water_quality)
        if conclusion:
            updates["water_quality_conclusion"] = conclusion
            print(f"--- [Engineer] Water Quality Conclusion Generated: {conclusion}")

    if not updates.get("water_quality_table_html") and not project_data.get("water_quality_table_html"):
        updates["water_quality_table_html"] = read_html_template(os.path.join("third", "水环境质量现状评价表.html"))
        
    if not updates.get("water_quality_conclusion") and not project_data.get("water_quality_conclusion"):
        updates["water_quality_conclusion"] = "本项目纳污水体水质现状符合对应功能区标准，地表水环境质量良好。"
    
    # 3.1.3 声环境
    if not project_data.get("声环境功能区类别"):
        updates["声环境功能区类别"] = "2"
    
    # 3.1.4 地下水、土壤
    # 尝试基于已有项目信息生成结论，而非简单硬编码
    if not project_data.get("项目建设方式"):
        construction_detail = project_data.get("建设内容详情", "")
        if "租" in construction_detail:
            updates["项目建设方式"] = "租赁已建成标准工业厂房进行生产"
        elif "建" in construction_detail:
            updates["项目建设方式"] = "拟在红线范围内新建厂房"
        else:
             updates["项目建设方式"] = "租赁已建成标准工业厂房进行生产" # 默认

    if not project_data.get("地面处理措施"):
        updates["地面处理措施"] = "地面已全面硬底化，并对重点区域采取防渗防腐处理"

    if not project_data.get("污染物排放情况"):
        # 基于环保工程详情简单推断
        env_detail = project_data.get("环保工程详情", "")
        base_desc = "不产生重金属、持久性有机污染物等有毒有害物质；"
        if "生活污水" in env_detail or "化粪池" in env_detail:
             base_desc += "生活污水经预处理后间接排入市政管网；"
        else:
             base_desc += "无生产废水产生，生活污水经预处理后间接排入市政管网；"
             
        updates["污染物排放情况"] = base_desc + "大气污染物不含毒有害组分，无土壤、地下水沉降污染风险"

    # 3.2.1 保护目标
    if not project_data.get("environmental_protection_target_table_html"):
        updates["environmental_protection_target_table_html"] = read_html_template(os.path.join("third", "环境保护目标一览表.html"))
    
    # 3.3.1 水污染物标准
    if not project_data.get("water_pollutant_standard_table_html"):
        updates["water_pollutant_standard_table_html"] = read_html_template(os.path.join("third", "水污染物排放控制标准表.html"))
    
    # 3.3.2 大气污染物标准
    if not project_data.get("air_pollutant_standard_table_html"):
        updates["air_pollutant_standard_table_html"] = read_html_template(os.path.join("third", "大气污染物排放控制标准表.html"))

    # --- 5. 处理第四章 & 第五章 表格 (默认模板加载) ---
    
    # 4.2.1 生活污水
    if not project_data.get("domestic_sewage_table_html"):
        updates["domestic_sewage_table_html"] = read_html_template(os.path.join("fourth", "生活污水排放情况表.html"))

    # 4.2.3 废气
    if not project_data.get("waste_gas_table_html"):
        # 注意: 废气表暂用参考值表或需确认
        updates["waste_gas_table_html"] = read_html_template(os.path.join("fourth", "废气收集效率参考值表.html"))
    
    if not project_data.get("waste_gas_analysis_content"):
         updates["waste_gas_analysis_content"] = "（未上传设备清单，无法深入分析废气来源。建议补充上传以获取准确分析。）"

    # 4.2.4 噪声
    if not project_data.get("noise_table_html"):
        updates["noise_table_html"] = read_html_template(os.path.join("fourth", "噪声预测结果表.html"))
        
    if not project_data.get("noise_analysis_content"):
        updates["noise_analysis_content"] = "（未上传设备清单，无法进行噪声预测分析。）"

    # 4.2.5 固废
    if not project_data.get("solid_waste_table_html"):
        updates["solid_waste_table_html"] = read_html_template(os.path.join("fourth", "固体废物产生及处置一览表.html"))
        
    if not project_data.get("solid_waste_analysis_content"):
        updates["solid_waste_analysis_content"] = "（未上传材料/设备清单，无法进行固废分析。）"

    # 第五章 检查清单
    if not project_data.get("supervision_checklist_table_html"):
        updates["supervision_checklist_table_html"] = read_html_template(os.path.join("fifth", "环境保护措施监督检查清单表.html"))

    # 更新 State
    new_project_data = project_data.copy()
    new_project_data.update(updates)
    
    return {"project_data": new_project_data}
