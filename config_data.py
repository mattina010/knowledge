
md5_path = "./md5.text"

# Chroma
collection_name="rag"
persist_directory="./chroma_db"

# spliter
chunk_size= 1000
chunk_overlap= 100
separators =["\n\n","\n",".","!","?","。","！","？"," ",""]

max_spliter_char_number= 1000  # 文本分割阈值

# 相似度K值
similarity_threshold = 10  # 向量检索阶段返回的候选文档数（rerank 前的召回）

# ===================== 深度 rerank 配置 =====================
# 使用 cross-encoder 做“深度重排”（更精准，但会更慢；需要本地加载模型）
deep_rerank_enabled = False
deep_rerank_top_n = 5
deep_rerank_model_name = "BAAI/bge-reranker-v2-m3"
# 建议：Apple Silicon 可先用 cpu；若环境有 cuda 再改为 "cuda"
deep_rerank_device = "cpu"

embedding_model_name="text-embedding-3-small"
chat_model_name="gpt-4o-mini"

# ===================== 多层推理架构配置 =====================
# User Query -> Router(小模型) -> Retriever(embedding) -> Reranker(cross-encoder)
# -> Generator(大模型) -> Validator(小模型)
router_model_name = "gpt-4o-mini"
generator_model_name = "gpt-4.1-mini"
validator_model_name = "gpt-4o-mini"
router_history_window = 8

#
session_config = {
    "configurable": {
        "session_id": "user_001",
    }
}