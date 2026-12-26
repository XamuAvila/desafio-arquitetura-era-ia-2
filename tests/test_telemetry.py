"""Política de captura: conteúdo só em development, e exceção nunca leva a mensagem para o trace."""

import pytest
from assistant import config, telemetry
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter


@pytest.fixture
def exporter(monkeypatch):
    memory = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(memory))
    monkeypatch.setattr(telemetry, "tracer", provider.get_tracer("teste"))
    return memory


@pytest.mark.parametrize("capture", [False, True])
def test_conteudo_segue_o_ambiente(exporter, monkeypatch, capture):
    monkeypatch.setattr(config, "CAPTURE_CONTENT", capture)
    with telemetry.span("ask") as span:
        telemetry.set_content(span, "app.question", "pergunta secreta")
    assert ("app.question" in exporter.get_finished_spans()[0].attributes) is capture


def test_excecao_registra_so_o_tipo(exporter):
    with pytest.raises(ValueError), telemetry.span("ask"):
        raise ValueError("pergunta secreta")
    finished = exporter.get_finished_spans()[0]
    assert finished.status.description == "ValueError"
    assert not finished.events
