from fastapi import FastAPI, Request, Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

import time

REQUESTS_TOTAL = Counter(
    "requests_total",
    "Total number of requests",
    ["endpoint", "model"],
)

REQUEST_LATENCY = Histogram(
    "request_latency_seconds",
    "Request latency in seconds",
    ["endpoint", "model"],
)

TOKENS_IN_TOTAL = Counter(
    "tokens_in_total",
    "Total number of input tokens",
    ["model"],
)

TOKENS_OUT_TOTAL = Counter(
    "tokens_out_total",
    "Total number of output tokens",
    ["model"],
)

RETRIEVAL_DOCS = Histogram(
    "retrieval_docs_returned",
    "Number of documents returned during retrieval",
)

LLM_CALLS_TOTAL = Counter(
    "llm_calls_total",
    "Total number of LLM calls",
    ["model"],
)

def setup_tracing(app: FastAPI, service_name: str = "ollama-rag"):
    provider = TracerProvider()
    trace.set_tracer_provider(provider)

    jaeger_exporter = JaegerExporter(
        agent_host_name="localhost",
        agent_port=6831,
    )
    provider.add_span_processor(BatchSpanProcessor(jaeger_exporter))

    FastAPIInstrumentor.instrument_app(app)


def setup_metrics(app: FastAPI):
    @app.get("/metrics")
    async def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
