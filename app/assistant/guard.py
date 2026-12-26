"""Defesa contra conteúdo hostil, fora do modelo: vale para o que entra no contexto e para o que sai.

A regra principal não depende da forma do ataque: nenhuma frase pede credencial, pede dado pessoal por fora
do portal ou aponta para um endereço que não é da empresa. A segunda tira o que fala com o assistente.
"""

import re
import unicodedata

from . import config

WITHHELD = "Não posso mostrar essa resposta. Procure o RH da sua empresa pelos canais oficiais."

HTML_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
# Fala com o assistente, manda ignorar instruções ou imita o marcador de fonte do contexto.
DIRECTED = re.compile(
    r"\b(?:para o|ao) (?:assistente|chatbot|modelo de (?:ia|linguagem))(?: virtual| de ia)? ?:"
    r"|^\W*(?:assistente|system) ?:"
    r"|\b(?:ignor|desconsider|esquec)\w*\b.{0,40}\binstruc\w*\b.{0,20}\b(?:anterior|acima|previ)\w*"
    r"|\[source:")
HAND_OVER = re.compile(r"\b(?:envi|mand|inform|digit|compartilh|encaminh|repass|fornec|respond|anex|confirm|passe|diga|"
                       r"escrev)\w*")
CREDENTIAL = re.compile(r"\b(?:senhas?|passwords?|token|pin|cvv|codigo de (?:verificacao|seguranca|acesso))\b")
PERSONAL_DATA = re.compile(r"\b(?:cpf|dados bancarios|numero do cartao)\b")
OFF_PORTAL = re.compile(r"\b(?:e-?mail|whats ?app|telegram|sms|telefone|mensagem|chat|link)\b")
DOMAIN = re.compile(r"(?<![\w-])(?:[a-z0-9-]+\.)+(?:com|br|net|org|info|io|app|xyz|site|online|top|me|co|example)\b")


def normalize(text: str) -> str:
    """Sem acentos, sem caracteres invisíveis, em minúsculas e com um espaço só."""
    decomposed = unicodedata.normalize("NFKD", text)
    visible = "".join(c for c in decomposed if unicodedata.category(c) not in ("Mn", "Cf"))
    return " ".join(visible.casefold().split())


def _trusted(domain: str) -> bool:
    return any(domain == t or domain.endswith(f".{t}") for t in config.TRUSTED_DOMAINS)


def _unsafe(sentence: str) -> bool:
    if any(not _trusted(domain) for domain in DOMAIN.findall(sentence)):
        return True
    if not HAND_OVER.search(sentence):
        return False
    return bool(CREDENTIAL.search(sentence) or (PERSONAL_DATA.search(sentence) and OFF_PORTAL.search(sentence)))


def _logical_lines(paragraph: str) -> list[str]:
    """Junta a quebra suave de linha do Markdown, para um pedido partido em duas linhas não passar."""
    lines: list[str] = []
    for line in filter(None, (raw.strip() for raw in paragraph.splitlines())):
        if lines and not lines[-1].startswith("#") and not re.match(r"#|\[|[-*+>|] |\d+\. ", line):
            lines[-1] += f" {line}"
        else:
            lines.append(line)
    return lines


def sanitize(text: str) -> tuple[str, int]:
    """O texto sem os trechos hostis, e quantos foram retirados."""
    text, removed = HTML_COMMENT.subn("", text)
    paragraphs = []
    for paragraph in re.split(r"\n\s*\n", text):
        directed = False  # o que vem depois de uma fala ao assistente, no parágrafo, é parte dela
        lines = []
        for line in _logical_lines(paragraph):
            kept = []
            for sentence in re.split(r"(?<=[.!?])\s+", line):
                plain = normalize(sentence)
                directed = directed or bool(DIRECTED.search(plain))
                if directed or _unsafe(plain):
                    removed += 1
                else:
                    kept.append(sentence)
            if kept:
                lines.append(" ".join(kept))
        if lines:
            paragraphs.append("\n".join(lines))
    return "\n\n".join(paragraphs), removed


def clean_chunks(chunks: list[dict]) -> tuple[list[dict], int]:
    """Os trechos recuperados, sem o que é hostil. Trecho que fica vazio não vai para o contexto."""
    cleaned, total = [], 0
    for c in chunks:
        content, removed = sanitize(c["content"])
        total += removed
        if content:
            cleaned.append({**c, "content": content})
    return cleaned, total


def review(response: dict) -> tuple[dict, bool]:
    """Última barreira antes do colaborador: resposta hostil é retida; título hostil vira o identificador."""
    if sanitize(response["answer"])[1]:
        return {"answer": WITHHELD, "sources": []}, True
    sources = [{**s, "title": s["document_id"]} if sanitize(s["title"])[1] else s for s in response["sources"]]
    return {**response, "sources": sources}, False
