# -*- coding: utf-8 -*-

# 声环境质量标准 (GB3096-2008)
#这里定义了不同功能区的噪声标准，以便于后续的验证使用
# 单位：dB(A)

# 0类：指康复疗养区等特别需要安静的区域。
NOISE_STANDARDS_LEVEL_0 = {
    "day": 50,
    "night": 40
}

# 1类：指以居民住宅、医疗卫生、文化教育、科研设计、行政办公为主要功能，需要保持安静的区域。
NOISE_STANDARDS_LEVEL_1 = {
    "day": 55,
    "night": 45
}

# 2类：指以商业金融、集市贸易为主要功能，或者居住、商业、工业混杂，需要维护住宅安静的区域。
# (标准对应此类：昼间≤60，夜间≤50)
NOISE_STANDARDS_LEVEL_2 = {
    "day": 60,
    "night": 50
}

# 3类：指以工业生产、仓储物流为主要功能，需要防止工业噪声对周围环境产生严重影响的区域。
NOISE_STANDARDS_LEVEL_3 = {
    "day": 65,
    "night": 55
}

# 4a类：指高速公路、一级公路、二级公路、城市快速路、城市主干路、城市次干路、城市轨道交通（地面段）、内河航道两侧区域。
NOISE_STANDARDS_LEVEL_4A = {
    "day": 70,
    "night": 55
}

# 4b类：指铁路干线两侧区域。
NOISE_STANDARDS_LEVEL_4B = {
    "day": 70,
    "night": 60
}

# 默认映射表，方便通过 "2类" 字符串查找
NOISE_STANDARDS_MAP = {
    "0类": NOISE_STANDARDS_LEVEL_0,
    "1类": NOISE_STANDARDS_LEVEL_1,
    "2类": NOISE_STANDARDS_LEVEL_2,
    "3类": NOISE_STANDARDS_LEVEL_3,
    "4类": NOISE_STANDARDS_LEVEL_4A, # 默认4类指向4a
    "4a类": NOISE_STANDARDS_LEVEL_4A,
    "4b类": NOISE_STANDARDS_LEVEL_4B
}
