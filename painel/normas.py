"""Cadastro das normas de legislacao: le e grava o fontes.yaml e recebe HTML novo em base/juridica."""

import os
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

from src.ingestao.legislacao import ARQUIVO_FONTES, MINIMO_TEXTO, extrair_texto

REGIMES = ("rgps", "rpps")
CAMPOS = ("norma", "url", "capturado_em")
CHAVE_VALIDA = re.compile(r"^[a-z0-9][a-z0-9-]*$")
LIMITE_HTML = 20 * 1024 * 1024
TAMANHO_NORMA = 200

NO_INDICE_OK = "ok"
ARQUIVO_AUSENTE = "arquivo_ausente"
SEM_CADASTRO = "sem_cadastro"


class ErroNormas(Exception):
    pass


@dataclass
class Linha:
    chave: str
    regime: str
    norma: str
    url: str
    capturado_em: str
    situacao: str


def ler_fontes(diretorio: Path) -> dict[str, dict]:
    caminho = diretorio / ARQUIVO_FONTES
    if not caminho.exists():
        return {}
    dados = yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}
    return {str(chave): {campo: str(valor.get(campo, "")) for campo in CAMPOS} for chave, valor in dados.items()}


def arquivos_html(diretorio: Path) -> dict[str, str]:
    """Nome do arquivo sem extensao e a pasta de regime onde ele esta."""
    return {caminho.stem: caminho.parent.name for caminho in sorted(diretorio.rglob("*.html"))}


def listar(diretorio: Path) -> list[Linha]:
    fontes = ler_fontes(diretorio)
    arquivos = arquivos_html(diretorio)
    linhas = []
    for chave in sorted(set(fontes) | set(arquivos)):
        dados = fontes.get(chave, dict.fromkeys(CAMPOS, ""))
        situacao = SEM_CADASTRO if chave not in fontes else ARQUIVO_AUSENTE if chave not in arquivos else NO_INDICE_OK
        linhas.append(Linha(chave, arquivos.get(chave, ""), dados["norma"], dados["url"], dados["capturado_em"], situacao))
    return linhas


def validar_campos(norma: str, url: str, capturado_em: str) -> list[str]:
    erros = []
    if not norma.strip():
        erros.append("informe o nome da norma")
    elif len(norma.strip()) > TAMANHO_NORMA:
        erros.append(f"o nome da norma passa de {TAMANHO_NORMA} caracteres")
    if not re.match(r"^https?://\S+$", url.strip()):
        erros.append("a URL deve começar com http:// ou https://")
    try:
        date.fromisoformat(capturado_em.strip())
    except ValueError:
        erros.append("a data deve estar no formato AAAA-MM-DD")
    return erros


def escalar(valor: str) -> str:
    """Escalar YAML seguro: texto simples quando possivel, entre aspas quando precisa."""
    return yaml.safe_dump(valor, allow_unicode=True, width=10**6, default_style=None).split("\n...")[0].strip()


def serializar(fontes: dict[str, dict]) -> str:
    blocos = []
    for chave, dados in fontes.items():
        blocos.append(
            f"{chave}:\n"
            f"  norma: {escalar(dados['norma'])}\n"
            f"  url: {escalar(dados['url'])}\n"
            f'  capturado_em: "{dados["capturado_em"]}"\n'
        )
    return "".join(blocos)


def gravar_fontes(diretorio: Path, fontes: dict[str, dict]) -> None:
    """Grava por arquivo temporario e troca no fim; guarda a versao anterior em fontes.yaml.bak."""
    texto = serializar(fontes)
    if yaml.safe_load(texto) != {chave: dict(dados) for chave, dados in fontes.items()}:
        raise ErroNormas("o cadastro gerado não confere com o que foi informado; nada foi gravado")
    caminho = diretorio / ARQUIVO_FONTES
    temporario = caminho.with_name(ARQUIVO_FONTES + ".tmp")
    temporario.write_text(texto, encoding="utf-8", newline="\n")
    if caminho.exists():
        caminho.with_name(ARQUIVO_FONTES + ".bak").write_bytes(caminho.read_bytes())
    os.replace(temporario, caminho)


