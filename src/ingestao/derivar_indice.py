"""Indice derivado: copia um indice pronto e retira ou inclui arquivos da base, sem tocar no original."""

import shutil
import sqlite3
import statistics
import time
from collections import Counter
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from functools import cache
from itertools import batched
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings

from src.ingestao import cjf, legislacao
from src.ingestao.construir_indice import (
    CARACTERES_POR_SEGUNDO_EMBEDDING,
    COLECOES,
    LOTE_EMBEDDING,
    chunks_de,
    criar_divisor,
    eh_hugging_face,
    obter_embedder,
)
from src.ingestao.modelo import Documento

LOTE_APAGAR = 500
OUTROS_CJF = "(processos de CSV que não está mais em base/cjf)"


@dataclass
class ArquivoBase:
    nome: str
    fonte: str
    caminho: Path


def sem_progresso(feitos: int, total: int, documento: str) -> None:
    return None


def pasta_do_chroma(pasta: Path) -> Path:
    """A pasta que tem o chroma.sqlite3; alguns indices foram extraidos com uma pasta a mais por fora."""
    if (pasta / "chroma.sqlite3").exists():
        return pasta
    achado = next(pasta.rglob("chroma.sqlite3"), None)
    if achado is None:
        raise FileNotFoundError(f"nenhum chroma.sqlite3 em {pasta}")
    return achado.parent


def colecao_do_indice(pasta: Path, fonte: str, embedder: Embeddings | None = None) -> Chroma:
    return Chroma(collection_name=COLECOES[fonte], persist_directory=str(pasta), embedding_function=embedder)


def arquivos_da_base(config: dict) -> dict[str, ArquivoBase]:
    """Os CSVs de jurisprudencia e os HTMLs de legislacao que existem hoje em base/, por nome de arquivo."""
    caminhos = config["caminhos"]
    arquivos: dict[str, ArquivoBase] = {}
    for caminho in sorted(Path(caminhos["base_cjf"]).glob("*.csv")):
        arquivos[caminho.name] = ArquivoBase(caminho.name, "cjf", caminho)
    for caminho in sorted(Path(caminhos["base_juridica"]).rglob("*.html")):
        arquivos[caminho.name] = ArquivoBase(caminho.name, "legislacao", caminho)
    return arquivos


@cache
def ids_do_csv_em_cache(caminho: str, modificado: float, tamanho: int) -> frozenset[str]:
    return frozenset(documento.doc_id for documento in cjf.ler_csv(Path(caminho)))


def ids_do_csv(caminho: Path) -> frozenset[str]:
    """Processos de um CSV depois dos filtros de tamanho e de tema; guardado em cache enquanto o arquivo nao mudar."""
    informacoes = caminho.stat()
    return ids_do_csv_em_cache(str(caminho), informacoes.st_mtime, informacoes.st_size)


def donos_da_jurisprudencia(config: dict) -> dict[str, str]:
    """Para cada processo, o CSV da ultima ocorrencia, que e a que vale na construcao do indice."""
    donos: dict[str, str] = {}
    for caminho in sorted(Path(config["caminhos"]["base_cjf"]).glob("*.csv")):
        for doc_id in ids_do_csv(caminho):
            donos[doc_id] = caminho.name
    return donos


def inspecionar(config: dict, pasta_indice: Path) -> dict[str, dict]:
    """Por arquivo de origem: a fonte e quantos trechos dele estao no indice.

    Legislacao usa o metadado "arquivo". A jurisprudencia nao guarda o CSV de origem, entao cada processo
    e atribuido ao CSV de base/cjf que o contem (o ultimo, se houver repetidos)."""
    chroma = pasta_do_chroma(pasta_indice)
    resultado: dict[str, dict] = {}
    legislacao_lida = colecao_do_indice(chroma, "legislacao").get(include=["metadatas"])
    for nome, trechos in Counter(meta.get("arquivo", "") for meta in legislacao_lida["metadatas"]).items():
        resultado[nome or "(sem arquivo)"] = {"fonte": "legislacao", "trechos": trechos}
    jurisprudencia_lida = colecao_do_indice(chroma, "cjf").get(include=["metadatas"])
    por_processo = Counter(meta["doc_id"] for meta in jurisprudencia_lida["metadatas"])
    donos = donos_da_jurisprudencia(config)
    for doc_id, trechos in por_processo.items():
        dono = donos.get(doc_id, OUTROS_CJF)
        resultado.setdefault(dono, {"fonte": "cjf", "trechos": 0})["trechos"] += trechos
    return resultado


