# -*- coding: utf-8 -*-

"""
固体废物产排映射配置 (汽车零部件及配件制造)
用于 4.2.5 固废章节的逻辑判断
"""

# 固废产生规则
# "id": 唯一标识
# "keywords": 匹配【设备】或【原辅料】的关键词
# "waste_name": 固废名称
# "waste_category": "general" (一般) / "hazardous" (危废) / "domestic" (生活)
# "waste_code": 危废代码 (HWXX)
# "description": 产生环节描述

SOLID_WASTE_PATTERNS = [
    # --- 一般工业固废 ---
    {
        "id": "scrap_metal",
        "keywords": ["冲床", "切割", "加工中心", "数控车床", "钻床", "铣床", "金属板", "钢材", "铝材"],
        "waste_name": "金属边角料及屑",
        "waste_category": "general",
        "waste_code": None,
        "description": "金属机加工过程中产生的废边角料及金属屑。"
    },
    {
        "id": "scrap_plastic",
        "keywords": ["注塑", "挤出", "塑料粒子", "塑料颗粒", "ABS", "PP", "PE"],
        "waste_name": "塑料边角料及不合格品",
        "waste_category": "general",
        "waste_code": None,
        "description": "注塑生产及检验过程中产生的废塑料边角料及不合格品。"
    },
    {
        "id": "waste_packaging",
        "keywords": ["包装", "纸箱"], # 通用，一般都会有
        "waste_name": "废包装材料",
        "waste_category": "general",
        "waste_code": None,
        "description": "原料拆包及成品包装过程中产生的废纸箱、废塑料袋。"
    },
    {
        "id": "welding_slag",
        "keywords": ["焊", "焊丝", "焊条"],
        "waste_name": "焊渣",
        "waste_category": "general",
        "waste_code": None,
        "description": "焊接工序产生的焊渣及废焊材。"
    },
    
    # --- 危险废物 ---
    {
        "id": "waste_cutting_fluid",
        "keywords": ["切削液", "磨削液", "乳化液"],
        "waste_name": "废切削液/废磨削液",
        "waste_category": "hazardous",
        "waste_code": "HW09 (900-006-09)",
        "description": "机加工过程切削液/磨削液定期更换产生的废液。"
    },
    {
        "id": "waste_oil",
        "keywords": ["机油", "润滑油", "液压油"], # 设备维护通用
        "waste_name": "废机油/废润滑油",
        "waste_category": "hazardous",
        "waste_code": "HW08 (900-214-08)",
        "description": "设备维护保养过程中更换产生的废矿物油。"
    },
    {
        "id": "oily_rag",
        "keywords": ["机油", "润滑油", "切削液", "设备维护"], # 伴随废油产生
        "waste_name": "含油废抹布/手套",
        "waste_category": "hazardous",
        "waste_code": "HW49 (900-041-49)",
        "description": "设备维护擦拭及清理过程中产生的沾染矿物油的废抹布、废手套等。"
    },
    {
        "id": "waste_activated_carbon",
        "keywords": ["活性炭", "吸附"], # 环保设备
        "waste_name": "废活性炭",
        "waste_category": "hazardous",
        "waste_code": "HW49 (900-039-49)",
        "description": "有机废气治理设施（活性炭吸附装置）定期更换产生的饱和废活性炭。"
    },
    {
        "id": "waste_packaging_barrel",
        "keywords": ["切削液", "机油", "油漆", "胶水", "稀释剂", "清洗剂"],
        "waste_name": "废包装桶",
        "waste_category": "hazardous",
        "waste_code": "HW49 (900-041-49)",
        "description": "盛装切削液、机油、油漆等化学品的废包装桶。"
    },
    {
        "id": "paint_residue",
        "keywords": ["喷漆", "烤漆", "涂装"],
        "waste_name": "漆渣",
        "waste_category": "hazardous",
        "waste_code": "HW12 (900-252-12)",
        "description": "喷漆废水处理系统产生的漆渣。"
    }
]
