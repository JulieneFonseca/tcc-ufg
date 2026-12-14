from functools import partial

from django.conf import settings
from django.core.management.base import BaseCommand

from painel.models import Indice
from src.configuracao import carregar_config
from src.ingestao.derivar_indice import derivar, medir_indice


def registrar_progresso(indice: Indice, feitos: int, total: int, documento: str) -> None:
    indice.progresso = {
        "fonte": "",
        "etapa": "",
        "feitos": feitos,
        "total": total,
        "percentual": feitos * 100 // total if total else 100,
        "documento": documento,
    }
    indice.save(update_fields=["progresso"])


class Command(BaseCommand):
    help = "Cria em pasta propria um indice derivado de outro, retirando ou incluindo arquivos da base"

    def add_arguments(self, parser):
        parser.add_argument("nome")

    def handle(self, *args, **opcoes):
        indice = Indice.objects.get(nome=opcoes["nome"])
        config = carregar_config(settings.RAG_CONFIG)
        try:
            origem = Indice.objects.get(nome=indice.origem)
            retirar = indice.alteracoes.get("retirar", [])
            incluir = indice.alteracoes.get("incluir", [])
            resultado = derivar(
                origem.config_aplicada(config),
                origem.pasta(config),
                indice.pasta(config),
                retirar,
                incluir,
                ao_avancar=partial(registrar_progresso, indice),
            )
            indice.estatisticas = medir_indice(indice.pasta(config))
            indice.alteracoes = {
                "retirar": retirar,
                "incluir": incluir,
                "trechos_retirados": resultado["retirados"],
                "trechos_incluidos": resultado["incluidos"],
            }
            indice.status = Indice.Status.PRONTO
        except Exception as erro:
            indice.status = Indice.Status.FALHOU
            indice.erro = str(erro)
        indice.save()
