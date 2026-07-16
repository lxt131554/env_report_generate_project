import os
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai.chat_models import ChatOpenAI
from config import TIMEOUT

# 加载环境变量
load_dotenv()
API_KEY = os.getenv("API_KEY")
API_BASE = os.getenv("API_BASE")
MODEL_NAME = os.getenv("LLM_MODEL")



async def call_llm(prompt, temperature=0.3):
    """调用大模型生成内容"""
    try:
       # 初始化LLM
       llm = ChatOpenAI(
            model_name=MODEL_NAME,
            temperature=temperature,
            base_url=API_BASE,
            api_key=API_KEY,
            timeout=TIMEOUT
        )
       query_prompt = ChatPromptTemplate.from_template(prompt)
       output_parser = StrOutputParser()
       process_chain = (
              query_prompt
            | llm
            | output_parser
        )
       return await process_chain.ainvoke(input={})
    except Exception as e:
        return f"LLM调用失败: {str(e)}"