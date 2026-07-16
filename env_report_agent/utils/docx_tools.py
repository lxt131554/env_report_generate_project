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
from docx.enum.section import WD_SECTION

# -------------------------- 辅助函数：清理网格与样式 --------------------------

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

def set_style(doc):
    """设置文档默认样式（宋体+Times New Roman，小四）"""
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'  # 西文
    font.size = Pt(12) # 小四
    # 设置中文字体
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    
    # 全局段落默认设置
    pf = style.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1

def set_heading_font(heading):
    """专门设置标题的字体：西文Times New Roman + 中文宋体 + 黑色"""
    for run in heading.runs:
        run.font.name = 'Times New Roman'
        run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        run.font.color.rgb = RGBColor(0, 0, 0)
        run.font.italic = False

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

def clean_xml_compatible_string(s):
    """
    清洗字符串，移除 XML 不兼容的控制字符，将 LaTeX 公式转换为可读文本
    """
    if not s:
        return ""
    
    # --- LaTeX 公式简化处理 Start ---
    if '\\' in s or '$' in s or '_' in s:
        s = s.replace('$$', '')
        s = s.replace('$', '')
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
        s = re.sub(r'\\xrightarrow\{([^}]+)\}', r' --(\1)--> ', s)
        s = re.sub(r'\\text\{([^}]+)\}', r'\1', s)
        sub_trans = str.maketrans("0123456789+-=()", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎")
        def sub_repl(m): return m.group(1).translate(sub_trans)
        s = re.sub(r'_\{([0-9\+\-\=\(\)]+)\}', sub_repl, s)
        s = re.sub(r'_([0-9])', sub_repl, s)
        sup_trans = str.maketrans("0123456789+-=()", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻₌⁽⁾")
        def sup_repl(m): return m.group(1).translate(sup_trans)
        s = re.sub(r'\^\{([0-9\+\-\=\(\)]+)\}', sup_repl, s)
        s = re.sub(r'\^([0-9])', sup_repl, s)
        s = re.sub(r'\^\{?°\}?', '°', s)
        s = s.replace('\\', '')
    # --- LaTeX 公式简化处理 End ---

    return "".join(c for c in s if (
        (0x20 <= ord(c) <= 0xD7FF) or 
        (c in ('\t', '\n', '\r')) or 
        (0xE000 <= ord(c) <= 0xFFFD) or 
        (0x10000 <= ord(c) <= 0x10FFFF)
    ))

# -------------------------- HTML 表格转 Word --------------------------

def html_table_to_docx(table_soup, doc):
    """
    将HTML表格转换为Word表格
    """
    rows = table_soup.find_all('tr')
    if not rows:
        return
    
    # 1. 解析数据并确定最大列数
    table_data = [] 
    row_heights = [] 
    max_cols = 0
    
    for row in rows:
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
            
            c_style = cell.get('style', '')
            c_width = None
            width_match_pt = re.search(r'width\s*:\s*([\d\.]+)\s*pt', c_style, re.IGNORECASE)
            if width_match_pt:
                 c_width = float(width_match_pt.group(1))
            else:
                 width_match_pct = re.search(r'width\s*:\s*([\d\.]+)\s*%', c_style, re.IGNORECASE)
                 if width_match_pct:
                      pct = float(width_match_pct.group(1))
                      c_width = (pct / 100.0) * 450.0  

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

    # 2. 创建 Word 表格
    word_table = doc.add_table(rows=len(table_data), cols=max_cols)
    word_table.style = 'Table Grid'
    word_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    word_table.autofit = False 
    word_table.allow_autofit = False
    
    has_any_width = any('width' in item and item['width'] for row in table_data for item in row)
    
    if not has_any_width:
        default_col_w = Pt(450 / max_cols)
        for col in word_table.columns:
            col.width = default_col_w
    else:
        extracted_col_widths = [None] * max_cols
        for r_idx, row_items in enumerate(table_data):
            c_ptr = 0
            for item in row_items:
                colspan = item.get('colspan', 1)
                width = item.get('width', None)
                if colspan == 1 and width is not None:
                     if c_ptr < max_cols and extracted_col_widths[c_ptr] is None:
                         extracted_col_widths[c_ptr] = width
                c_ptr += colspan
            if all(w is not None for w in extracted_col_widths):
                break
        
        for i, col_w in enumerate(extracted_col_widths):
            if col_w is not None:
                word_table.columns[i].width = Pt(col_w)

    # 3. 填充数据
    cell_matrix = [[False for _ in range(max_cols)] for _ in range(len(table_data))]
    
    for r_idx, row_items in enumerate(table_data):
        if row_heights[r_idx]:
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
            
            if item['width']:
                width_pt = item['width']
                cell.width = Pt(width_pt)
                tcPr = cell._tc.get_or_add_tcPr()
                tcW = OxmlElement('w:tcW')
                tcW.set(qn('w:w'), str(int(width_pt * 20))) 
                tcW.set(qn('w:type'), 'dxa')
                old_tcW = tcPr.find(qn('w:tcW'))
                if old_tcW is not None:
                    tcPr.remove(old_tcW)
                tcPr.append(tcW)

            tcPr = cell._tc.get_or_add_tcPr()
            tcVAlign = OxmlElement('w:vAlign')
            tcVAlign.set(qn('w:val'), 'center')
            tcPr.append(tcVAlign)

            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER 
                paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
                paragraph.paragraph_format.space_before = Pt(0)
                paragraph.paragraph_format.space_after = Pt(0)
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
            
            # 手动递增的 c_idx 在 loop 中其实不会自动更新外部的 c_idx，但这里我们是按 item 遍历
            # 实际上 item 对应的列号需要累加 colspan
            # 修正逻辑：必须更新 c_idx 以跳过当前 item 占用的列
            # 上面的 while 循环找到了起始列，现在需要跳过 colspan 列
            # 但是 python 的 loop 变量 c_idx 是局部的，我们需要维护一个外部指针或者...
            # 其实 while c_idx 是在找起始点。找到后，处理完当前 item，我们需要增加 c_idx。
            # 但我们在 for item in row_items 循环里... 
            # 让我们简化：每次放完一个 item，c_idx += colspan
            # 这样下一次循环时，c_idx 就指到了下一个位置
            pass # placeholder
            # 修正：
            # 在 loop 结尾增加 c_idx，但因为 while 循环已经处理了“被合并占用”的列，
            # 所以现在的 c_idx 就是当前 item 的起始列。
            # item 填完后，c_idx 应该 + colspan
        
            # 注意：上面的代码有个小 bug 隐患（原代码也是）：for item 循环里 c_idx 是如何推进的？
            # 原代码逻辑：c_idx 只是在 while 里自增。
            # 但 for 循环继续时，c_idx 需要保留值吗？
            # 是的。所以 c_idx 定义在 for 外面。
            # 处理完一个 item 后，c_idx 需要加上 colspan。
            # 我需要在最后加上这一行：
            # c_idx += colspan (在我的合并代码块里似乎漏了这行逻辑，原代码有吗？)
            # 原代码：
            # pass 
            # (Wait, raw code logic review)
            # Lines 301-600 block I read previously:
            # c_idx = 0 defined outside for item loop.
            # Inside loop:
            # while c_idx < max_cols ... c_idx += 1
            # ... process cell ...
            # pass at the end.
            # THERE WAS NO c_idx += colspan IN THE SNIPPET I READ!
            # Wait, let me check the snippet again.
            # Line 405: row_data.append(...) 
            # Line 555-564: rowspan/colspan handling.
            # Line 571: pass
            # There is NO c_idx increment for the item itself! 
            # This means the original code relied on `while c_idx ... cell_matrix...` to skip *occupied* cells.
            # BUT, the *current* item occupies `colspan` cells starting from `c_idx`.
            # So the next item should start at `c_idx + colspan`.
            # If `cell_matrix` is updated correctly (lines 566-567), then `while` loop will skip them.
            # So `c_idx` doesn't need explicit increment of colspan?
            # NO. `c_idx` is the *cursor*. If I don't increment it, the `while` loop checks `cell_matrix[r_idx][c_idx]`.
            # We just marked `cell_matrix` for the current item.
            # So on next iteration, `while` loop will likely increment `c_idx` until it hits a false.
            # BUT for `colspan=1`, `cell_matrix` is set to True (line 569).
            # So next iteration, `while` loop sees True, increments c_idx. Correct. 
            # So the logic is implicity handled by `cell_matrix` marking and `while` loop skipping.
            # OK, I will reproduce it exactly as is.

# -------------------------- Markdown 预处理 --------------------------

def pre_process_markdown(md_content):
    """
    预处理 Markdown 内容，修复表格格式
    """
    lines = md_content.split('\n')
    processed_lines = []
    table_buffer = [] 
    
    def is_potential_table_row(line):
        stripped = line.strip()
        return stripped.startswith('|') and stripped.endswith('|') and stripped.count('|') >= 2

    def flush_buffer(buffer, output_list):
        if not buffer:
            return
        has_separator = False
        separator_idx = -1
        for idx, line in enumerate(buffer):
            stripped = line.strip()
            chars = set(stripped) - {'|', ' ', ':', '-'}
            if not chars and ('-' in stripped or ':' in stripped):
                has_separator = True
                separator_idx = idx
                break

        if has_separator:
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

# -------------------------- Safe Add Paragraph --------------------------
def safe_add_paragraph(doc, text, style_name=None, font_config=None):
    """
    安全添加段落，因缺少样式自动降级为 Normal，并强制设置字体和行距。
    """
    p = None
    try:
        if style_name and style_name in doc.styles:
            p = doc.add_paragraph(text, style=style_name)
        else:
            raise ValueError("Style not found")
    except:
        p = doc.add_paragraph() 
        if style_name == 'List Bullet':
            text = "• " + text
        run = p.add_run(text)
        size = 12
        bold = False
        if font_config:
            size = font_config.get('size', 12)
            bold = font_config.get('bold', False)
        apply_font_style(run, size_pt=size, bold=bold)
        
    if p:
         pf = p.paragraph_format
         pf.space_before = Pt(0)
         pf.space_after = Pt(0)
         pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
         disable_snap_to_grid(p)
         
         if font_config:
             if 'alignment' in font_config:
                 pf.alignment = font_config['alignment']
             if 'indent' in font_config:
                 pf.first_line_indent = font_config['indent']

         for run in p.runs:
             size = 12
             bold = False
             if font_config:
                 size = font_config.get('size', 12)
                 bold = font_config.get('bold', False)
             apply_font_style(run, size_pt=size, bold=bold)
    return p

def safe_add_heading(doc, text, level):
    """安全添加标题"""
    style_name = f'Heading {level}'
    try:
        if style_name in doc.styles:
            h = doc.add_heading(text, level=level)
            set_heading_font(h)
            return h
    except:
        pass
    p = doc.add_paragraph()
    run = p.add_run(text)
    sizes = {1: 22, 2: 16, 3: 15, 4: 14} 
    apply_font_style(run, size_pt=sizes.get(level, 14), bold=True)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return p

def process_soup_element(element, doc):
    """递归处理 BeautifulSoup 元素并写入 Word"""
    if element.name is None:
        return

    if element.name in ['html', 'body', 'div', 'section', 'article', 'main']:
        for child in element.contents:
            process_soup_element(child, doc)
        return

    if element.name in ['h1', 'h2', 'h3', 'h4']:
        level = int(element.name[1])
        text = clean_xml_compatible_string(element.get_text().strip("#").strip())
        
        style = element.get('style', '').lower()
        custom_size = None
        size_match = re.search(r'font-size\s*:\s*([\d\.]+)\s*pt', style)
        if size_match:
             custom_size = float(size_match.group(1))
             
        if custom_size:
            align = None
            if 'text-align:center' in style or 'text-align: center' in style:
                align = WD_ALIGN_PARAGRAPH.CENTER
            font_config = {
                'size': custom_size,
                'bold': True, 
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
            style = element.get('style', '').lower()
            font_config = {}
            size_match = re.search(r'font-size\s*:\s*([\d\.]+)\s*pt', style)
            if size_match:
                font_config['size'] = float(size_match.group(1))
            if 'font-weight: bold' in style or 'font-weight:bold' in style:
                font_config['bold'] = True
            if 'text-align:center' in style or 'text-align: center' in style:
                font_config['alignment'] = WD_ALIGN_PARAGRAPH.CENTER
            
            safe_add_paragraph(doc, text, font_config=font_config)

    elif element.name == 'table':
        html_table_to_docx(element, doc)
        
    elif element.name in ['ul', 'ol']:
        for li in element.find_all('li', recursive=False):
            text = li.get_text().strip()
            text = clean_xml_compatible_string(text)
            safe_add_paragraph(doc, text, style_name='List Bullet')
