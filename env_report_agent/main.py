from langgraph.graph import StateGraph, END
from state import AgentState
from nodes import engineer_node, writer_node, reviewer_node
import os

# 1. 初始化图
workflow = StateGraph(AgentState)

# 2. 添加节点
workflow.add_node("engineer", engineer_node)
workflow.add_node("writer", writer_node)
workflow.add_node("reviewer", reviewer_node)

# 3. 定义边 (Edges) - 确定流向
# 开始 -> 工程师
workflow.set_entry_point("engineer")

# 工程师 -> 撰稿人
workflow.add_edge("engineer", "writer")

# 撰稿人 -> 审核人
workflow.add_edge("writer", "reviewer")

# 4. 定义条件边 (Conditional Edges) - 审核逻辑
def check_review_result(state):
    feedback = state.get('review_feedback', "")
    count = state.get('revision_count', 0)
    
    # 兜底机制：如果改了3次还不过，强制结束，避免死循环
    if count > 3:
        print("!!! 达到最大修改次数，强制结束 !!!")
        return "end"
    
    if "PASS" in feedback:
        return "end"
    else:
        return "rewrite" # 打回重写

workflow.add_conditional_edges(
    "reviewer",
    check_review_result,
    {
        "rewrite": "writer", # 路径：回到 writer
        "end": END           # 路径：结束
    }
)

# 5. 编译图
app = workflow.compile()

# --- 运行测试 ---
if __name__ == "__main__":
    print("启动 env_report_agent...")
    
    # 简单检查 API KEY
    if not os.getenv("API_KEY"):
         print("注意: 未检测到 API_KEY，LLM 调用可能会失败。请在 .env 文件中配置。")

    initial_state = {
        "project_info": {"name": "测试汽车配件厂"},
        "file_paths": ["./data/demo.xlsx"],
        "revision_count": 0
    }

    try:
        # 启动 Agent 系统
        for output in app.stream(initial_state):
            for key, value in output.items():
                print(f"Node '{key}' finished.")
                if key == 'writer':
                     print(f"--> Writer Output (Snippet): {value.get('draft_sections', {}).get('chapter_4', '')[:50]}...")
                if key == 'reviewer':
                     print(f"--> Reviewer Feedback: {value.get('review_feedback', '')}")
                     
    except Exception as e:
        print(f"运行过程中出错: {e}")
