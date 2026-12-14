import re

from django import template
from django.template.defaultfilters import floatformat
from django.utils.html import format_html_join
from django.utils.safestring import SafeString, mark_safe
from django.utils.text import Truncator
from markdown_it import MarkdownIt

from painel.forms import FONTES
from src.ingestao.legislacao import MARCA_REVOGADO

TAMANHO_PREVIA = 70
LIMITE_DIVERGENCIA = 0.3
LIMITE_TINTA_CLARA = 0.6

SITUACOES = {
    "confirmada": "Confirmada",
    "contradita": "Contradita",
    "nao_verificavel": "Não verificável",
    "correta": "Correta",
    "incorreta": "Incorreta",
    "presente": "Presente",
    "faltou": "Faltou",
}

register = template.Library()

conversor_markdown = MarkdownIt("commonmark", {"html": False}).enable("table")


# Cabecalho de coluna que comeca com "Sentimento" (ex.: "Sentimento sobre a decisao (probabilidade de
# sucesso)") e exibido como "Sentimento Jurídico". So muda a exibicao: a resposta gravada no banco,
# que e a avaliada pelo juiz, continua exatamente como o modelo escreveu.
CABECALHO_SENTIMENTO = re.compile(
    r"(<th[^>]*>)\s*(?:<strong>)?\s*Sentimento\b[^<]*(?:</strong>)?\s*(</th>)", re.IGNORECASE
)


# Tabela cuja primeira coluna e so numeracao ("#", "Nº", "Item"): recebe a classe "numerada",
# para o CSS deixar essa coluna estreita. Colunas como "Nº do Processo" nao entram.
TABELA_NUMERADA = re.compile(
    r"<table>(\s*<thead>\s*<tr>\s*<th[^>]*>\s*(?:#|N[º°o]\.?|Item)\s*</th>)", re.IGNORECASE
)


@register.filter
def markdown(texto: str) -> SafeString:
    """HTML vindo do modelo sai escapado, pois o conversor roda com html desligado."""
    html = conversor_markdown.render(texto)
    html = TABELA_NUMERADA.sub(r'<table class="numerada">\1', html)
    return mark_safe(CABECALHO_SENTIMENTO.sub(r"\1Sentimento Jurídico\2", html))


@register.filter
def texto_legal(texto: str) -> SafeString:
    """Cada linha vira um paragrafo; o que vem depois de [REVOGADO] sai riscado."""
    linhas = [linha.partition(MARCA_REVOGADO) for linha in texto.splitlines() if linha.strip()]
    return format_html_join("", "<p>{}<s>{}</s></p>", ((vigente, revogado) for vigente, _, revogado in linhas))


@register.filter
def previa(texto: str) -> str:
    return Truncator(texto.replace(MARCA_REVOGADO, "").strip()).chars(TAMANHO_PREVIA)


@register.filter
def segundos(milissegundos: int) -> str:
    return f"{floatformat(milissegundos / 1000, 1)} s"


@register.filter
def nome_fonte(fonte: str) -> str:
    return dict(FONTES).get(fonte, fonte)


@register.filter
def situacao_item(situacao: str) -> str:
    return SITUACOES[situacao]


@register.filter
def divergiu(valores: list[float | None]) -> bool:
    validos = [valor for valor in valores if valor is not None]
    return len(validos) > 1 and max(validos) - min(validos) >= LIMITE_DIVERGENCIA


INTENSIDADE_CRITERIO = 0.5


@register.filter
def cor_criterio(valor: float | None) -> str:
    """Mesma escala da nota, mais clara: no valor maximo chega a metade da cor da nota.
    O texto fica sempre escuro, porque o fundo nunca escurece o bastante para pedir texto branco."""
    if valor is None:
        return ""
    return f"background: color-mix(in oklab, var(--teal) {round(valor * INTENSIDADE_CRITERIO * 100)}%, var(--fundo))"


@register.filter
def cor_mapa(valor: float | None, escala: int = 1) -> str:
    """Estilo da celula do mapa: quanto maior o valor na escala, mais escuro o fundo."""
    if valor is None:
        return ""
    proporcao = valor / escala
    tinta = "#fff" if proporcao >= LIMITE_TINTA_CLARA else "var(--tinta)"
    return f"background: color-mix(in oklab, var(--teal) {round(proporcao * 100)}%, var(--fundo)); color: {tinta}"