def salvar_edicoes(diretorio: Path, enviados: dict[str, dict]) -> tuple[int, dict[str, list[str]]]:
    """Atualiza norma, URL e data das linhas enviadas. A chave (nome do arquivo) nunca muda.

    Linha sem cadastro e totalmente vazia e ignorada; linha com cadastro nao pode ficar vazia.
    Devolve quantas linhas mudaram e os erros por chave; havendo erro, nada e gravado."""
    atuais = ler_fontes(diretorio)
    conhecidas = {linha.chave for linha in listar(diretorio)}
    novas = {chave: dict(dados) for chave, dados in atuais.items()}
    erros: dict[str, list[str]] = {}
    mudadas = 0
    for chave, dados in enviados.items():
        if chave not in conhecidas:
            continue
        valores = {campo: (dados.get(campo) or "").strip() for campo in CAMPOS}
        if chave not in atuais and not any(valores.values()):
            continue
        problemas = validar_campos(**valores)
        if problemas:
            erros[chave] = problemas
            continue
        if valores != atuais.get(chave):
            novas[chave] = valores
            mudadas += 1
    if erros:
        return 0, erros
    if mudadas:
        gravar_fontes(diretorio, novas)
    return mudadas, {}


def remover_cadastro(diretorio: Path, chave: str) -> None:
    """Tira do fontes.yaml uma norma cujo HTML nao esta em base/juridica. Nenhum arquivo e apagado."""
    fontes = ler_fontes(diretorio)
    if chave not in fontes:
        raise ErroNormas("essa norma não está no cadastro")
    if chave in arquivos_html(diretorio):
        raise ErroNormas("o HTML dessa norma existe em base/juridica; só normas sem arquivo podem sair do cadastro")
    del fontes[chave]
    gravar_fontes(diretorio, fontes)


def receber_html(diretorio: Path, regime: str, nome: str, conteudo: bytes, norma: str, url: str, capturado_em: str) -> str:
    """Grava o HTML na pasta do regime e cadastra a norma. Devolve a chave. Em qualquer falha nada fica gravado."""
    if regime not in REGIMES:
        raise ErroNormas("escolha o regime (RGPS ou RPPS)")
    if not nome.lower().endswith(".html"):
        raise ErroNormas("envie um arquivo .html")
    chave = nome[: -len(".html")]
    if not CHAVE_VALIDA.match(chave):
        raise ErroNormas(
            "o nome do arquivo deve ter só letras minúsculas sem acento, números e hífens, "
            "como lei-8213-1991.html. Renomeie o arquivo e envie de novo"
        )
    if chave in arquivos_html(diretorio) or chave in ler_fontes(diretorio):
        raise ErroNormas(f"já existe uma norma com o nome {chave}")
    if len(conteudo) > LIMITE_HTML:
        raise ErroNormas("o arquivo é grande demais")
    problemas = validar_campos(norma, url, capturado_em)
    if problemas:
        raise ErroNormas("; ".join(problemas))
    try:
        conteudo.decode("utf-8")
    except UnicodeDecodeError as erro:
        raise ErroNormas("o HTML precisa estar salvo em UTF-8") from erro

    pasta = diretorio / regime
    pasta.mkdir(parents=True, exist_ok=True)
    temporario = pasta / f"{chave}.html.tmp"
    destino = pasta / f"{chave}.html"
    temporario.write_bytes(conteudo)
    try:
        extraidos = len(extrair_texto(temporario).strip())
        if extraidos < MINIMO_TEXTO:
            raise ErroNormas(
                f"só {extraidos} caracteres de texto foram extraídos do HTML; o mínimo é {MINIMO_TEXTO}"
            )
        os.replace(temporario, destino)
    except Exception as erro:
        temporario.unlink(missing_ok=True)
        if isinstance(erro, ErroNormas):
            raise
        raise ErroNormas(f"não foi possível ler o HTML: {erro}") from erro

    try:
        fontes = ler_fontes(diretorio)
        fontes[chave] = {"norma": norma.strip(), "url": url.strip(), "capturado_em": capturado_em.strip()}
        gravar_fontes(diretorio, fontes)
    except Exception:
        destino.unlink(missing_ok=True)
        raise
    return chave
