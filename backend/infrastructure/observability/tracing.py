"""Distributed tracing configuration with OpenTelemetry."""
from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from config.settings import settings
import structlog

logger = structlog.get_logger()


def setup_tracing():
    """Configure distributed tracing with Jaeger."""
    
    # Only enable if Jaeger is configured
    if not settings.DEBUG:
        try:
            # Create Jaeger exporter
            jaeger_exporter = JaegerExporter(
                agent_host_name=settings.JAEGER_HOST,
                agent_port=settings.JAEGER_PORT,
            )
            
            # Create tracer provider
            trace_provider = TracerProvider(
                resource=Resource.create({
                    SERVICE_NAME: "research-api",
                    "environment": settings.ENVIRONMENT,
                    "version": settings.APP_VERSION,
                })
            )
            
            # Add Jaeger exporter
            trace_provider.add_span_processor(
                BatchSpanProcessor(jaeger_exporter)
            )
            
            # Set global tracer provider
            trace.set_tracer_provider(trace_provider)
            
            # Instrument libraries
            FastAPIInstrumentor.instrument_app(None)
            SQLAlchemyInstrumentor().instrument()
            RedisInstrumentor().instrument()
            HTTPXClientInstrumentor().instrument()
            
            logger.info("tracing_initialized", jaeger_host=settings.JAEGER_HOST)
            
        except Exception as e:
            logger.warning("tracing_initialization_failed", error=str(e))


def get_tracer(name: str) -> trace.Tracer:
    """Get tracer instance."""
    return trace.get_tracer(name)


class TracingContext:
    """Context manager for tracing operations."""
    
    def __init__(self, operation_name: str, attributes: dict = None):
        self.operation_name = operation_name
        self.attributes = attributes or {}
        self.tracer = get_tracer(__name__)
        self.span = None
    
    def __enter__(self):
        self.span = self.tracer.start_span(self.operation_name)
        for key, value in self.attributes.items():
            self.span.set_attribute(key, value)
        return self.span
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            self.span.set_attribute("error", True)
            self.span.set_attribute("error.type", exc_type.__name__)
            self.span.set_attribute("error.message", str(exc_val))
        self.span.end()


class AsyncTracingContext:
    """Async context manager for tracing operations."""
    
    def __init__(self, operation_name: str, attributes: dict = None):
        self.operation_name = operation_name
        self.attributes = attributes or {}
        self.tracer = get_tracer(__name__)
        self.span = None
    
    async def __aenter__(self):
        self.span = self.tracer.start_span(self.operation_name)
        for key, value in self.attributes.items():
            self.span.set_attribute(key, value)
        return self.span
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            self.span.set_attribute("error", True)
            self.span.set_attribute("error.type", exc_type.__name__)
            self.span.set_attribute("error.message", str(exc_val))
        self.span.end()