def calcular_diferencas(no_indice: set[str], na_base: set[str], marcados: set[str]) -> tuple[list[str], list[str]]:
    """O que retirar (esta no indice e foi desmarcado) e o que incluir (nao esta no indice, esta em base/ e foi marcado)."""
    retirar = sorted(nome for nome in no_indice if nome not in marcados and nome != OUTROS_CJF)
    incluir = sorted(nome for nome in marcados if nome not in no_indice and nome in na_base)
    return retirar, incluir


def documentos_do_arquivo(config: dict, arquivo: ArquivoBase) -> list[Documento]:
    if arquivo.fonte == "cjf":
        return list({documento.doc_id: documento for documento in cjf.ler_csv(arquivo.caminho)}.values())
    fontes = legislacao.carregar_fontes(Path(config["caminhos"]["base_juridica"]))
    return [legislacao.ler_arquivo(arquivo.caminho, fontes)]


def estimar(config: dict, arquivos: list[ArquivoBase]) -> dict[str, dict]:
    """Documentos, trechos e caracteres que a inclusao de cada arquivo geraria, sem chamar o embedding."""
    estimativa = {}
    for arquivo in arquivos:
        divisor = criar_divisor(arquivo.fonte, config)
        documentos = documentos_do_arquivo(config, arquivo)
        tamanhos = [len(chunk.page_content) for documento in documentos for chunk in chunks_de(documento, divisor)]
        estimativa[arquivo.nome] = {
            "fonte": arquivo.fonte,
            "documentos": len(documentos),
            "chunks": len(tamanhos),
            "caracteres": sum(tamanhos),
        }
    return estimativa


def copiar_indice(origem: Path, destino: Path) -> None:
    """Copia a pasta do indice. O banco e copiado pela API de backup do SQLite, que e segura mesmo com o original em uso."""
    origem = pasta_do_chroma(origem)
    if destino.exists():
        raise FileExistsError(f"já existe {destino}")
    shutil.copytree(origem, destino, ignore=shutil.ignore_patterns("chroma.sqlite3", "chroma.sqlite3-*"))
    banco_origem = f"file:{(origem / 'chroma.sqlite3').as_posix()}?mode=ro"
    with closing(sqlite3.connect(banco_origem, uri=True)) as leitura, closing(
        sqlite3.connect(destino / "chroma.sqlite3")
    ) as gravacao:
        leitura.backup(gravacao)


def liberar_clientes() -> None:
    """No Windows o Chroma mantem os arquivos abertos; soltar os clientes deixa apagar a copia parcial."""
    try:
        from chromadb.api.shared_system_client import SharedSystemClient

        SharedSystemClient.clear_system_cache()
    except Exception:
        pass


def apagar_ids(colecao: Chroma, ids: list[str]) -> int:
    for lote in batched(ids, LOTE_APAGAR):
        colecao.delete(ids=list(lote))
    return len(ids)


def retirar_arquivo(config: dict, pasta: Path, nome: str, no_indice: dict[str, dict]) -> int:
    """Apaga da copia os trechos de um arquivo. Devolve quantos trechos saíram."""
    if nome not in no_indice or nome == OUTROS_CJF:
        raise ValueError(f"{nome} não está no índice de origem")
    colecao = colecao_do_indice(pasta, no_indice[nome]["fonte"])
    lidos = colecao.get(include=["metadatas"])
    if no_indice[nome]["fonte"] == "legislacao":
        ids = [i for i, meta in zip(lidos["ids"], lidos["metadatas"]) if meta.get("arquivo") == nome]
    else:
        donos = donos_da_jurisprudencia(config)
        ids = [i for i, meta in zip(lidos["ids"], lidos["metadatas"]) if donos.get(meta["doc_id"]) == nome]
    return apagar_ids(colecao, ids)


