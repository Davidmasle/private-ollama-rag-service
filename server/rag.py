from typing import List, Dict, Any, Optional
from opentelemetry import trace
from langchain_community.vectorstores import Chroma
from server.llm_client import OllamaClient
from langchain.schema import Document
import tiktoken
import time

DEFAULT_K = 3
ENCODING_NAME = "cl100k_base"  

tracer = trace.get_tracer(__name__)

class RAGPipeline:
    """
    Простой RAG pipeline:
      - retrieval (Chroma retriever)
      - prompt build (context + вопрос)
      - LLM call (Ollama)
      - token accounting
      - возвращает answer + метрики + used_docs metadata
    """
    def __init__(self, vector_store: Chroma, llm_client: OllamaClient, encoding: str = ENCODING_NAME):
        self.vector_store = vector_store
        self.llm_client = llm_client
        self.encoder = tiktoken.get_encoding(encoding)

    def _count_tokens(self, text: str) -> int:
        if not text:
            return 0
        return len(self.encoder.encode(text))

    def run(self, query: str, k: int = DEFAULT_K, prompt_template: Optional[str] = None) -> Dict[str, Any]:
        """
        Выполнить RAG: вернуть {
          "answer": str,
          "request_tokens": int,
          "response_tokens": int,
          "used_docs": [metadata,...],
          "timings": {"retrieval_ms":..., "llm_ms":...}
        }
        """
        result: Dict[str, Any] = {
            "answer": None,
            "request_tokens": 0,
            "response_tokens": 0,
            "used_docs": [],
            "timings": {}
        }

        request_tokens = self._count_tokens(query)
        result["request_tokens"] = request_tokens

        with tracer.start_as_current_span("retrieval") as retrieval_span:
            t0 = time.time()
            retriever = self.vector_store.as_retriever(search_kwargs={"k": k})
            docs: List[Document] = retriever.get_relevant_documents(query)
            t1 = time.time()
            retrieval_ms = int((t1 - t0) * 1000)
            result["timings"]["retrieval_ms"] = retrieval_ms

            retrieval_span.set_attribute("retrieval.k", k)
            retrieval_span.set_attribute("retrieval.docs_returned", len(docs))

        contexts: List[str] = []
        used_docs_meta: List[Dict[str, Any]] = []
        for d in docs:
            src = None
            try:
                src = d.metadata.get("source") if isinstance(d.metadata, dict) else None
            except Exception:
                src = None
            header = f"Source: {src}" if src else "Source: unknown"
            contexts.append(f"{header}\n{d.page_content}")
            used_docs_meta.append(d.metadata or {})

        context_text = "\n\n---\n\n".join(contexts).strip()

        if prompt_template:
            # Если есть шаблон — использовать его
            prompt = prompt_template.replace("{context}", context_text).replace("{question}", query)
        else:
            prompt = f"Контекст:\n{context_text}\n\nВопрос: {query}\nОтвет (кратко и по существу):"

        with tracer.start_as_current_span("llm_call") as llm_span:
            llm_span.set_attribute("llm.model", getattr(self.llm_client, "model", "ollama"))
            llm_span.set_attribute("prompt_length_chars", len(prompt))
            t0 = time.time()
            response_text = self.llm_client.generate(prompt)
            t1 = time.time()
            llm_ms = int((t1 - t0) * 1000)
            result["timings"]["llm_ms"] = llm_ms

            if response_text is None:
                response_text = ""

        response_tokens = self._count_tokens(response_text)
        result["response_tokens"] = response_tokens

        result["answer"] = response_text
        result["used_docs"] = used_docs_meta

        return result
