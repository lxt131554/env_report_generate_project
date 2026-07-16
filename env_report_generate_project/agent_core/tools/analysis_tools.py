from langchain_core.tools import tool
import pandas as pd
from typing import Optional
from utils.logic_analysis_utils import (
    analyze_waste_gas_logic,
    analyze_noise_logic,
    analyze_solid_waste_logic
)

# ----------------- 数据处理工具封装 -----------------

@tool
def analyze_waste_gas_tool(file_path: str) -> str:
    """
    读取指定路径的 Excel 设备清单文件，分析废气产生环节。
    
    Args:
        file_path: 设备清单 Excel 文件的绝对路径。
    """
    try:
        df = pd.read_excel(file_path)
        return analyze_waste_gas_logic(df)
    except Exception as e:
        return f"Error analyzing waste gas: {str(e)}"

@tool
def analyze_noise_tool(file_path: str) -> str:
    """
    读取指定路径的 Excel 设备清单文件，分析噪声源强。
    """
    try:
        df = pd.read_excel(file_path)
        return analyze_noise_logic(df)
    except Exception as e:
        return f"Error analyzing noise: {str(e)}"

@tool
def analyze_solid_waste_tool(equipment_file_path: str, material_file_path: Optional[str] = None) -> str:
    """
    读取设备和材料清单，分析固废产生情况。
    """
    try:
        df_eq = pd.read_excel(equipment_file_path) if equipment_file_path else None
        df_mat = pd.read_excel(material_file_path) if material_file_path else None
        return analyze_solid_waste_logic(df_eq, df_mat)
    except Exception as e:
        return f"Error analyzing solid waste: {str(e)}"

@tool
def process_equipment_list_tool(file_path: str) -> str:
    """
    读取设备清单 Excel，生成 Markdown 格式的表格。
    """
    try:
        df = pd.read_excel(file_path)
        # 简单的数据清洗: 移除空行，填充 NaN
        df = df.dropna(how='all').fillna("")
        # 转换为 Markdown
        return df.to_markdown(index=False)
    except Exception as e:
        return f"Error processing equipment list: {str(e)}"

@tool
def process_material_list_tool(file_path: str) -> str:
    """
    读取原辅材料清单 Excel，生成 Markdown 格式的表格。
    """
    try:
        df = pd.read_excel(file_path)
        df = df.dropna(how='all').fillna("")
        return df.to_markdown(index=False)
    except Exception as e:
        return f"Error processing material list: {str(e)}"
