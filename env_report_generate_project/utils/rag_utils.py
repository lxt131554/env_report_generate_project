
from rag.db_law_standard import LawStandardDB


MILVUS_CLIENT = {
    # milvus挂了，先注释掉，后面重启了可以打开这个地方
    # "laws_standards": LawStandardDB(),
}

async def milvus_search(db_name, **query_args):
    """RAG向量搜索：从指定Milvus集合查询相关内容"""
    try:
        rag_results = await MILVUS_CLIENT[db_name].search(**query_args)
        return rag_results
    except Exception as e:
        return f"RAG搜索失败: {str(e)}"