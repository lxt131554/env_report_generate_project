# base_templates.py

# 模拟用户从 10 个 Word 文档中提取的“黄金标准”模板
# 这些模板包含了行业专业术语和结构，但留出了 {占位符} 供 LLM/Agent 填充

TEMPLATES = {
    "section_4_2_process_description": """
    ## 4.2 运营期环境影响保护措施
    
    ### 4.2.1 废气治理措施
    本项目在生产过程中产生的废气主要来源于{pollution_source}工序。
    针对该工序产生的{pollutant_type}，企业拟采用“{treatment_method}”处理工艺。
    
    具体流程如下：
    1. 集气效率分析：采用{collection_method}收集废气，根据《排污许可证申请与核发技术规范》，收集效率预计可达{efficiency}%。
    2. 治理设施描述：废气收集后进入{equipment_name}装置，其设计风量为{air_volume} m?/h。
    
    经上述措施处理后，废气排放满足《{emission_standard}》中的相关限值要求。
    """,
    
    "section_conclusion": """
    ## 第六章 结论
    
    本项目符合国家产业政策，选址符合当地规划。
    在落实本报告提出的各项污染防治措施后，废水、废气、噪声均可达标排放，固体废物可得到妥善处置。
    主要污染物排放总量控制指标为：
    - COD: {cod_total} t/a
    - NH3-N: {nh3n_total} t/a
    
    综上所述，从环境保护角度分析，本项目的建设是可行的。
    """
}

def get_template(section_key):
    return TEMPLATES.get(section_key, "未找到该章节的标准模板，请使用通用 Prompt 生成。")
