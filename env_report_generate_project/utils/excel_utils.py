import pandas as pd
import os
import openpyxl
from openpyxl.utils import range_boundaries

# 将Excel文件转换为HTML表格格式
def convert_excel_to_html(excel_path, section_name, col_widths=None):
    """
    读取Excel文件并转换为符合报告格式的HTML表格。
    使用 openpyxl 以保留单元格合并格式。
    
    Args:
        excel_path (str): Excel文件路径
        section_name (str): 章节名称（用于日志）
        col_widths (list): 列宽列表（单位pt），如 [30, 80, 30]
        
    Returns:
        str: 转换后的HTML代码
    """
    try:
        if not os.path.exists(excel_path):
            return f"错误：文件 {excel_path} 不存在"
            
        # 使用 openpyxl 读取，支持合并单元格
        wb = openpyxl.load_workbook(excel_path, data_only=True)
        ws = wb.active
        
        # 获取合并单元格信息
        merged_ranges = ws.merged_cells.ranges
        
        # 建立合并单元格查找表
        # key: (row, col) (1-based), value: (rowspan, colspan, is_top_left)
        # 如果不是top_left但在此range内，标记为 hidden
        merge_map = {}
        
        for rng in merged_ranges:
            min_col, min_row, max_col, max_row = range_boundaries(rng.coord)
            rowspan = max_row - min_row + 1
            colspan = max_col - min_col + 1
            
            # 记录 top-left
            merge_map[(min_row, min_col)] = {
                "rowspan": rowspan,
                "colspan": colspan,
                "type": "top_left"
            }
            
            # 记录其他被覆盖的单元格
            for r in range(min_row, max_row + 1):
                for c in range(min_col, max_col + 1):
                    if r == min_row and c == min_col:
                        continue
                    merge_map[(r, c)] = {"type": "covered"}

        html_parts = []
        
        # 表格开始
        html_parts.append('<table border="1" style="border-collapse: collapse; width: 424pt;">')
        
        # 遍历行
        # openpyxl max_row 包含所有有数据的行，或者格式化的行
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
             return "<!-- 空表格 -->"
             
        # 单独处理表头（假设第一行是表头）
        # 但 openpyxl iter_rows 把所有都读出来了。
        # 我们按照行号循环
        
        for r_idx, row in enumerate(ws.iter_rows()):
            row_num = r_idx + 1 # 1-based
            
            html_parts.append('  <tr style="border: 1px solid #000;">')
            
            for c_idx, cell in enumerate(row):
                col_num = c_idx + 1 # 1-based
                
                # 检查合并状态
                merge_info = merge_map.get((row_num, col_num))
                
                if merge_info and merge_info["type"] == "covered":
                    continue # 跳过被合并覆盖的单元格
                
                # 属性准备
                rowspan_attr = ""
                colspan_attr = ""
                if merge_info and merge_info["type"] == "top_left":
                    if merge_info["rowspan"] > 1:
                        rowspan_attr = f' rowspan="{merge_info["rowspan"]}"'
                    if merge_info["colspan"] > 1:
                        colspan_attr = f' colspan="{merge_info["colspan"]}"'
                
                # 宽度样式
                if col_widths and c_idx < len(col_widths):
                    w_style = f" width: {col_widths[c_idx]}pt;"
                else:
                    w_style = ""
                
                # 获取值 (cell.value)
                val = cell.value
                val_str = str(val).strip() if val is not None else ""
                
                # 第一行通常加粗居中（表头）
                if r_idx == 0:
                     html_parts.append(f'    <td{rowspan_attr}{colspan_attr} style="border: 1px solid #000;{w_style} text-align: center; font-weight: bold;">{val_str}</td>')
                else:
                    # 简单对齐逻辑
                    align = "center"
                    if len(val_str) > 15 and not val_str.replace(".","").isdigit():
                        align = "left"
                    
                    html_parts.append(f'    <td{rowspan_attr}{colspan_attr} style="border: 1px solid #000;{w_style} text-align: {align};">{val_str}</td>')

            html_parts.append('  </tr>')
            
        html_parts.append('</table>')
        
        return "\n".join(html_parts)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return f"转换HTML失败: {str(e)}"


# 将Excel表格内容读取为二维列表
def table_file_to_list(file_path):
    import openpyxl
    wb = openpyxl.load_workbook(file_path)
    sheet = wb.active
    
    data_list = []
    rows = list(sheet.rows)
    start_row = 0
    
    for row in rows[start_row:]:
        row_data = [cell.value for cell in row]
        data_list.append(row_data)
    
    return data_list

# 将二维列表添加到docx文档中
def add_table_to_docx(doc, table_data, table_title=""):
    from docx import Document
    from docx.shared import Inches

    if not isinstance(table_data, list) or not isinstance(table_data[0], list):
        return False  # No data to add
    
    para = doc.add_paragraph(table_title)  # Add a paragraph before the table
    para.alignment = 1  # Center alignment

    table = doc.add_table(rows=1, cols=len(table_data[0]))
    table.style = 'Table Grid'  # 添加表格边框样式

    hdr_cells = table.rows[0].cells
    for i, header in enumerate(table_data[0]):
        hdr_cells[i].text = str(header)

    for row_data in table_data[1:]:
        row_cells = table.add_row().cells
        for i, cell_data in enumerate(row_data):
            if cell_data is None:
                row_cells[i].text = ""
            else:
                row_cells[i].text = str(cell_data)

    return True