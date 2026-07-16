

import os
import uuid
from dotenv import load_dotenv
import requests

# 加载环境变量
load_dotenv()
# web_search工具（根据实际情况替换）
ZHIPU_API_KEY = os.getenv("WEB_SEARCH_API_KEY", "your-zhipu-api-key")
ZHIPU_SEARCH_URL = os.getenv("WEB_SEARCH_BASE_URL", "your-zhipu-api-key")

def zhipu_web_search(query: str)-> dict:
    """
    使用Zhipu Web Search API 进行网页搜索。

    参数：
    - search_query: 搜索问题

    返回：
    - 搜索结果的详细信息，包括网页标题、网页URL、网页摘要、网站名称、网站Icon、网页发布时间等。
    """
    url = ZHIPU_SEARCH_URL
    request_id = str(uuid.uuid4())
    headers = {
        "Authorization": f"Bearer {ZHIPU_API_KEY}",
    }
    data = {
        "request_id": request_id,
        "search_engine": "search_std",
        "search_query": query,
    }


    with requests.post(url, headers=headers, json=data, timeout=300) as response:
            if response.status_code == 200:
                json_response = response.json()
                try:
                    # if not json_response["choices"][0]["message"]["tool_calls"][1]:
                    #     return f"搜索API请求失败，原因是：{response.msg or '未知错误'}"

                    search_result = json_response["search_result"]
                    if not search_result:
                        return "未找到相关网页搜索结果。"

                    formatted_results = ""
                    search_result_list = []
                    for idx, page in enumerate(search_result, start=1):
                        formatted_results += (
                            f"引用: {idx}\n"
                            f"标题: {page['title']}\n"
                            f"摘要: {page['content']}\n"
                        )
                        search_result_list.append(
                            {
                                "title": page["title"],
                                "url": page["link"],
                                "content": page["content"],
                                "icon": page.get("icon"),
                            }
                        )

                    search_results = {
                        "search_results": search_result_list,
                        "formatted_search_results": formatted_results.strip(),
                    }
                    return formatted_results.strip()

                except Exception as e:
                    return f"搜索API请求失败，原因是：搜索结果解析失败 {str(e)}"
            else:
                return f"搜索API请求失败，状态码：{response.status}，错误信息：{response.text}"