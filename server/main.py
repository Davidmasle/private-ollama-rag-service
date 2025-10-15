from fastapi import FastAPI, Request
from prometheus_fastapi_instrumentator import Instrumentator
from opentelemetry import trace
import time
import tiktoken

from .llm_client import OllamaClient
from .vector_store import get_vector_store
from .ingest import router as ingest_router
from .rag import RAGPipeline
from .observability import (
    setup_metrics, setup_tracing,
    REQUESTS_TOTAL, REQUEST_LATENCY, TOKENS_IN_TOTAL,
    TOKENS_OUT_TOTAL, RETRIEVAL_DOCS, LLM_CALLS_TOTAL
)
from .auth import router as auth_router

app = FastAPI(title="Private Ollama RAG-service")
app.include_router(auth_router)
app.include_router(ingest_router)


setup_metrics(app)
setup_tracing(app)
Instrumentator().instrument(app).expose(app)

tracer = trace.get_tracer(__name__)

llm_client = OllamaClient(model="llama3")
vector_store = get_vector_store()
rag_pipeline = RAGPipeline(vector_store=vector_store, llm_client=llm_client)

encoder = tiktoken.get_encoding("cl100k_base")

@app.post("/chat")
async def chat(request: Request):
    data = await request.json()
    user_query = data.get("q")
    if not user_query:
        return {"error": "Пустой запрос"}

    k = int(data.get("k", 3))
    user_id = data.get("user_id", "anonymous")

    start_time = time.time()
    with tracer.start_as_current_span("chat_request") as span:
        span.set_attribute("user_id", user_id)
        span.set_attribute("endpoint", "/chat")
        span.set_attribute("model", llm_client.model)
        span.set_attribute("chat.k", k)

        request_tokens = len(encoder.encode(user_query))
        TOKENS_IN_TOTAL.labels(model=llm_client.model).inc(request_tokens)
        span.set_attribute("tokens_in", request_tokens)

        with tracer.start_as_current_span("retrieval") as rspan:
            docs = rag_pipeline.retrieve(user_query, k=k)
            RETRIEVAL_DOCS.observe(len(docs))
            rspan.set_attribute("retriever_k", k)
            rspan.set_attribute("retrieved_docs", len(docs))

        context = "\n".join([doc.page_content for doc in docs])
        prompt = f"Контекст:\n{context}\n\nВопрос: {user_query}\nОтвет:"

        with tracer.start_as_current_span("llm_call") as lspan:
            response_text = llm_client.generate(prompt)
            LLM_CALLS_TOTAL.labels(model=llm_client.model).inc()
            response_tokens = len(encoder.encode(response_text)) if response_text else 0
            TOKENS_OUT_TOTAL.labels(model=llm_client.model).inc(response_tokens)
            lspan.set_attribute("tokens_out", response_tokens)

    duration = time.time() - start_time
    REQUESTS_TOTAL.labels(endpoint="/chat", model=llm_client.model).inc()
    REQUEST_LATENCY.labels(endpoint="/chat", model=llm_client.model).observe(duration)

    return {
        "answer": response_text,
        "request_tokens": request_tokens,
        "response_tokens": response_tokens,
        "timings": {"total_ms": int(duration * 1000)},
        "documents_used": [doc.metadata for doc in docs]
    }

