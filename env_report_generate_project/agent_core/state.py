from typing import TypedDict, Annotated, List, Dict, Any
import operator
from langchain_core.messages import BaseMessage

class ReportState(TypedDict):
    """
    定义环评报告生成过程中的状态 (State)
    这是 Agent 的"短期记忆"，在整个工作流中传递。
    """
    
    # --- 核心数据 ---
    # 项目基础信息与生成内容 (对应之前的 global user_data)
    # 包含用户输入、解析的Excel数据、生成的各章节文本
    project_data: Dict[str, Any]
    
    # 原始文件路径记录 (key: file_type, value: path)
    # 例如: {"equipment_list": "path/to/file.xlsx"}
    file_paths: Dict[str, str]

    # --- 流程控制 ---
    # 任务队列 (Todo List)
    # Agent 会不断从这里取任务执行，如 ["analyze_noise", "write_chapter_4"]
    task_queue: List[str]
    
    # 当前处理的步骤/章节
    current_step: str
    
    # --- 交互历史 ---
    # 对话历史，用于 LLM 理解上下文
    messages: Annotated[List[BaseMessage], operator.add]
    
    # --- 监控 ---
    # 错误日志
    error_logs: List[str]
