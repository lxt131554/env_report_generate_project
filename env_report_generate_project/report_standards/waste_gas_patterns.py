# -*- coding: utf-8 -*-

"""
废气产污环节映射配置 (汽车零部件及配件制造)
用于 4.2.3 废气章节的逻辑判断
"""

WASTE_GAS_PATTERNS = [
    {
        "id": "injection_molding",
        "keywords": ["注塑", "挤出", "吸塑", "吹塑"],
        "title": "注塑/挤出废气",
        "pollutants": ["非甲烷总烃", "臭气浓度"],
        "description": "塑料粒子在注塑机/挤出机料筒内加热熔融过程中产生的有机废气。",
        "source_type": "organic"
    },
    {
        "id": "crushing",
        "keywords": ["破碎", "粉碎"],
        "title": "破碎粉尘",
        "pollutants": ["颗粒物"],
        "description": "不合格品及边角料在破碎机破碎过程中产生的粉尘。",
        "source_type": "dust"
    },
    {
        "id": "welding",
        "keywords": ["焊", "点焊", "激光焊", "氩弧焊", "二保焊"],
        "title": "焊接烟尘",
        "pollutants": ["颗粒物"],
        "description": "金属部件焊接过程中产生的高温烟尘。",
        "source_type": "dust"
    },
    {
        "id": "machining_dust",
        "keywords": ["打磨", "抛光", "砂轮", "切割", "钻孔", "铣", "车床"],
        "title": "机加工及打磨粉尘",
        "pollutants": ["颗粒物"],
        "description": "金属件钻孔、切割、去毛刺、打磨工序产生的金属粉尘。",
        "source_type": "dust"
    },
    {
        "id": "painting",
        "keywords": ["喷漆", "涂装", "烤漆", "喷涂"],
        "title": "涂装及烘干废气",
        "pollutants": ["非甲烷总烃", "苯系物", "颗粒物(漆雾)"],
        "description": "工件表面喷漆及后续烘干固化过程中有机溶剂挥发及漆雾产生。",
        "source_type": "organic"
    },
    {
        "id": "gluing",
        "keywords": ["涂胶", "点胶", "粘接"],
        "title": "涂胶废气",
        "pollutants": ["非甲烷总烃"],
        "description": "工件表面涂胶及固化过程中有机溶剂挥发。",
        "source_type": "organic"
    },
     {
        "id": "cleaning",
        "keywords": ["清洗机", "超声波清洗"],
        "title": "清洗废气",
        "pollutants": ["非甲烷总烃"],
        "description": "使用有机溶剂清洗剂进行清洗时产生的挥发性有机废气（若使用水基清洗剂则通常忽略）。",
        "source_type": "organic"
    }
]
