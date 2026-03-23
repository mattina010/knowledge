from langchain_core.documents import Document
from langchain_core.runnables import RunnablePassthrough, RunnableWithMessageHistory, RunnableLambda
from file_history_store import get_history
from vector_stores import VectorStoreService
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
import config_data as config
from langchain_core.prompts import ChatPromptTemplate


class RagService(object):
    def __init__(self):

        self.vector_service = VectorStoreService(
            embedding=OpenAIEmbeddings(model=config.embedding_model_name)
        )

        self.router_model = ChatOpenAI(model=config.router_model_name)
        self.generator_model = ChatOpenAI(model=config.generator_model_name)
        self.validator_model = ChatOpenAI(model=config.validator_model_name)

        self.router_prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "你是路由器（小模型）。请判断用户问题是否需要知识库检索（RAG）。"
                    "仅输出 rag 或 direct，不要输出其他内容。"
                    "若问题依赖私有知识、业务规则、上传文档内容，输出 rag；"
                    "若是通用常识、闲聊、与知识库无关，输出 direct。",
                ),
                (
                    "user",
                    "用户问题：{input}\n最近对话：\n{history_text}",
                ),
            ]
        )

        self.rag_generator_prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "你是生成器（大模型），当前模式：RAG。请严格基于参考资料回答用户问题。"
                    "若信息不足，请明确说明。",
                ),
                (
                    "user",
                    "用户问题：{input}\n\n参考资料：\n{context}\n\n最近对话：\n{history_text}",
                ),
            ]
        )

        self.direct_generator_prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "你是生成器（大模型），当前模式：Direct。"
                    "本次不使用知识库检索，请基于通用能力直接回答。"
                    "回答要求：简洁、准确，不要虚构私有业务资料。",
                ),
                (
                    "user",
                    "用户问题：{input}\n\n最近对话：\n{history_text}",
                ),
            ]
        )

        self.validator_prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "你是校验器（小模型）。请检查候选答案是否有事实错误或表达冗余。"
                    "当 mode=rag 时，优先保证和参考资料一致；"
                    "当 mode=direct 时，优先保证常识正确与表达清晰。"
                    "输出最终答案：若有问题请修正并简化。",
                ),
                (
                    "user",
                    "mode={mode}\n用户问题：{input}\n\n参考资料：\n{context}\n\n候选答案：\n{draft_answer}",
                ),
            ]
        )

        self.retriever = self.__build_retriever()

        self.chain = self.__get_chain()

    def __build_retriever(self):
        """Retriever（embedding）+ 可选 Reranker（cross-encoder）。"""

        base_retriever = self.vector_service.get_retriever()

        if getattr(config, "deep_rerank_enabled", False):
            try:
                from langchain.retrievers import ContextualCompressionRetriever
                from langchain.retrievers.document_compressors import CrossEncoderReranker
                from langchain_community.cross_encoders import HuggingFaceCrossEncoder
            except Exception:
                # 依赖缺失时自动降级为仅向量召回，保证主链路可运行
                return base_retriever

            hf_cross_encoder = HuggingFaceCrossEncoder(
                model_name=config.deep_rerank_model_name,
                model_kwargs={"device": config.deep_rerank_device},
            )
            compressor = CrossEncoderReranker(
                model=hf_cross_encoder,
                top_n=config.deep_rerank_top_n,
            )
            return ContextualCompressionRetriever(
                base_retriever=base_retriever,
                base_compressor=compressor,
            )

        return base_retriever

    def __history_to_text(self, history_messages) -> str:
        if not history_messages:
            return "无"

        role_map = {
            "human": "用户",
            "ai": "助手",
            "system": "系统",
        }
        limit = getattr(config, "router_history_window", 8)
        lines = []
        for msg in history_messages[-limit:]:
            role = role_map.get(getattr(msg, "type", ""), "消息")
            lines.append(f"{role}: {msg.content}")
        return "\n".join(lines)

    def __route_query(self, input_text: str, history_text: str) -> str:
        route_prompt = self.router_prompt.invoke(
            {
                "input": input_text,
                "history_text": history_text,
            }
        )
        res = self.router_model.invoke(route_prompt)
        route = (res.content or "").strip().lower()
        if "rag" in route:
            return "rag"
        return "direct"

    def __generate_rag_answer(self, input_text: str, context_text: str, history_text: str) -> str:
        generator_prompt = self.rag_generator_prompt.invoke(
            {
                "input": input_text,
                "context": context_text,
                "history_text": history_text,
            }
        )
        res = self.generator_model.invoke(generator_prompt)
        return (res.content or "").strip()

    def __generate_direct_answer(self, input_text: str, history_text: str) -> str:
        generator_prompt = self.direct_generator_prompt.invoke(
            {
                "input": input_text,
                "history_text": history_text,
            }
        )
        res = self.generator_model.invoke(generator_prompt)
        return (res.content or "").strip()

    def __validate_answer(self, mode: str, input_text: str, context_text: str, draft_answer: str) -> str:
        validator_prompt = self.validator_prompt.invoke(
            {
                "mode": mode,
                "input": input_text,
                "context": context_text,
                "draft_answer": draft_answer,
            }
        )
        res = self.validator_model.invoke(validator_prompt)
        return (res.content or "").strip()

    def __layered_reasoning(self, value: dict) -> str:
        input_text = value["input"]
        history_messages = value["history"]

        # Router（小模型）
        history_text = self.__history_to_text(history_messages)
        route = self.__route_query(input_text, history_text)

        if route == "rag":
            # Retriever（embedding）+ 可选 Reranker（cross-encoder）
            docs = self.retriever.invoke(input_text)
            context_text = self.__format_document(docs)

            # Generator（大模型）
            draft_answer = self.__generate_rag_answer(input_text, context_text, history_text)
        else:
            context_text = "未启用知识库检索（direct模式）"

            # Generator（大模型）
            draft_answer = self.__generate_direct_answer(input_text, history_text)

        # Validator（小模型）
        final_answer = self.__validate_answer(route, input_text, context_text, draft_answer)
        return final_answer

    def __format_document(self, docs: list[Document]) -> str:
        if not docs:
            return "无相关参考资料"

        formatted_str = ""
        for doc in docs:
            formatted_str += f"文档片段：{doc.page_content}\n文档元数据：{doc.metadata}\n\n"

        return formatted_str

    def __get_chain(self):
        """获取最终的执行链"""

        def format_for_layered(value):
            # {input, history}
            new_value = {}
            new_value["input"] = value["input"]
            new_value["history"] = value["history"]
            return new_value


        chain = (
            RunnablePassthrough()
            | RunnableLambda(format_for_layered)
            | RunnableLambda(self.__layered_reasoning)
        )

        conversation_chain = RunnableWithMessageHistory(       # 增强的链
            chain,
            get_history,
            input_messages_key="input",
            history_messages_key="history",
        )

        return conversation_chain


if __name__ == '__main__':
    # session id 配置
    session_config ={
        "configurable":{
            "session_id":"user_001",
        }
    }
    res = RagService().chain.invoke({"input":"我之前问了什么"},session_config)
    print(res)

