import os
import re
import markdown
from bs4 import BeautifulSoup
from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.oxml.ns import qn
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT, WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from prompts.manufacture_of_automotive_parts_and_accessories_prompts import section_orders, prompts

from docx.enum.section import WD_SECTION

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_DIR = os.path.join(PROJECT_ROOT, "results")

# -------------------------- 辅助函数：清理网格 --------------------------
def remove_doc_grid(section):
    """
    移除 Section 的文档网格 (docGrid) 设置。
    这能解决文档被'撑大'的问题，使其恢复默认的行距行为。
    """
    sectPr = section._sectPr
    if sectPr is None:
        return
    docGrid = sectPr.find(qn('w:docGrid'))
    if docGrid is not None:
        sectPr.remove(docGrid)

# -------------------------- 辅助函数：页码 --------------------------
def add_page_number(run):
    """向 Run 中添加当前页码域代码"""
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')

    instrText = OxmlElement('w:instrText')
    instrText.set(qn('xml:space'), 'preserve')
    instrText.text = "PAGE"

    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'end')

    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)

def set_footer(doc):
    """设置页脚（居中页码）"""
    section = doc.sections[0]
    footer = section.footer
    paragraph = footer.paragraphs[0]
    paragraph.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    run = paragraph.add_run()
    add_page_number(run)
    # 设置页脚字体
    run.font.name = 'Times New Roman'
    run.font.size = Pt(10.5)

# -------------------------- 样式设置 --------------------------
def set_style(doc):
    """设置文档默认样式（宋体+Times New Roman，小四）"""
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'  # 西文
    font.size = Pt(12) # 小四
    # 设置中文字体
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    
    # 全局段落默认设置（不仅影响正文，可能影响继承Normal的样式）
    # 但为了保险，我们在 add_paragraph 时再显式设置缩进
    pf = style.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1

def set_heading_font(heading):
    """专门设置标题的字体：西文Times New Roman + 中文宋体 + 黑色"""
    for run in heading.runs:
        # 西文字体（避免默认MS Gothic）
        run.font.name = 'Times New Roman'
        # 强制指定中文字体为宋体
        run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        # 确保颜色为黑色
        run.font.color.rgb = RGBColor(0, 0, 0)
        # 强制取消斜体（修复部分默认样式带斜体的问题）
        run.font.italic = False

