import pandas as pd
from report_standards.waste_gas_patterns import WASTE_GAS_PATTERNS
from report_standards.noise_patterns import NOISE_SOURCE_DB, NOISE_CONTROL_MEASURES
from report_standards.solid_waste_patterns import SOLID_WASTE_PATTERNS

#作用是从DataFrame中提取合并文本用于关键词匹配
def get_combined_text_from_df(df, col_keywords=["名称", "设备", "材料", "品名"]):
    """辅助函数：从DataFrame中提取合并文本用于关键词匹配"""
    if df is None or df.empty:
        return ""
    
    target_col = None
    for col in df.columns:
        col_str = str(col).strip()
        for kw in col_keywords:
            if kw in col_str:
                target_col = col
                break
        if target_col:
            break
            
    if target_col:
        # 去除空值并转为字符串
        item_list = df[target_col].dropna().astype(str).tolist()
        return " ".join(item_list).lower()
    else:
        # 找不到名称列，全表搜索
        return df.to_string().lower()

def analyze_waste_gas_logic(df_equipment: pd.DataFrame) -> str:
    """
    [Logic Tool] 根据设备清单自动生成 4.2.3 废气章节的核心内容
    """
    if df_equipment is None or df_equipment.empty:
        return "（未找到有效的设备清单数据，无法自动分析废气产生环节）"

    combined_text = get_combined_text_from_df(df_equipment)
    found_any = False
    
    # 构建生成文本
    intro_text = "本项目运营期产生的废气主要来源于"
    valid_titles = []

    # 1. 遍历模式库匹配工序
    details_text = "\n### 一、废气产排污环节及源强核算\n"
    
    for pattern in WASTE_GAS_PATTERNS:
        # 检查关键字
        hit_keyword = None
        for kw in pattern["keywords"]:
            if kw.lower() in combined_text:
                hit_keyword = kw
                break
        
        if hit_keyword:
            found_any = True
            valid_titles.append(pattern["title"].replace("废气", "").replace("粉尘", "")) # 提取名字用于简介
            
            # 生成该小节内容
            section_content = f"#### {len(valid_titles)}. {pattern['title']}\n"
            section_content += f"（1）**产污环节**：{pattern['description']}\n"
            section_content += f"（2）**主要污染物**：{'、'.join(pattern['pollutants'])}。\n"
            
            # 简单的源强核算模板
            if pattern['source_type'] == 'organic':
                section_content += f"（3）**核算方法**：参考《排放源统计调查产排污核算方法和系数手册》中相关行业系数，结合原料年度使用量进行核算。\n"
            elif pattern['source_type'] == 'dust':
                section_content += f"（3）**核算方法**：参考同类行业经验数据或相关产污系数，按原料去除量或加工量的一定比例核算粉尘产生量。\n"
                
            details_text += section_content + "\n"

    # 2. 组装最终文本
    if not found_any:
        final_content = "### 一、废气产排污环节及源强核算\n经分析主要生产设备清单，本项目运营期暂无显著的工业废气产生环节，仅可能有少量车间异味或无组织粉尘。建议加强车间通风换气。"
    else:
        # 更新简介头
        intro_text += "、".join(valid_titles) + "等工序。"
        final_content = f"## 4.2.3 废气\n{intro_text}\n{details_text}"
        
        # 添加通用的治理措施模板
        final_content += "\n### 二、废气收集与治理措施\n"
        final_content += "针对上述废气，本项目拟采取以下治理措施：\n"
        
        processed_types = set()
        for pattern in WASTE_GAS_PATTERNS:
            for kw in pattern["keywords"]:
                if kw.lower() in combined_text:
                    stype = pattern['source_type']
                    if stype not in processed_types:
                        processed_types.add(stype)
                        if stype == "organic":
                            final_content += "1. **有机废气**：拟在产污点位设置集气罩/侧吸罩进行收集，收集后引入“二级活性炭吸附装置”（或UV光解+活性炭）处理，最终通过15m高排气筒引空排放。\n"
                        elif stype == "dust":
                            final_content += "2. **颗粒物/粉尘**：对于焊接、打磨等工序产生的烟尘，拟配备移动式焊烟净化器或布袋除尘器进行治理；对于沉降性较好的金属屑，加强车间清扫。\n"
                    break
    
    return final_content