def preparar_inclusao(config: dict, pasta: Path, arquivo: ArquivoBase) -> list:
    """Trechos novos de um arquivo. Na copia, apaga antes o que ele vai substituir; devolve os trechos a gravar."""
    colecao = colecao_do_indice(pasta, arquivo.fonte)
    documentos = documentos_do_arquivo(config, arquivo)
    divisor = criar_divisor(arquivo.fonte, config)
    lidos = colecao.get(include=["metadatas"])
    if arquivo.fonte == "legislacao":
        if any(meta.get("arquivo") == arquivo.nome for meta in lidos["metadatas"]):
            raise ValueError(f"{arquivo.nome} já está no índice")
        if any(meta.get("doc_id") == documentos[0].doc_id for meta in lidos["metadatas"]):
            return []  # mesmo texto ja indexado sob outro arquivo; a construcao completa tambem o ignoraria
    else:
        processos = {documento.doc_id for documento in documentos}
        apagar_ids(colecao, [i for i, meta in zip(lidos["ids"], lidos["metadatas"]) if meta["doc_id"] in processos])
    return [chunk for documento in documentos for chunk in chunks_de(documento, divisor)]


def derivar(
    config: dict,
    pasta_origem: Path,
    pasta_destino: Path,
    retirar: list[str],
    incluir: list[str],
    embedder: Embeddings | None = None,
    ao_avancar: Callable[[int, int, str], None] = sem_progresso,
) -> dict[str, dict[str, int]]:
    """Cria pasta_destino como copia de pasta_origem, tira os arquivos de `retirar` e poe os de `incluir`.

    `config` traz os parametros (chunk, sobreposicao e embedding) do indice de origem. Se algo falhar,
    a copia parcial e apagada e o indice de origem continua intacto."""
    if set(retirar) & set(incluir):
        raise ValueError("um arquivo não pode ser retirado e incluído ao mesmo tempo")
    if not retirar and not incluir:
        raise ValueError("nenhuma alteração pedida")
    base = arquivos_da_base(config)
    desconhecidos = [nome for nome in incluir if nome not in base]
    if desconhecidos:
        raise ValueError("arquivos que não estão em base/: " + ", ".join(desconhecidos))
    no_indice = inspecionar(config, pasta_origem)
    ausentes = [nome for nome in retirar if nome not in no_indice or nome == OUTROS_CJF]
    if ausentes:
        raise ValueError("arquivos que não estão no índice de origem: " + ", ".join(ausentes))
    repetidos = [nome for nome in incluir if nome in no_indice]
    if repetidos:
        raise ValueError("arquivos que já estão no índice de origem: " + ", ".join(repetidos))
    copiar_indice(pasta_origem, pasta_destino)
    try:
        retirados = {nome: retirar_arquivo(config, pasta_destino, nome, no_indice) for nome in retirar}
        pendentes = [(base[nome], preparar_inclusao(config, pasta_destino, base[nome])) for nome in incluir]
        total = sum(len(chunks) for _, chunks in pendentes)
        incluidos = {}
        feitos = 0
        local = eh_hugging_face(config["modelos"]["embedding"])
        for arquivo, chunks in pendentes:
            if chunks:
                escolhido = embedder or obter_embedder(config, "search_document")
                colecao = colecao_do_indice(pasta_destino, arquivo.fonte, escolhido)
                for lote in batched(chunks, LOTE_EMBEDDING):
                    inicio = time.monotonic()
                    colecao.add_documents(list(lote))
                    if not local and embedder is None:
                        intervalo = sum(len(c.page_content) for c in lote) / CARACTERES_POR_SEGUNDO_EMBEDDING
                        time.sleep(max(0, intervalo - (time.monotonic() - inicio)))
                    feitos += len(lote)
                    ao_avancar(feitos, total, lote[-1].metadata["titulo"])
            incluidos[arquivo.nome] = len(chunks)
    except Exception:
        liberar_clientes()
        shutil.rmtree(pasta_destino, ignore_errors=True)
        raise
    return {"retirados": retirados, "incluidos": incluidos}


def medir_indice(pasta: Path) -> dict:
    """Estatisticas por fonte lidas do proprio indice: chunks, caracteres, tam_min, tam_mediana e tam_max."""
    chroma = pasta_do_chroma(pasta)
    medidas = {}
    for fonte in COLECOES:
        textos = colecao_do_indice(chroma, fonte).get(include=["documents"])["documents"]
        tamanhos = [len(texto) for texto in textos]
        medidas[fonte] = {
            "chunks": len(tamanhos),
            "caracteres": sum(tamanhos),
            "tam_min": min(tamanhos, default=0),
            "tam_mediana": statistics.median(tamanhos) if tamanhos else 0,
            "tam_max": max(tamanhos, default=0),
        }
    return medidas
