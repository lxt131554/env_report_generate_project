# -*- coding: utf-8 -*-
import os
import pandas as pd
from docx import Document
from utils.excel_tools import convert_excel_to_html
from utils.docx_tools import pre_process_markdown, process_soup_element, set_style, set_footer
from bs4 import BeautifulSoup

def test_workflow():
    print("Testing utility workflow...")
    
    # 1. Prepare Dummy Excel
    data = {
        '设备名称': ['车床', '铣床', '钻床'],
        '型号': ['C6140', 'X6132', 'Z3040'],
        '数量': [10, 5, 2]
    }
    df = pd.DataFrame(data)
    dummy_excel = "test_equipment.xlsx"
    df.to_excel(dummy_excel, index=False)
    print(f"Created {dummy_excel}")

    # 2. Excel -> HTML
    html_content = convert_excel_to_html(dummy_excel, "Test Section")
    print(f"Generated HTML (len={len(html_content)})")
    
    # 3. Create Docx
    doc = Document()
    set_style(doc)
    set_footer(doc)
    
    doc.add_heading("测试报告", 0)
    doc.add_paragraph("以下是设备清单表格：")
    
    # 4. HTML -> Docx
    # Parse HTML
    soup = BeautifulSoup(html_content, 'html.parser')
    # We loop through elements (it should be a table)
    # convert_excel_to_html returns raw string, so we need to parse it or wrap it
    # process_soup_element expects a tag
    
    # If html_content is just the table string, we can wrap it
    soup_full = BeautifulSoup(f"<body>{html_content}</body>", 'html.parser')
    process_soup_element(soup_full.body, doc)
    
    # 5. Markdown Test
    md_text = """
    ##Markdown Section
    This is a **bold** text test.
    
    | Col1 | Col2 |
    | --- | --- |
    | A | B |
    | C | D |
    """
    # Pre-process MD
    clean_md = pre_process_markdown(md_text)
    # Need a simple md -> html -> docx pipeline or just simple text for now
    # docx_tools has pre_process_markdown but essentially we need a markdown parser
    import markdown
    html_from_md = markdown.markdown(clean_md, extensions=['tables'])
    soup_md = BeautifulSoup(f"<body>{html_from_md}</body>", 'html.parser')
    process_soup_element(soup_md.body, doc)

    output_file = "test_report.docx"
    doc.save(output_file)
    print(f"Saved {output_file}")
    
    # Cleanup
    if os.path.exists(dummy_excel):
        os.remove(dummy_excel)

if __name__ == "__main__":
    test_workflow()
