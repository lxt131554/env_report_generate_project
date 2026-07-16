from langgraph.graph import StateGraph, END
from agent_core.state import ReportState
from agent_core.nodes.manager_node import manager_node
from agent_core.nodes.engineer_node import engineer_node
from agent_core.nodes.writer_node import writer_node

def create_report_agent_graph():
    """
    构建环评报告生成的 StateGraph
    """
    workflow = StateGraph(ReportState)
    
    # 1. 添加节点
    workflow.add_node("manager", manager_node)
    workflow.add_node("engineer", engineer_node)
    workflow.add_node("writer", writer_node)
    
    # 2. 定义边 (Edges)
    # 入口 -> Manager
    workflow.set_entry_point("manager")
    
    # Manager 决定下一步
    # 这里使用条件边 (Conditional Edges)
    # 暂时简化为：Manager -> Engineer -> Writer -> End
    # 实际项目中，Manager 会根据 State["task_queue"] 动态路由
    
    workflow.add_edge("manager", "engineer")
    workflow.add_edge("engineer", "writer")
    workflow.add_edge("writer", END)
    
    # 3. 编译图
    app = workflow.compile()
    return app