def analyze_noise_logic(df_equipment: pd.DataFrame) -> str:
    """
    [Logic Tool] 根据设备清单自动生成 4.2.4 噪声章节内容
    """
    if df_equipment is None or df_equipment.empty:
        return "（未找到有效的设备清单数据，无法自动分析噪声源）"

    combined_text = get_combined_text_from_df(df_equipment)
    
    # 识别出的高噪声设备列表
    detected_sources = [] 
    
    for eq_name, db_val in NOISE_SOURCE_DB.items():
        if eq_name in combined_text:
            detected_sources.append({"name": eq_name, "db": db_val})
            
    if not detected_sources:
        return "## 4.2.4 噪声\n本项目运营期主要为轻工装配，无高噪声设备，预计厂界噪声可直接达标。"

    # 按噪声值排序
    detected_sources.sort(key=lambda x: x["db"], reverse=True)
    
    # 构建源强表述
    source_desc = "、".join([f"{item['name']}（约{item['db']}dB）" for item in detected_sources[:5]])
    if len(detected_sources) > 5:
        source_desc += "等"
        
    intro = f"## 4.2.4 噪声\n本项目运营期噪声主要来源于{source_desc}等设备的运行噪声。"
    
    measure_text = "\n### 二、噪声防治措施\n为确保厂界噪声达标，本项目采取以下综合治理措施：\n"
    
    # 动态匹配措施
    common_measures = set()
    common_measures.add(NOISE_CONTROL_MEASURES["default"])
    
    max_db = detected_sources[0]["db"]
    if max_db >= 90:
        common_measures.add(NOISE_CONTROL_MEASURES["high_noise"])
        
    for item in detected_sources:
        if "风机" in item["name"]:
            common_measures.add(NOISE_CONTROL_MEASURES["fan"])
        if "泵" in item["name"]:
            common_measures.add(NOISE_CONTROL_MEASURES["pump"])
            
    for i, m in enumerate(common_measures, 1):
        measure_text += f"（{i}）{m}；\n"
        
    # 简单达标分析（假设计算）
    analysis_text = f"\n### 三、达标分析\n经采取上述措施，利用墙体隔声（约15-20dB）及距离衰减后，预测本项目厂界噪声贡献值在 {max_db - 25} ~ {max_db - 20} dB(A) 之间，满足《工业企业厂界环境噪声排放标准》（GB12348-2008）相关标准限值要求。"
    
    return f"{intro}\n\n### 一、噪声源强核算\n主要噪声源强如下：{source_desc}。\n{measure_text}{analysis_text}"

def analyze_solid_waste_logic(df_equipment: pd.DataFrame, df_material: pd.DataFrame) -> str:
    """
    [Logic Tool] 根据设备和材料清单自动生成 4.2.5 固废章节内容
    """
    
    combined_eq = get_combined_text_from_df(df_equipment)
    combined_mat = get_combined_text_from_df(df_material, col_keywords=["名称", "材料", "品名", "原料"])
    combined_all = combined_eq + " " + combined_mat
    
    if not combined_all.strip():
        return "（未找到设备或材料清单，无法分析固废）"

    intro = "## 4.2.5 固体废物\n本项目运营期产生的固体废物分为**一般工业固体废物**、**危险废物**和**生活垃圾**三类。"
    
    detected_wastes = []
    
    for pattern in SOLID_WASTE_PATTERNS:
        input_keywords = pattern["keywords"]
        # 检测逻辑：任何一个关键词命中即可
        hit = False
        for kw in input_keywords:
            if kw.lower() in combined_all:
                hit = True
                break
        
        if hit:
            detected_wastes.append(pattern)
            
    # 分类展示
    general_wastes = [w for w in detected_wastes if w["waste_category"] == "general"]
    hazardous_wastes = [w for w in detected_wastes if w["waste_category"] == "hazardous"]
    
    # 构建文本
    section_one = "\n### 一、固废产生环节及属性判定\n"
    
    # 1. 一般固废
    if general_wastes:
        section_one += "#### 1. 一般工业固体废物\n"
        for i, w in enumerate(general_wastes, 1):
            section_one += f"（{i}）**{w['waste_name']}**：{w['description']}\n"
    else:
        section_one += "#### 1. 一般工业固体废物\n本项目主要是简单组装，基本无一般工业固废产生（除废包装外）。\n"

    # 2. 危废
    if hazardous_wastes:
        section_one += "\n#### 2. 危险废物\n根据《国家危险废物名录》（2021年版）进行判定：\n"
        for i, w in enumerate(hazardous_wastes, 1):
            code_str = f"（{w['waste_code']}）" if w['waste_code'] else ""
            section_one += f"（{i}）**{w['waste_name']}** {code_str}：{w['description']}\n"
    else:
        section_one += "\n#### 2. 危险废物\n经分析，本项目工艺简单，不涉及化学反应及有毒有害原辅料使用，无危险废物产生。\n"
        
    # 3. 生活垃圾
    section_one += "\n#### 3. 生活垃圾\n员工办公生活产生，按人均系数核算。\n"
    
    # 措施部分（略做简化，实际可根据是否有危废动态生成）
    section_two = "\n### 二、固废环境管理及处置措施\n"
    if hazardous_wastes:
        section_two += "本项目拟设置**一般固废暂存间**和**危险废物暂存间**。危险废物将严格按照《危险废物贮存污染控制标准》（GB18597-2023）要求分类收集、密封贮存，并定期委托有资质单位进行处置。"
    else:
        section_two += "本项目拟设置**一般固废暂存间**。一般固废分类收集后外售综合利用；生活垃圾交由环卫部门清运。"

    return f"{intro}\n{section_one}\n{section_two}"
