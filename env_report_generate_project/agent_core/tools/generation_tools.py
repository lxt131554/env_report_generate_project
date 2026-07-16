import os
import re
import asyncio
from typing import Dict, Any, List
from langchain_core.tools import tool

from config import TEMPLATE_DIR
from utils.llm_utils import call_llm
from utils.rag_utils import milvus_search
from prompts.manufacture_of_automotive_parts_and_accessories_prompts import prompts, section_orders

# 辅助函数：占位符替换
def replace_placeholders(text: str, data_dict: Dict[str, Any]) -> str:
    """替换文本中的占位符 {key} 为 data_dict[key] 的值"""
    if not text:
        return ""
    
    # 简单的字符串替换
    # 注意：更健壮的方式是使用 format_map 但需处理缺失 key 的异常
    for key, value in data_dict.items():
        placeholder = "{" + key + "}"
        if value is None:
            value = ""
        text = text.replace(placeholder, str(value))
    return text

def clean_unreplaced_placeholders(text: str) -> str:
    """将剩余未替换的 {key} 标记为 【未填写:key】"""
    return re.sub(r'\{([^{}]+)\}', r'【未填写:\1】', text)

async def generate_single_section(section_name: str, project_data: Dict[str, Any]) -> str:
    """
    生成单个章节的核心逻辑
    """
    if section_name not in prompts:
        return f"错误：未找到章节配置 {section_name}"
        
    config = prompts[section_name]
    template_content = config["prompt"]
    
    generated_content = ""
    
    # 策略 1: Half-Auto (直接替换)
    if config["type"] == "half-auto":
        # 1. 替换
        final_content = replace_placeholders(template_content, project_data)
        # 2. 清理
        generated_content = clean_unreplaced_placeholders(final_content)
        
    # 策略 2: RAG-LLM (检索 + 生成)
    elif config["type"] == "rag-llm":
        # 1. 查询数据库
        all_rag_results = []
        if "query" in config:
            for q in config["query"]:
                # 替换 Query 中的变量
                query_text = replace_placeholders(q["query"], project_data)
                query_text = re.sub(r'\{([^{}]+)\}', '', query_text) # 清理残余
                
                info_type = q.get("info_type")
                
                # 执行向量搜索
                rag_result = await milvus_search(
                    config["db"], 
                    query=query_text, 
                    info_type=info_type,
                    limit=5
                )
                if isinstance(rag_result, list):
                     all_rag_results.extend(rag_result)
                else:
                     all_rag_results.append(str(rag_result))
        
        rag_context = "\n".join(all_rag_results)
        
        # 2. 准备 Prompt
        filled_prompt = replace_placeholders(template_content, project_data)
        final_prompt = f"{filled_prompt}\n\n【参考法规标准资料】:\n{rag_context}"
        
        # 3. 清理 Prompt 中的残余占位符以免 LLM 报错
        final_prompt = clean_unreplaced_placeholders(final_prompt)
        
        # 4. 调用 LLM
        generated_content = await call_llm(final_prompt)
        
    # 策略 3: Fixed (固定文本)
    elif config["type"] == "fixed":
        generated_content = template_content
        
    else:
        generated_content = f"该章节类型 {config['type']} 暂未实现自动生成"

    return generated_content

def save_intermediate_result(section_name: str, content: str):
    """保存中间结果文件 (保留原有习惯)"""
    try:
        # 假设项目运行在根目录
        project_root = os.getcwd() 
        results_dir = os.path.join(project_root, "results")
        os.makedirs(results_dir, exist_ok=True)
        
        # 处理文件名非法字符
        safe_name = re.sub(r'[\\/*?:"<>|]', "", section_name)
        file_path = os.path.join(results_dir, f"{safe_name}.md")
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"[Generate] Saved {section_name} to {file_path}")
    except Exception as e:
        print(f"[Generate] Error saving {section_name}: {e}")

