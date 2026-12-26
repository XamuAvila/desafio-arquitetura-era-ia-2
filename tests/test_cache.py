"""A chave do cache separa os escopos e ignora só caixa e espaços."""

from assistant import cache


def test_mesma_pergunta_em_outro_escopo_tem_outra_chave():
    assert cache.exact_key("estrela", "Qual o valor?") != cache.exact_key("boreal", "Qual o valor?")


def test_caixa_e_espacos_nao_mudam_a_chave():
    assert cache.exact_key("estrela", "Qual  o valor?") == cache.exact_key("estrela", " qual o VALOR? ")
