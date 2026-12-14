import random

from django.conf import settings
from django.core.management.base import BaseCommand

from painel.models import Avaliacao, Rodada
from src.avaliacao.datajud import processos_do_indice
from src.avaliacao.juiz import Juiz, escolher_mediana, pontuar
from src.configuracao import carregar_config


class Command(BaseCommand):
    help = "Avalia com o modelo juiz, as cegas e em ordem aleatoria, as respostas ainda nao avaliadas da rodada"

    def add_arguments(self, parser):
        parser.add_argument("rodada", type=int)
        parser.add_argument("--novo", action="store_true", help="abre um novo julgamento e reavalia todas as respostas")

    def handle(self, *args, **opcoes):
        rodada = Rodada.objects.get(pk=opcoes["rodada"])
        julgamentos = rodada.julgamentos()
        julgamento = max(julgamentos, default=0) + 1 if opcoes["novo"] else max(julgamentos, default=1)
        pendentes = list(
            rodada.execucoes.filter(questao__isnull=False)
            .exclude(avaliacoes__julgamento=julgamento)
            .select_related("questao", "indice")
        )
        random.shuffle(pendentes)
        try:
            config = carregar_config(settings.RAG_CONFIG)
            juiz = Juiz(config)
            for numero, execucao in enumerate(pendentes, start=1):
                gabarito = execucao.questao.como_gabarito()
                # Com RAG, processos que estao no indice usado contam como existentes; sem RAG, tudo vai ao DataJud.
                na_base = (
                    processos_do_indice(str(execucao.indice.pasta(config))) if execucao.indice else frozenset()
                )
                julgado = juiz.avaliar(gabarito, execucao.resposta, na_base)
                pontuacoes = [pontuar(v, gabarito, julgado.processos) for v in julgado.vereditos]
                mediana = escolher_mediana(pontuacoes)
                notas = [pontuacao.nota for pontuacao in pontuacoes]
                escolhida = pontuacoes[mediana]
                Avaliacao.objects.create(
                    execucao=execucao,
                    julgamento=julgamento,
                    modelo=juiz.modelo,
                    prompt=juiz.prompt,
                    gabarito=gabarito,
                    vereditos=[v.model_dump() for v in julgado.vereditos],
                    mediana=mediana,
                    fidelidade=escolhida.fidelidade.valor,
                    precisao=escolhida.precisao.valor,
                    completude=escolhida.completude.valor,
                    amplitude=max(notas) - min(notas),
                    nota=escolhida.nota,
                    latencia_ms=julgado.latencia_ms,
                    tokens_entrada=julgado.tokens_entrada,
                    tokens_saida=julgado.tokens_saida,
                    processos=julgado.processos,
                )
                self.stdout.write(f"julgamento {julgamento}: avaliada {numero} de {len(pendentes)}")
            rodada.status_avaliacao = Rodada.StatusAvaliacao.CONCLUIDA
        except Exception as erro:
            rodada.status_avaliacao = Rodada.StatusAvaliacao.FALHOU
            rodada.erro_avaliacao = str(erro)
        rodada.save()
