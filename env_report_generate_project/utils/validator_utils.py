# -*- coding: utf-8 -*-
import pandas as pd
import re
from report_standards import AIR_QUALITY_STANDARDS_LEVEL_2, SURFACE_WATER_STANDARDS_LEVEL_3

#此文件的作用是提供各类环境质量验证函数
def extract_number(val):
    """从字符串中提取第一个浮点数"""
    if isinstance(val, (int, float)):
        return float(val)
    if not isinstance(val, str):
        return None
    match = re.search(r"[-+]?\d*\.\d+|\d+", val)
    if match:
        return float(match.group())
    return None

def validate_air_quality(df):
    """
    验证环境空气质量 (3.1.1)
    Columns: ['污染物', '年评价指标', '现状浓度', '标准限值', '占标率（%）', '达标情况']
    优先使用配置文件中的标准进行判断，如果没有配置则尝试读取Excel中的限值列。
    """
    conclusion = ""
    failures = []
    
    for index, row in df.iterrows():
        pollutant = str(row.get("污染物", f"第{index+1}行")).strip()
        status = str(row.get("达标情况", "")).strip()
        
        # 1. 如果 Excel 明确写了不达标 (最高优先级)
        if "不达标" in status or "超标" in status:
            failures.append(pollutant)
            continue
            
        # 2. 如果 Excel 没写达标情况，尝试进行数值验证
        if not status or status == "nan" or status == "达标":
            val_str = row.get("现状浓度", "")
            val = extract_number(val_str)
            
            if val is not None:
                # 2a. 优先查找配置文件中的标准
                config_limit = AIR_QUALITY_STANDARDS_LEVEL_2.get(pollutant)
                
                if config_limit is not None:
                    if val > config_limit:
                        failures.append(pollutant)
                        continue # 已判定超标，跳过后续检查
                
                # 2b. 如果配置文件没找到，备用方案：尝试从Excel列读取标准限值
                if config_limit is None:
                    limit_str = row.get("标准限值", "")
                    limit = extract_number(limit_str)
                    if limit is not None and val > limit:
                        failures.append(pollutant)

    if failures:
        conclusion = f"监测结果显示，{', '.join(failures)} 出现超标现象，区域环境空气质量未完全满足相关标准要求。"
    else:
        conclusion = "根据监测结果，项目所在区域各监测因子浓度均满足相关标准限值要求，区域环境空气质量良好。"
        
    return conclusion

def validate_water_quality(df):
    """
    验证水环境质量 (3.1.2)
    Columns: ['监测结果（202X年）', '标准限值', '达标情况']
    优先使用配置文件中的标准进行判断。
    """
    conclusion = ""
    failures = []
    
    for index, row in df.iterrows():
        item = str(row.get("检测项目", f"第{index+1}项")).strip()
        status = str(row.get("达标情况", "")).strip()
        
        # 1. Excel 明确标注不达标
        if "不达标" in status or "超标" in status:
            failures.append(item)
            continue

        # 2. 数值验证
        if not status or status == "nan" or status == "达标":
            val_strs = str(row.get("监测结果（202X年）", "")).split("、") # 处理可能有多个值的情况 "6.9、6.9"
            
            # 获取配置标准
            config_std = SURFACE_WATER_STANDARDS_LEVEL_3.get(item)
            
            if config_std:
                for v_str in val_strs:
                    val = extract_number(v_str)
                    if val is None: continue
                    
                    # 检查最大值限制
                    if "max" in config_std and config_std["max"] is not None:
                        if val > config_std["max"]:
                            failures.append(item)
                            break
                    
                    # 检查最小值限制
                    if "min" in config_std and config_std["min"] is not None:
                        if val < config_std["min"]:
                            failures.append(item)
                            break

    # 去重
    failures = list(set(failures))
    
    if failures:
        conclusion = f"监测结果显示，{', '.join(failures)} 出现超标情况，纳污水体水质未完全满足相关标准要求。"
    else:
        conclusion = "根据监测结果，纳污水体各监测因子浓度均满足相关标准限值要求，水环境质量现状良好。"
        
    return conclusion

def validate_generic(df, col_name="达标情况"):
    """通用验证逻辑"""
    failures = []
    if col_name in df.columns:
        for index, row in df.iterrows():
            item = row.get(df.columns[0], f"第{index+1}项") # 假设第一列是名称,根据第一列的内容依次判断后续
            status = str(row.get(col_name, "")).strip()
            if "不达标" in status or "超标" in status:
                failures.append(str(item))
    
    if failures:
        return f"部分指标({', '.join(failures)})存在超标情况。"
    return "各项指标均满足标准要求。"
