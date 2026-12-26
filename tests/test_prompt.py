"""O começo da entrada não muda entre chamadas; a data e a hora vão em toda chamada."""

from assistant.prompt import build_messages

CHUNKS = [{"doc_id": "ferias", "title": "Política de férias", "content": "# Política de férias\nSão 30 dias."}]


def test_instrucoes_sao_fixas_e_grandes_o_bastante_para_o_cache_do_provider():
    first = build_messages("estrela", "Uma?", CHUNKS, None)[0]["content"]
    second = build_messages("boreal", "Outra?", [], None)[0]["content"]
    assert first == second
    assert len(first) // 4 >= 1024 + 128


def test_data_e_hora_vao_em_toda_chamada():
    user = build_messages("estrela", "Quando peço férias?", CHUNKS, None)[1]["content"]
    assert "DATA E HORA ATUAL: 20" in user.split("CONTEXT:")[0]
