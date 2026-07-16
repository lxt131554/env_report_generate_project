from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.enum.section import WD_ORIENT

class WordReportBuilder:
    def __init__(self, template_path=None):
        # 初始化文档（支持模板导入或新建）
        self.doc = Document(template_path) if template_path else Document()
        # 设置页面格式（A4纸，纵向）
        section = self.doc.sections[0]
        section.page_width = Inches(8.27)
        section.page_height = Inches(11.69)
        section.orientation = WD_ORIENT.PORTRAIT

    def add_title(self, title_text, level=1):
        """添加标题（1-4级）"""
        title = self.doc.add_heading(title_text, level=level)
        title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
        return title

    def add_paragraph(self, content, font_size=12, bold=False):
        """添加正文段落"""
        para = self.doc.add_paragraph()
        run = para.add_run(content)
        run.font.size = Pt(font_size)
        run.bold = bold
        return para

    def add_table(self, data, headers):
        """添加表格（headers为表头，data为二维列表数据）"""
        table = self.doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        # 设置表头
        h_cells = table.rows[0].cells
        for i, header in enumerate(headers):
            h_cells[i].text = header
            h_cells[i].paragraphs[0].alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
        # 填充数据
        for row_data in data:
            row_cells = table.add_row().cells
            for i, cell_data in enumerate(row_data):
                row_cells[i].text = str(cell_data)
        return table

    def save(self, save_path):
        """保存Word文档"""
        self.doc.save(save_path)
        return save_path