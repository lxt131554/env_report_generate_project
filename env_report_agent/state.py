from typing import TypedDict, List, Annotated
import operator

class AgentState(TypedDict):
    # 1. 用户输入的基础信息
    project_info: dict  # {"name": "XX项目", "industry": "汽车零部件", "type": "新建"}
    
    # 2. 原始文件路径
    file_paths: List[str] # ["./data/设备清单.xlsx", "./data/监测数据.xlsx"]
    
    # 3. Engineer 处理后的结构化数据 (供 Writer 使用)
    structured_data: dict # {"equipment": [...], "pollutants": [...], "compliance": True}
    
    # 3.1 生成的 HTML 表格 (用于后续插入 Word)
    html_tables: dict # {"table_equipment": "<table>...</table>"}

    # 4. RAG 检索到的法规上下文
    legal_context: str
    
    # 5. Writer 生成的章节草稿
    draft_sections: dict # {"chapter_2": "...", "chapter_4": "..."}
    
    # 6. Reviewer 的反馈
    review_feedback: str
    
    # 7. 循环计数器 (防止死循环)
    revision_count: int
    
    # 8. 消息历史 (用于调试)
    messages: Annotated[List[str], operator.add]
