
md5_path = "./md5.text"

# 上传格式与OCR
supported_upload_types = ["txt", "pdf", "png", "jpg", "jpeg", "bmp", "webp"]
ocr_language = "chi_sim+eng"

# 语音能力
voice_input_enabled = True
voice_output_enabled = True
supported_audio_upload_types = ["mp3", "wav", "m4a", "mp4", "mpeg", "webm"]
asr_model_name = "gpt-4o-mini-transcribe"
tts_model_name = "gpt-4o-mini-tts"
tts_voice = "alloy"
tts_audio_format = "mp3"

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

# ===================== Hybrid Retriever 配置 =====================
# 启用后：向量检索 + BM25 融合召回
hybrid_retriever_enabled = True
hybrid_vector_weight = 0.6
hybrid_bm25_weight = 0.4
hybrid_bm25_k = 10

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
generator_model_name = "myqwen"
validator_model_name = "gpt-4o-mini"
router_history_window = 12

# ===================== 四层记忆系统配置 =====================

# 第一层：短期原始会话 (Redis + MySQL 异步落盘)
short_term_redis_host = "localhost"
short_term_redis_port = 6379
short_term_redis_db = 0
short_term_redis_password = None
short_term_ttl_seconds = 86400  # 24小时
short_term_mysql_flush_interval = 60  # 异步落盘间隔（秒）
short_term_memory_turns = 6  # 读取最近 N 轮

# 第二层：压缩摘要记忆
summary_compression_turn_threshold = 20  # 超过 N 轮触发压缩
summary_llm_model = "gpt-4o-mini"  # 摘要生成模型

# 第三层：语义检索记忆 (Chroma 跨会话)
semantic_memory_top_k = 3
semantic_chunk_size = 200
semantic_chunk_overlap = 30
semantic_memory_collection_name = "rag_semantic_memory"
semantic_memory_persist_directory = "./semantic_memory_db"

# 语义记忆检索 Rerank 配置（基于 LLM 的轻量重排）
semantic_rerank_enabled = False
semantic_rerank_model = "gpt-4o-mini"  # 用于打分/重排的模型
semantic_rerank_max_candidates = 10    # 参与 rerank 的最大候选数（<= similarity_threshold）
semantic_rerank_top_k = 3             # rerank 后返回的结果数

# 第四层：长期强事实记忆 (Mem0)
mem0_enabled = False
mem0_memory_top_k = 3
mem0_collection_name = "rag_long_term_memory"
mem0_persist_directory = "./mem0_db"

# 记忆选择器配置
memory_selector_model = "gpt-4o-mini"
memory_selector_use_llm = False  # 默认使用规则选择，设为 True 使用 LLM 选择

#
session_config = {
    "configurable": {
        "session_id": "user_001",
    }
}

# ===================== MySQL 数据库配置 =====================
# 默认使用本机 MySQL: localhost:3306
# 用户名、密码、数据库名建议通过环境变量配置，避免硬编码敏感信息
#   RAG_DB_USER / RAG_DB_PASSWORD / RAG_DB_NAME
import os

db_config = {
    "host": os.getenv("RAG_DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("RAG_DB_PORT", "3306")),
    "user": os.getenv("RAG_DB_USER", "rag_user"),
    "password": os.getenv("RAG_DB_PASSWORD", "123456"),
    "database": os.getenv("RAG_DB_NAME", "rag_app"),
}

# ===================== 心理健康风险评估配置 =====================
# 风险评估模型（建议用较便宜的小模型，如 gpt-4o-mini）
risk_assessment_model = "gpt-4o-mini"
# 触发告警的最低风险等级（high / medium / low）
# 设置为 "high" 表示仅 high 级别触发告警
alert_trigger_level = "high"
# 是否启用告警邮件功能
alert_enabled = True

# ===================== MCP Email Server 配置 =====================
# 推荐使用 Model Context Protocol 的 Gmail/Email MCP Server
# 填写启动 MCP Server 的命令，system 会自动调用
# 示例（npx）："npx -y @modelcontextprotocol/server-gmail"
# 示例（本地 Python MCP Server）："python /path/to/email_mcp_server.py"
# 若留空或删除，则使用直连 SMTP 模式
mcp_email_command = os.getenv("MCP_EMAIL_COMMAND", "")

# ===================== 直连 SMTP 配置（无 MCP 时使用） =====================
smtp_host     = os.getenv("SMTP_HOST", "smtp.163.com")
smtp_port     = os.getenv("SMTP_PORT", "587")
smtp_username = os.getenv("SMTP_USERNAME", "")   # 发件人邮箱地址
smtp_password = os.getenv("SMTP_PASSWORD", "")   # 授权码（非登录密码）
# 使用 TLS（端口 587）或 SSL（端口 465）
smtp_use_tls  = True

# ===================== 告警邮件接收人 =====================
# 管理员邮箱列表（告警邮件会发给列表中的第一个，收件人可看到全部地址）
alert_admin_emails = [
    os.getenv("ALERT_ADMIN_EMAIL", "admin@example.com"),
]