def clean_xml_compatible_string(s):
    """
    清洗字符串，移除 XML 不兼容的控制字符，将 LaTeX 公式转换为可读文本
    """
    if not s:
        return ""
    
    # --- LaTeX 公式简化处理 Start ---
    # 仅当检测到典型的 LaTeX 标记时才进行处理
    if '\\' in s or '$' in s or '_' in s:
        # 移除块级标记 $$
        s = s.replace('$$', '')
        s = s.replace('$', '')  # 移除行内标记

        # 1. 常用特殊符号映射
        latex_map = {
            r'\rightarrow': '→', r'\leftarrow': '←', r'\leftrightarrow': '↔', r'\Rightarrow': '⇒',
            r'\times': '×', r'\div': '÷', r'\pm': '±', r'\circ': '°',
            r'\leq': '≤', r'\geq': '≥', r'\neq': '≠', r'\approx': '≈',
            r'\infty': '∞', r'\angle': '∠',
            r'\alpha': 'α', r'\beta': 'β', r'\gamma': 'γ', r'\delta': 'δ', r'\Delta': 'Δ',
            r'\pi': 'π', r'\sigma': 'σ', r'\mu': 'μ', r'\Omega': 'Ω'
        }
        for k, v in latex_map.items():
            s = s.replace(k, v)

        # 2. 处理长箭头 \xrightarrow{condition} -> --(condition)-->
        s = re.sub(r'\\xrightarrow\{([^}]+)\}', r' --(\1)--> ', s)

        # 3. 处理 \text{...}
        s = re.sub(r'\\text\{([^}]+)\}', r'\1', s)

        # 4. 处理下标 (如 H_2, CO_2) -> Unicode Subscript
        sub_trans = str.maketrans("0123456789+-=()", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎")
        def sub_repl(m): return m.group(1).translate(sub_trans)
        # _{12}
        s = re.sub(r'_\{([0-9\+\-\=\(\)]+)\}', sub_repl, s)
        # _1 (单字符)
        s = re.sub(r'_([0-9])', sub_repl, s)

        # 5. 处理上标 (如 ^2, ^{-1}) -> Unicode Superscript
        sup_trans = str.maketrans("0123456789+-=()", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻₌⁽⁾")
        def sup_repl(m): return m.group(1).translate(sup_trans)
        # ^{12}
        s = re.sub(r'\^\{([0-9\+\-\=\(\)]+)\}', sup_repl, s)
        # ^1
        s = re.sub(r'\^([0-9])', sup_repl, s)

        # 6. 处理摄氏度等残留 (如 ^{°}C 或 ^°C)
        s = re.sub(r'\^\{?°\}?', '°', s)

        # 7. 清理剩余的反斜杠 (保留换行符如果是文本结构需要的话，但这里是单行清洗，移除最好)
        s = s.replace('\\', '')
    # --- LaTeX 公式简化处理 End ---

    # 8. 移除 XML 不兼容字符 (控制字符)
    return "".join(c for c in s if (
        (0x20 <= ord(c) <= 0xD7FF) or 
        (c in ('\t', '\n', '\r')) or 
        (0xE000 <= ord(c) <= 0xFFFD) or 
        (0x10000 <= ord(c) <= 0x10FFFF)
    ))

def disable_snap_to_grid(paragraph):
    """
    禁用段落的'对齐到文档网格'属性。
    这是解决中文字体行距莫名变大的关键（尤其是当文档网格设置较大时）。
    """
    if paragraph._p is None: 
        return
    pPr = paragraph._p.get_or_add_pPr()
    # 查找是否已有设置
    snapToGrid = pPr.find(qn('w:snapToGrid'))
    if snapToGrid is None:
        snapToGrid = OxmlElement('w:snapToGrid')
        pPr.append(snapToGrid)
    
    # 强制设为 0 (off)
    snapToGrid.set(qn('w:val'), '0')

def apply_font_style(run, size_pt=12, bold=False):
    """
    强制设置 Run 的字体为 Times New Roman + 宋体
    默认字号 12pt (小四)
    """
    run.font.name = 'Times New Roman'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = RGBColor(0, 0, 0) # 黑色
    run.font.italic = False # 强制取消斜体

# -------------------------- 表格处理（支持合并、宽高、垂直居中） --------------------------
def html_table_to_docx(table_soup, doc):
    """
    将HTML表格转换为Word表格
    增强功能：
    1. 解析并应用行高 (tr style height)
    2. 解析并应用单元格宽度 (td style width)
    3. 设置单元格垂直居中
    4. 显式设置 w:tcW XML防止表格塌缩
    """
    rows = table_soup.find_all('tr')
    if not rows:
        return
    
    # 1. 解析数据并确定最大列数
    table_data = [] 
    row_heights = [] # 存储每行高度
    
    max_cols = 0
    
    for row in rows:
        # 尝试提取行高
        style = row.get('style', '')
        height_match = re.search(r'height\s*:\s*([\d\.]+)\s*pt', style, re.IGNORECASE)
        r_height = float(height_match.group(1)) if height_match else None
        row_heights.append(r_height)

        row_data = []
        cells = row.find_all(['td', 'th'])
        current_row_cols = 0 
        for cell in cells:
            colspan = int(cell.get('colspan', 1))
            rowspan = int(cell.get('rowspan', 1))
            text = clean_xml_compatible_string(cell.get_text().strip())
            
            # 尝试提取单元格宽度
            c_style = cell.get('style', '')
            c_width = None
            
            # 1. 优先匹配 pt (如 width: 30pt)
            width_match_pt = re.search(r'width\s*:\s*([\d\.]+)\s*pt', c_style, re.IGNORECASE)
            if width_match_pt:
                 c_width = float(width_match_pt.group(1))
            else:
                 # 2. 匹配 % (如 width: 15%)，基准按 A4 页宽 450pt 计算
                 width_match_pct = re.search(r'width\s*:\s*([\d\.]+)\s*%', c_style, re.IGNORECASE)
                 if width_match_pct:
                      pct = float(width_match_pct.group(1))
                      c_width = (pct / 100.0) * 450.0  # 估算总宽

            row_data.append({
                'text': text, 
                'rowspan': rowspan, 
                'colspan': colspan,
                'width': c_width
            })
            current_row_cols += colspan
        max_cols = max(max_cols, current_row_cols)
        table_data.append(row_data)

    if max_cols == 0:
        return

    # 2. 创建 Word 表格（全网格）
    word_table = doc.add_table(rows=len(table_data), cols=max_cols)
    word_table.style = 'Table Grid'
    word_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    word_table.autofit = False # 关闭自动调整以支持固定宽高
    word_table.allow_autofit = False
    
    # 防止表格因 autofit=False 且无列宽而塌缩
    # 策略更新：仅当表格中没有任何宽度定义时，才进行强制平均分配
    # 如果用户定义了 width (无论是 pt 还是 %)，则优先尊重用户设置
    
    has_any_width = any('width' in item and item['width'] for row in table_data for item in row)
    
    if not has_any_width:
        # 无任何宽度定义，执行兜底策略：平均分配
        default_col_w = Pt(450 / max_cols)
        for col in word_table.columns:
            col.width = default_col_w
    else:
        # 核心逻辑更新：尝试从数据中提取每列的具体宽度并应用到 Table Grid
        # 这一步非常关键，否则 Word 可能会忽略单元格级别的宽度设置
        extracted_col_widths = [None] * max_cols
        
        # 简单遍历第一行（通常表头定义宽度），如果不够准确可以扩展到更多行
        # 注意：这里仅仅是一个简单的列宽推断，不支持复杂的 colspan 跨列宽度拆分
        for r_idx, row_items in enumerate(table_data):
            c_ptr = 0
            for item in row_items:
                colspan = item.get('colspan', 1)
                width = item.get('width', None)
                
                # 仅当 colspan=1 且有宽度时，我们才认为这是该列的确定宽度
                if colspan == 1 and width is not None:
                     if c_ptr < max_cols and extracted_col_widths[c_ptr] is None:
                         extracted_col_widths[c_ptr] = width
                
                c_ptr += colspan
            
            # 如果所有列都找到了宽度，就停止遍历
            if all(w is not None for w in extracted_col_widths):
                break
        
        # 应用提取到的列宽
        for i, col_w in enumerate(extracted_col_widths):
            if col_w is not None:
                word_table.columns[i].width = Pt(col_w)


    # 3. 填充数据并处理合并
    cell_matrix = [[False for _ in range(max_cols)] for _ in range(len(table_data))]
    
    for r_idx, row_items in enumerate(table_data):
        # 应用行高
        if row_heights[r_idx]:
            # 用户要求稍微缩小表格间距，这里将解析到的行高乘以 0.9
            word_table.rows[r_idx].height = Pt(row_heights[r_idx] * 0.9)
            word_table.rows[r_idx].height_rule = WD_ROW_HEIGHT_RULE.EXACTLY

        c_idx = 0 
        for item in row_items:
            while c_idx < max_cols and cell_matrix[r_idx][c_idx]:
                c_idx += 1
            
            if c_idx >= max_cols:
                break
            
            cell = word_table.cell(r_idx, c_idx)
            cell.text = item['text']
            
            # 应用宽度 (核心修复：同时设置 docx 属性和 XML 底层属性)
            if item['width']:
                width_pt = item['width']
                cell.width = Pt(width_pt)
                
                # XML Black Magic: 强制设置 w:tcW
                tcPr = cell._tc.get_or_add_tcPr()
                tcW = OxmlElement('w:tcW')
                tcW.set(qn('w:w'), str(int(width_pt * 20))) # dxa (1/20 pt)
                tcW.set(qn('w:type'), 'dxa')
                # 移除旧的宽定义（如果有）
                old_tcW = tcPr.find(qn('w:tcW'))
                if old_tcW is not None:
                    tcPr.remove(old_tcW)
                tcPr.append(tcW)

            # 垂直居中 (XML黑魔法)
            tcPr = cell._tc.get_or_add_tcPr()
            tcVAlign = OxmlElement('w:vAlign')
            tcVAlign.set(qn('w:val'), 'center')
            tcPr.append(tcVAlign)

            # 设置字体
            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER 
                # 强制单倍行距，防止表格被撑大
                paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
                paragraph.paragraph_format.space_before = Pt(0)
                paragraph.paragraph_format.space_after = Pt(0)
                
                # 禁用网格对齐
                disable_snap_to_grid(paragraph)
                
                for run in paragraph.runs:
                    run.font.name = 'Times New Roman'
                    run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
                    run.font.size = Pt(10.5) 

            rowspan = item['rowspan']
            colspan = item['colspan']
            
            if rowspan > 1 or colspan > 1:
                end_row = min(r_idx + rowspan - 1, len(table_data) - 1)
                end_col = min(c_idx + colspan - 1, max_cols - 1)
                
                other_cell = word_table.cell(end_row, end_col)
                cell.merge(other_cell)
                
                for i in range(r_idx, end_row + 1):
                    for j in range(c_idx, end_col + 1):
                        cell_matrix[i][j] = True
            else:
                cell_matrix[r_idx][c_idx] = True
            
            # 这里的pass只是站位，实际逻辑由 c_idx 自增完成
            pass


# -------------------------- Markdown 预处理 --------------------------
def pre_process_markdown(md_content):
    """
    预处理 Markdown 内容，专门修复损坏的表格格式，使其能被正确解析为 Word 表格。
    Fixes logic:
    1. Removes table row indentation.
    2. Fixes non-standard delimiters.
    3. Ensures empty lines around tables.
    4. Fills empty header cells.
    """
    lines = md_content.split('\n')
    processed_lines = []
    
    # Temporary buffer for potential table rows
    table_buffer = [] 
    
    def is_potential_table_row(line):
        stripped = line.strip()
        # Must start and end with | and contain internal |
        return stripped.startswith('|') and stripped.endswith('|') and stripped.count('|') >= 2

    def flush_buffer(buffer, output_list):
        if not buffer:
            return
            
        # Check if buffer forms a valid table
        has_separator = False
        separator_idx = -1
        
        for idx, line in enumerate(buffer):
            stripped = line.strip()
            # Allow standard separators (- and |) or odd ones (only : and |)
            chars = set(stripped) - {'|', ' ', ':', '-'}
            
            if not chars and '-' in stripped:
                has_separator = True
                separator_idx = idx
                break
            elif not chars and ':' in stripped: 
                has_separator = True
                separator_idx = idx
                break

        if has_separator:
            # Table logic fix
            if output_list and output_list[-1].strip() != "":
                output_list.append("")
            
            if separator_idx == 0:
                stripped_sep = buffer[0].strip()
                cols = stripped_sep.count('|') - 1
                empty_header = '|' + '|'.join(['   '] * cols) + '|'
                buffer.insert(0, empty_header)
                separator_idx = 1
            
            for idx, line in enumerate(buffer):
                stripped = line.strip()
                
                if idx == separator_idx: 
                    if '-' not in stripped:
                        cols = stripped.count('|') - 1
                        stripped = '|' + '|'.join([':---:'] * cols) + '|'
                
                elif idx == separator_idx - 1:
                    parts = stripped.split('|')
                    new_parts = []
                    for i, p in enumerate(parts):
                        if i == 0 or i == len(parts) - 1:
                            new_parts.append(p)
                        elif not p.strip():
                            new_parts.append("   ")
                        else:
                            new_parts.append(p)
                    stripped = '|'.join(new_parts)

                output_list.append(stripped)
            
            output_list.append("")
        else:
            output_list.extend(buffer)

    for line in lines:
        if is_potential_table_row(line):
            table_buffer.append(line)
        else:
            flush_buffer(table_buffer, processed_lines)
            table_buffer = []
            processed_lines.append(line)
    
    flush_buffer(table_buffer, processed_lines)
            
    return '\n'.join(processed_lines)

# -------------------------- Markdown 转 Word 核心 --------------------------
def safe_add_paragraph(doc, text, style_name=None, font_config=None):
    """
    安全添加段落，因缺少样式自动降级为 Normal，并强制设置字体和行距。
    Args:
        font_config: 字典，包含 'size', 'bold', 'alignment', 'font_family', 'indent'
    """
    p = None
    try:
        if style_name and style_name in doc.styles:
            p = doc.add_paragraph(text, style=style_name)
        else:
            raise ValueError("Style not found")
    except:
        # 降级处理
        p = doc.add_paragraph() # 不带内容，手动添加 run
        if style_name == 'List Bullet':
            text = "• " + text
        # 对 run 进行格式化
        run = p.add_run(text)
        
        # 默认配置
        size = 12
        bold = False
        if font_config:
            size = font_config.get('size', 12)
            bold = font_config.get('bold', False)
            
        apply_font_style(run, size_pt=size, bold=bold)
        
    # 即使是成功使用了 Style，依然强制检查 runs 的字体（以防 Style 本身不是宋体）
    if p:
         # 强制修正段落间距和行距 (核心修复：解决文档“被撑大”的问题)
         pf = p.paragraph_format
         pf.space_before = Pt(0)
         pf.space_after = Pt(0)
         pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
         
         # 禁用网格对齐 (Critical Fix for "Line Spacing too big")
         disable_snap_to_grid(p)
         
         # 应用段落级配置
         if font_config:
             if 'alignment' in font_config:
                 pf.alignment = font_config['alignment']
             if 'indent' in font_config:
                 pf.first_line_indent = font_config['indent']

         # 如果段落已通过 Style 创建并有内容，通常有一个 run
         # 但为了保险，我们遍历所有 runs 设置字体
         for run in p.runs:
             size = 12
             bold = False
             if font_config:
                 size = font_config.get('size', 12)
                 bold = font_config.get('bold', False)
             apply_font_style(run, size_pt=size, bold=bold)

    return p

def safe_add_heading(doc, text, level):
    """安全添加标题，若 Heading X 不存在则手动设置格式"""
    style_name = f'Heading {level}'
    p = None
    
    try:
        if style_name in doc.styles:
            h = doc.add_heading(text, level=level)
            set_heading_font(h)
            return h
    except:
        pass
        
    # 降级：使用 Normal + 手动加粗 + 字号
    p = doc.add_paragraph()
    run = p.add_run(text)
    
    # 简单字号表
    sizes = {1: 22, 2: 16, 3: 15, 4: 14} # 对应 二号, 三号, 小三, 四号
    apply_font_style(run, size_pt=sizes.get(level, 14), bold=True)
    
    # 尽量居左
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return p

def process_soup_element(element, doc):
    """递归处理 BeautifulSoup 元素并写入 Word"""
    if element.name is None:
        return

    # 容器标签：递归处理子元素
    if element.name in ['html', 'body', 'div', 'section', 'article', 'main']:
        for child in element.contents:
            process_soup_element(child, doc)
        return

    if element.name in ['h1', 'h2', 'h3', 'h4']:
        level = int(element.name[1])
        text = clean_xml_compatible_string(element.get_text().strip("#").strip())
        
        # 解析 Style 属性以获取可能的大小覆盖
        style = element.get('style', '').lower()
        custom_size = None
        size_match = re.search(r'font-size\s*:\s*([\d\.]+)\s*pt', style)
        if size_match:
             custom_size = float(size_match.group(1))
             
        # 直接使用 safe_add_paragraph 替代 safe_add_heading 以获得更好控制？
        # 或者修改 safe_add_heading。为了简单起见，如果检测到 font-size，我们使用 paragraph 模拟 heading
        if custom_size:
            # 模拟 Heading: Bold + Centered (if specified) + Custom Size
            # 检查居中
            align = None
            if 'text-align:center' in style or 'text-align: center' in style:
                align = WD_ALIGN_PARAGRAPH.CENTER
            
            font_config = {
                'size': custom_size,
                'bold': True, # Headings usually bold
                'alignment': align
            }
            safe_add_paragraph(doc, text, font_config=font_config)
        else:
            safe_add_heading(doc, text, level)
        
    elif element.name == 'p':
        text = element.get_text().strip()
        if text:
            text = text.replace('\r', '')
            text = clean_xml_compatible_string(text)
            
            # 提取 CSS 样式
            style = element.get('style', '').lower()
            font_config = {}
            
            # 解析字体大小
            size_match = re.search(r'font-size\s*:\s*([\d\.]+)\s*pt', style)
            if size_match:
                font_config['size'] = float(size_match.group(1))
            
            # 解析粗体
            # 简单检查 font-weight 或 span style... 
            # 注意：p 标签内的 span 样式在这里会被 get_text() 丢弃，但如果 p 本身有样式则生效
            # 既然我们的模板是在 p 上加的 style，这里可以解析
            
            # 检查对齐
            if 'text-align:center' in style or 'text-align: center' in style:
                font_config['alignment'] = WD_ALIGN_PARAGRAPH.CENTER
                font_config['indent'] = Pt(0)
            elif 'text-align:right' in style or 'text-align: right' in style:
                font_config['alignment'] = WD_ALIGN_PARAGRAPH.RIGHT
                font_config['indent'] = Pt(0)
            else:
                # 默认缩进
                is_list_item = re.match(r'^[0-9]+[、.]', text) or \
                               re.match(r'^（[一二三四五六七八九十0-9]+）', text)
                if is_list_item:
                    font_config['indent'] = Pt(0)
                else:
                    font_config['indent'] = Pt(24)
                    font_config['alignment'] = WD_ALIGN_PARAGRAPH.LEFT
            
            # 使用 safe_add_paragraph 统一处理字体
            safe_add_paragraph(doc, text, font_config=font_config)

    elif element.name == 'ul':
        for li in element.find_all('li', recursive=False):
            safe_add_paragraph(doc, clean_xml_compatible_string(li.get_text().strip()), style_name='List Bullet')

    elif element.name == 'ol':
        for li in element.find_all('li', recursive=False):
            safe_add_paragraph(doc, clean_xml_compatible_string(li.get_text().strip()), style_name='List Number')

    elif element.name == 'table':
        html_table_to_docx(element, doc)
        doc.add_paragraph()

    elif hasattr(element, 'strip') and element.strip and callable(element.strip):
        text = element.strip()
        if text:
            p = safe_add_paragraph(doc, clean_xml_compatible_string(text))
            p.paragraph_format.first_line_indent = Pt(24)
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

def markdown_to_docx(md_content, doc):
    """将Markdown内容解析并写入Word文档"""
    # 预处理：修复表格格式
    md_content = pre_process_markdown(md_content)

    # 转 HTML
    html_content = markdown.markdown(md_content, extensions=['tables', 'fenced_code'])
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # 递归处理
    for child in soup.contents:
        process_soup_element(child, doc)

# -------------------------- 主入口 --------------------------
def generate_word_report_tool(user_data, output_filename):
    """
    生成完整Word报告的主要函数
    Args:
        user_data: 字典，包含用户输入数据
        output_filename: 输出文件名
    """
    doc = Document()
    set_style(doc)
    set_footer(doc) # 添加页码
    
    # 文档大标题
    title = doc.add_heading('建设项目环境影响报告表', 0)
    title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    set_heading_font(title)
    
    doc.add_page_break()
    
    generated_log = []

    for idx, section_name in enumerate(section_orders, 1):
        md_path = os.path.join(RESULTS_DIR, f"{section_name}.md")
        
        # 1. 处理分页
        config = prompts.get(section_name, {})
        if config.get("new_page", False) and idx > 1:
            doc.add_page_break()
        else:
            if idx > 1:
                doc.add_paragraph()

        # 2. 读取并转换内容
        if os.path.exists(md_path):
            try:
                with open(md_path, 'r', encoding='utf-8') as f:
                    md_content = f.read()
                
                # 处理 Markdown 转换
                markdown_to_docx(md_content, doc)
                generated_log.append(f"✅ {section_name}")
            except Exception as e:
                import traceback
                traceback.print_exc()
                doc.add_paragraph(f"[生成错误: {section_name}] {str(e)}")
                generated_log.append(f"❌ {section_name} (出错)")
        else:
            generated_log.append(f"⚠️ {section_name} (未找到)")
            
    # 保存
    output_path = os.path.join(PROJECT_ROOT, output_filename)
    
    try:
        doc.save(output_path)
        return output_path
    except PermissionError:
         raise PermissionError("文件保存失败：目标文件可能已被打开或占用，请关闭 Word 文档后重试。")
