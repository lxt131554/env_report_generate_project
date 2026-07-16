import asyncio
import os
from dotenv import load_dotenv
from pymilvus import (
    db, connections, utility, FieldSchema, 
    CollectionSchema, DataType, Collection
)
from langchain_community.embeddings import DashScopeEmbeddings
import numpy as np

load_dotenv()
class LawStandardDB:
    def __init__(self, host=os.getenv("MILVUS_HOST"), port=os.getenv("MILVUS_PORT"), db_name='reports'):
        self.host = host
        self.port = port
        self.db_name = db_name
        self.collection_name = "collection_laws_standards"
        self.embedding = DashScopeEmbeddings(model=os.getenv("EMBEDDING_MODEL"), dashscope_api_key=os.getenv("EMBEDDING_API_KEY"))

        self.collection = None
        self.connect()
        self.init_collection()
    
    def connect(self):
        """连接数据库"""
        """建立与Milvus的连接并确保数据库存在"""
        try:
            # 确保没有活跃连接
            self._disconnect_all()

            # 首先连接到默认数据库类似于做一下ping
            connections.connect(
                alias="default",
                host=os.getenv("MILVUS_HOST"),
                port=os.getenv("MILVUS_PORT"),
            )

            # 检查并创建数据库
            existing_dbs = db.list_database()
            print(f"现有数据库：{existing_dbs}")

            if self.db_name not in existing_dbs:
                print(f"创建数据库 {self.db_name}")
                db.create_database(self.db_name)

            # 断开并重新连接到指定数据库
            connections.disconnect(alias="default")

            print(f"连接到数据库 {self.db_name}")

            connections.connect(
                alias="default",
                host=os.getenv("MILVUS_HOST"),
                port=os.getenv("MILVUS_PORT"),
                database=self.db_name,
            )
        except Exception as e:
            print(f"设置连接时发生错误：{e}")
            raise
    
    def init_collection(self):
        """创建集合, 创建索引"""
        db.using_database(self.db_name)
        if utility.has_collection(self.collection_name):
            print(f"集合 {self.collection_name} 已存在")
            print("加载现有集合")
            self.collection = Collection(name=self.collection_name)
            self.collection.load()
            return
        print(f"创建新集合 {self.collection_name}")
        # 定义字段
        fields = [
            # id
            FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
            # 行业
            FieldSchema(name="industry", dtype=DataType.VARCHAR, max_length=64),
            # 法律或者标准
            FieldSchema(name="type", dtype=DataType.VARCHAR, max_length=16),
            # 法律或者标准名称
            FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=512),
            # 法律号或者标准号
            FieldSchema(name="number", dtype=DataType.VARCHAR, max_length=2048),
            # 行业embedding
            FieldSchema(name="industry_embedding", dtype=DataType.FLOAT_VECTOR, dim=1024),
        ]
        
        # 创建集合schema
        schema = CollectionSchema(fields, description="法律法规和行业标准数据库")
        
        # 创建集合
        self.collection = Collection(name=self.collection_name, schema=schema)
        print(f"集合 '{self.collection_name}' 创建成功")

        self.collection = Collection(self.collection_name)
        
        # 为向量字段创建IVF_FLAT索引
        index_params = {
            "index_type": "IVF_FLAT",
            "metric_type": "L2",
            "params": {"nlist": 1024}
        }

        self.collection.create_index(
            field_name="industry_embedding",
            index_params=index_params,
        )

        self.collection.load()
        print("索引创建成功")

    async def add_single_data(
        self,
        law_standard_data: dict,
        industry: str,
        industry_embedding: list,
        info_type: str
    ):
        """添加法律法规和到向量数据库

        Args:
            law_standard_data (dict): 包含文章信息的字典，包括标题、摘要和内容等。
            province (str, optional): 省份，如果不指定则使用实例的默认省份
            city (str, optional): 城市，如果不指定则使用实例的默认城市
        """
        try:
            # 使用传入的省市信息，如果没有则使用实例默认值

            

            # 插入数据到Milvus
            self.collection.insert(
                [
                    {
                        "industry": industry,
                        "content": law_standard_data["content"],
                        "type": info_type,
                        "number": law_standard_data["number"],
                        "industry_embedding": industry_embedding,
                    }
                ]
            )

            self.collection.flush()
            return f"法律法规行业标准添加成功 (条例: {law_standard_data['content']}, 编号: {law_standard_data['number']}, 行业: {industry} 类型:{info_type})"

        except Exception as e:
            print(f"添加文章时发生错误: {e}")
            raise
    
    async def search(self, query='', info_type=None, limit=45):
        """相似性搜索"""
        print(query, info_type, limit)
        collection = Collection(self.collection_name)

        query_vector = await self.embedding.aembed_query(query)
        
        # 加载集合到内存
        collection.load()
        
        # 搜索参数
        search_params = {
            "metric_type": "L2",
            "params": {"nprobe": 45},
        }
        
        # 构建筛选条件：只保留type字段等于info_type的结果
        # 注意：不同向量数据库的filter语法可能略有差异（此处以Milvus的表达式语法为例）
        # 构建筛选条件（处理特殊字符转义）
        if info_type:
            filter_condition = f"type == '{info_type}'"  # 确保语法正确
        else:
            filter_condition = None
        # filter_condition = f"type == '{info_type}'"  # 假设type是字符串类型
        
        # 执行搜索（添加filter参数）
        results = collection.search(
            data=[query_vector],  # 待搜索的向量
            anns_field="industry_embedding",  # 向量字段名
            param=search_params,  # 搜索参数
            limit=limit,  # 返回结果数量
            output_fields=["type", "content", "number", "industry"],  # 需要返回的字段
            expr=filter_condition  # 添加筛选条件：按type字段过滤
        )
        ret = []
        # 处理结果
        for hits in results:
            print(f"找到 {len(hits)} 个相似结果:")
            for hit in hits:
                # print(f"ID: {hit.id}, 距离: {hit.distance:.4f}")
                # print(f"条例: {hit.entity.get('content')}", end=',')
                # print(f"文号: {hit.entity.get('number')}", end=',')
                # print(f"行业: {hit.entity.get('industry')}", end=',')
                # print(f"行业: {hit.entity.get('type')}")
                # print("-" * 50)
                ret.append(f"条例: {hit.entity.get('content')} 文号: {hit.entity.get('number')}\n")
        
        return ret

    def _disconnect_all(self):
        """断开所有现有连接"""
