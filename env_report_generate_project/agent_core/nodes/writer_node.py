import asyncio
from agent_core.state import ReportState
from agent_core.tools.generation_tools import generate_single_section, save_intermediate_result
from prompts.manufacture_of_automotive_parts_and_accessories_prompts import section_orders

async def writer_node(state: ReportState):
    """
    资深编写节点 (Writer Node)
    职责：
    1. 遍历 prompts 配置中的 section_orders。
    2. 逐章调用 generate_single_section 生成内容。
    3. 保存中间结果。
    4. 将生成内容更新到 State。
    """
    print("--- [Writer] Starting Full Report Generation ---")
    
    project_data = state.get("project_data", {})
    generated_reports = {}
    
    # 获取任务队列，如果为空则生成所有
    # 在这个简单的版本中，我们默认生成所有，除非指定
    # task_queue = state.get("task_queue", [])
    
    # 模拟 Type A 架构的逐章生成
    for section in section_orders:
        print(f"--- [Writer] Generating: {section} ---")
        try:
            # 异步调用生成工具
            content = await generate_single_section(section, project_data)
            
            # 保存中间结果
            save_intermediate_result(section, content)
            
            # 记录到临时字典，最后统一更新 State
            generated_reports[section] = content
            
        except Exception as e:
            print(f"--- [Writer] Error generating {section}: {e}")
            generated_reports[section] = f"Error: {e}"
            
    # 更新 State
    # 将生成的内容合并回 project_data (如果需要) 
    # 或者单独存放在 draft_content 中
    # 为保持兼容性，我们把这些生成的文本也放进 project_data 中吗？
    # 原 hooks 并没有把全文存回 user_data，而是写文件
    # 但为了 Agent 的下游节点 (Reviewer) 能看到，我们应该存起来。
    
    # 假设我们用一个新的 key 'generated_chapters' 存储
    # 但由于我们的 generate_word_report_tool 需要读取 md 文件（Type A）或者从 dict 读
    # 这里我们暂且不需要把长文本塞回 project_data，因为 Type A 是读文件的。
    # 只要文件已经 saved，下游生成 Word 的工具就能工作。
    
    print("--- [Writer] Generation Complete ---")
    return {"project_data": project_data} # 如果只是写文件，state 可以不更新，或者更新状态标记
