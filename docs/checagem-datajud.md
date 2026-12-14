# Regra de checagem dos processos citados

Antes do juiz avaliar uma resposta, cada número de processo citado nela é conferido. O objetivo é descobrir se o processo existe de verdade ou se foi inventado pelo modelo. O resultado entra no critério **Fidelidade**.

## Quais números são conferidos

Só os números no padrão CNJ: `NNNNNNN-DD.AAAA.J.TR.OOOO`, como `5057432-10.2022.4.03.6301`.

- O número é reconhecido mesmo quando o modelo escreve com hífen especial (`‑`) ou outro tipo de traço.
- Um número repetido na mesma resposta é conferido uma vez só.
- Citações sem número CNJ, como artigos de lei e súmulas, não passam por esta checagem. Quem avalia essas citações é o juiz, comparando com o gabarito.

## Regra

Cada número recebe uma de três situações: **existe**, **inexistente** ou **não verificado**. A verificação segue esta ordem e para na primeira condição atendida:

| Ordem | Condição | Situação |
|---|---|---|
| 1 | O dígito verificador é inválido (cálculo módulo 97 da Resolução CNJ 65/2008) | **inexistente** |
| 2 | **Só para o LLM com RAG:** o processo está no índice usado na rodada | **existe** |
| 3 | O processo não é de TRF nem do STJ, ou não há chave do DataJud configurada | **não verificado** |
| 4 | O DataJud encontrou o processo | **existe** |
| 5 | O DataJud respondeu e não encontrou o processo | **inexistente** |
| 6 | A consulta ao DataJud falhou (rede, tempo esgotado, erro do servidor, busca incompleta) | **não verificado** |

### LLM com RAG e LLM Padrão

- **LLM com RAG:** primeiro procura o processo no índice da rodada (linha 2). Se estiver lá, não consulta o DataJud. Se não estiver, consulta.
- **LLM Padrão:** não usa o índice. Todo número com dígito válido é consultado direto no DataJud.

### Consulta ao DataJud

- É feita na API pública do CNJ, no endpoint do tribunal indicado pelo próprio número: `api_publica_trfN` para os TRFs e `api_publica_stj` para o STJ.
- Cada consulta é tentada até **3 vezes**, com espera crescente entre as tentativas.
- O resultado fica guardado durante a avaliação, para não consultar o mesmo processo duas vezes.
- Uma falha no DataJud **nunca interrompe a avaliação**: o processo só fica como não verificado.
- Quando o DataJud não encontra o processo, mas parte da busca dele falhou, o resultado não conta como "inexistente", porque ausência com falha não prova que o processo não existe.

## Como o resultado afeta a nota

1. O juiz recebe a lista de processos com a situação de cada um: existe, inexistente ou não verificado. Ele **não** fica sabendo se a informação veio do índice ou do DataJud. Assim não descobre qual resposta usou RAG, e a avaliação continua às cegas.
2. O juiz classifica cada citação como Confirmada, Contradita ou Não verificável, seguindo o prompt (`prompts/juiz.txt`).
3. Depois do juiz, o código corrige as citações:
   - processo **inexistente**: a citação vira **Contradita**, mesmo que o juiz a tenha confirmado;
   - processo **não verificado**, confirmado pelo juiz e ausente do gabarito: vira **Não verificável**;
   - processo **inexistente** que o juiz não listou: entra como **Contradita**, com o motivo "processo inexistente no DataJud".
4. **Fidelidade** = citações Confirmadas ÷ (Confirmadas + Contraditas). Citações **Não verificáveis** ficam fora da conta.

O resultado da checagem fica gravado em cada avaliação. A planilha do Excel mostra a quantidade de processos inexistentes de cada resposta.

## Limites da regra

- "Existe" confirma apenas que o processo existe. Se ele trata do tema e se diz o que a resposta afirma, quem julga é o juiz.
- No LLM com RAG, "está no índice" vale para o índice inteiro da rodada, e não só para os trechos recuperados naquela pergunta.
- Processos da Justiça Estadual, da Justiça do Trabalho, do STF e de outros ramos ficam como **não verificado**, porque só TRFs e STJ são consultados.
- Avaliações feitas antes desta regra só passam por ela com **Novo julgamento** na rodada.

## Onde está no código

| Arquivo | Função | O que faz |
|---|---|---|
| `src/avaliacao/datajud.py` | `extrair_numeros_cnj` | Acha os números CNJ na resposta e corrige os traços |
| | `digito_valido` | Confere o dígito verificador |
| | `alias_tribunal` | Escolhe o endpoint do DataJud pelo número |
| | `consultar_datajud` | Consulta a API, com novas tentativas |
| | `processos_do_indice` | Lê a lista de processos do índice da rodada |
| | `verificar_processos` | Aplica a regra da tabela acima |
| `src/avaliacao/juiz.py` | `ajustar_citacoes` | Corrige as citações do juiz com o resultado da checagem |
| `painel/management/commands/avaliar_rodada.py` | `handle` | Passa a lista do índice só para as respostas do LLM com RAG |

A chave da API fica em `DATAJUD_API_KEY`, no `.env`. O endereço da API fica em `datajud.url`, no `config.yaml`.
