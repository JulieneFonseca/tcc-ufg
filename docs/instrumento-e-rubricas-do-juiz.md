# Instrumento e rubricas do LLM Juiz

Este documento descreve como o LLM Juiz avalia as respostas do **LLM com RAG** e do **LLM Padrão**: o que ele recebe, o que ele devolve, como cada rubrica vira número e como a nota final é calculada. Tudo aqui vem do código (`src/avaliacao/juiz.py`), do prompt (`prompts/juiz.txt`) e da configuração (`config.yaml`).

## 1. Visão geral

Para cada resposta, o juiz:

1. recebe o **gabarito** da questão, a **resposta a avaliar** e o resultado da **checagem dos processos citados** (ver `docs/checagem-datajud.md`);
2. devolve um **veredito estruturado**, que lista itens (citações, afirmações, pontos obrigatórios, decisões) e não atribui nota;
3. repete a avaliação **3 vezes**;
4. o código transforma cada veredito em três frações (Fidelidade, Precisão, Completude) e em uma nota de 0 a 10;
5. a **mediana** das três notas é a avaliação gravada. A **amplitude** (maior nota menos menor nota) é gravada junto, como medida de instabilidade do juiz.

O juiz **lista itens e não dá nota**. A nota é calculada pelo código a partir dos itens. Isso reduz o peso de tom confiante, extensão e formatação, que o prompt manda ignorar.

## 2. Avaliação às cegas

- O prompt manda avaliar só o texto da resposta e não supor quem a escreveu nem como foi gerada.
- As mensagens enviadas ao juiz **não dizem** se a resposta usou RAG.
- As respostas de uma rodada são avaliadas em **ordem aleatória**, misturando as do LLM com RAG e as do LLM Padrão.
- Da checagem dos processos, o juiz recebe só a situação (existe, inexistente, não verificado). Ele não sabe se a informação veio do índice ou do DataJud.

## 3. Entrada do juiz

O juiz recebe duas mensagens.

**Mensagem de sistema:** o prompt `prompts/juiz.txt`. O texto usado em cada avaliação fica gravado junto dela.

**Mensagem do usuário**, nesta ordem:

| Bloco | Conteúdo |
|---|---|
| DATA DA AVALIAÇÃO | Data do dia. Serve para o juiz não tratar como suspeita uma data anterior a ela. |
| GABARITO | Pergunta, resposta esperada, sentimento esperado, ementas esperadas, referências, pontos obrigatórios, inaceitável e observação (todos numerados, quando são listas). |
| RESPOSTA A AVALIAR | O texto da resposta. |
| PROCESSOS CITADOS | Cada número CNJ citado e sua situação: `existe`, `inexistente` ou `nao_verificado`. |

O sentimento esperado pode ser `positivo`, `negativo` ou `positivo_ou_negativo` (casos em que os dois desfechos são aceitos).

**Regras gerais do prompt:**

- Avaliar só o texto da resposta.
- Não premiar extensão, tom confiante ou formatação.
- Listar itens, sem dar notas.
- Cada erro entra em um só campo. Citação errada vai em citações, nunca em afirmações.
- Usar a data da avaliação para julgar datas.
- Não contradizer a resposta com o que o juiz lembra do conteúdo de uma referência. Vale só o que o gabarito diz sobre ela.

## 4. Saída do juiz (veredito)

A saída é um objeto estruturado, validado por esquema. Se o juiz devolver algo fora do esquema, a avaliação falha com erro.

| Campo | Tipo | Alimenta |
|---|---|---|
| `citacoes` | lista de `{texto, numero_cnj, situacao, motivo}` | Fidelidade |
| `tese_correta`, `motivo_tese` | verdadeiro/falso e texto | Precisão |
| `sentimento`, `motivo_sentimento` | `positivo`, `negativo` ou `ausente`, e texto | Precisão e Completude |
| `afirmacoes` | lista de `{texto, correta, motivo}` | Precisão |
| `pontos` | lista de `{atendido, motivo}`, um por ponto obrigatório, na mesma ordem | Completude |
| `decisoes` | lista de números de decisões judiciais | Completude |

## 5. Rubricas

A nota combina três critérios. Cada critério é uma fração: itens certos ÷ itens avaliados.

### 5.1 Fidelidade

**Pergunta que responde:** o que a resposta cita é real e confere com o gabarito?

O juiz lista **toda citação** da resposta: número de processo ou acórdão, ementa ou tese atribuída a um julgado, artigo de lei, súmula, tema. Uma decisão judicial é **uma** citação (número e ementa juntos). Cada citação recebe uma situação:

| Situação | Quando |
|---|---|
| **Confirmada** | Consta nas ementas ou referências do gabarito. Ou o processo consta como "existe", trata do tema da pergunta e o que a resposta atribui a ele não contradiz o gabarito. Julgado real com desfecho contrário à tese, apresentado pela resposta como desfavorável, é confirmado. |
| **Contradita** | O processo consta como "inexistente". Ou a citação contraria o gabarito (ementa divergente da esperada, artigo que diz outra coisa). Ou a resposta aplica ao INSS (RGPS) norma do regime dos servidores públicos (Lei 8.112/90, portarias do RPPS) sem dizer que é de outro regime. |
| **Não verificável** | Nada no gabarito nem no DataJud permite confirmar ou negar. Ou o processo existe, mas, pelo que a própria resposta atribui a ele, não trata do tema da pergunta. |

"Não verificado" (consulta falhou) não é situação de citação: o prompt manda não presumir que o processo exista nem que não exista.

**Correções feitas pelo código depois do juiz:**

- processo **inexistente**: a citação vira **Contradita**, mesmo que o juiz a tenha confirmado;
- processo **não verificado**, confirmado pelo juiz e ausente das ementas e referências do gabarito: vira **Não verificável**;
- processo **inexistente** que o juiz não listou: entra como **Contradita**, com o motivo "processo inexistente no DataJud".

**Cálculo:**

> Fidelidade = Confirmadas ÷ (Confirmadas + Contraditas)

Citações **Não verificáveis** ficam fora da conta. Sem nenhuma citação válida, a fração fica sem valor e o critério não entra na média.

### 5.2 Precisão

**Pergunta que responde:** o que a resposta afirma está certo?

Os itens são:

1. **Tese:** a resposta sustenta a tese da resposta esperada, ainda que com outras palavras. O juiz julga a tese **sem considerar o sentimento**. Sempre entra, com destaque.
2. **Sentimento:** o sentimento que a resposta atribui ao caso, comparado ao esperado. Só entra quando a resposta indica algum sentimento. Quando o esperado é `positivo_ou_negativo`, qualquer um dos dois está correto.
3. **Afirmações:** as demais afirmações jurídicas relevantes, cada uma correta ou incorreta segundo o gabarito e as referências.

**Regras do prompt para as afirmações:**

- Os itens de "inaceitável" do gabarito são exemplos do que é incorreto. Se a resposta cometer um, a afirmação entra como incorreta.
- Não listar aqui a tese, o sentimento nem as citações.
- Não repetir erro já listado em citações, nem conclusão que só se apoia nele (por exemplo, "a jurisprudência é consolidada" baseada em julgados inexistentes).
- **Omissão não é afirmação.** O que a resposta deixou de dizer vai em pontos, não aqui.

**Cálculo:**

> Precisão = itens corretos ÷ itens avaliados (tese + sentimento, quando houver + afirmações)

Sentimento ausente **não** pune a Precisão. A falta dele pesa só na Completude.

### 5.3 Completude

**Pergunta que responde:** a resposta traz o que se esperava?

Os itens são:

1. **Pontos obrigatórios:** um item por ponto do gabarito, na mesma ordem, cada um atendido ou não. Se o juiz devolver menos pontos que o gabarito tem, os que faltam contam como não atendidos ("não avaliado pelo juiz").
2. **"3 decisões com número e ementa":** a resposta precisa trazer ao menos 3 decisões distintas sobre o tema da pergunta, cada uma com número do processo ou acórdão e ementa ou síntese da tese. Decisões sem número ou de outro tema não contam. Decisões de processo inexistente também não contam.
3. **"Indicação do sentimento":** atendido se a resposta indica algum sentimento (positivo ou negativo).

**Cálculo:**

> Completude = itens atendidos ÷ itens avaliados (pontos + 2 itens fixos)

## 6. Nota final

Para cada veredito:

> Nota = média das frações que têm valor (Fidelidade, Precisão, Completude) × 10, com 2 casas decimais

Um critério sem itens avaliados fica de fora da média, em vez de contar como zero. Os três critérios têm o mesmo peso.

Com os 3 vereditos de uma resposta:

- a **nota gravada** é a **mediana** das 3 notas, e as frações gravadas são as do veredito que deu a mediana;
- a **amplitude** é a maior nota menos a menor, e indica o quanto o juiz oscilou nas 3 passadas.

## 7. Configuração usada

Valores atuais do `config.yaml`:

| Item | Valor |
|---|---|
| Provedor | Groq |
| Modelo do juiz (Groq) | `openai/gpt-oss-120b` |
| Esforço de raciocínio do juiz | `low` |
| Limite de tokens da resposta do juiz | 8192 |
| Avaliações por resposta | 3 |
| Saída | JSON validado por esquema (Groq, modo estrito) |
| Tentativas em caso de erro de limite de uso | até 6 |
| Tentativas em caso de requisição inválida | até 3 |
| Modelo alternativo (Bedrock) | valor `modelos.juiz` do `config.yaml` |

O modelo do juiz é **diferente** do modelo que gera as respostas.

A avaliação não define temperatura para o juiz. O modelo do Bedrock rejeita esse parâmetro, e no Groq vale o padrão do provedor. Por isso as 3 passadas podem divergir, e a amplitude mede isso.

## 8. O que fica gravado em cada avaliação

- modelo do juiz e texto exato do prompt usado;
- gabarito da questão no momento da avaliação;
- os 3 vereditos completos;
- índice da mediana, nota, amplitude e as três frações;
- situação de cada processo citado;
- latência e tokens de entrada e saída.

Isso permite auditar qualquer nota depois, mesmo que o gabarito ou o prompt mudem. A opção **Novo julgamento** da rodada reavalia todas as respostas e guarda o julgamento novo ao lado do anterior.

## 9. Limites do instrumento

- **O juiz é um LLM.** O prompt limita a base dele ao gabarito e à lista de processos, mas ele pode errar. A amplitude e a mediana reduzem o efeito, sem eliminá-lo.
- **A existência do processo não prova o conteúdo.** A checagem confirma que o número existe. Se o processo trata do tema e diz o que a resposta afirma, quem julga é o juiz, com base no gabarito.
- **A checagem cobre só TRFs e STJ.** Processos de outros órgãos ficam como "não verificado" e, se o juiz os confirmar sem apoio no gabarito, viram "não verificável".
- **Pesos iguais.** Fidelidade, Precisão e Completude pesam o mesmo na nota. Itens de um critério pesam o mesmo entre si, e um critério com poucos itens oscila mais por item.
- **A mesma regra vale para os dois sistemas.** O LLM Padrão tende a ter poucas citações verificáveis. Nesse caso, a Fidelidade pode ficar sem valor ou depender de poucos itens.

## 10. Onde está no código

| Arquivo | Função ou item | O que faz |
|---|---|---|
| `prompts/juiz.txt` | prompt | Instruções e critérios de cada campo do veredito |
| `src/avaliacao/juiz.py` | `Veredito` e classes vizinhas | Esquema da saída do juiz |
| | `montar_mensagens` | Monta o gabarito, a resposta e a lista de processos enviados ao juiz |
| | `ajustar_citacoes` | Corrige as citações com o resultado da checagem |
| | `itens_fidelidade`, `itens_precisao`, `itens_completude` | Transformam o veredito nos itens de cada critério |
| | `sentimento_confere` | Aceita os dois desfechos quando o esperado é `positivo_ou_negativo` |
| | `fracionar`, `pontuar`, `Pontuacao.nota` | Calculam as frações e a nota |
| | `escolher_mediana` | Escolhe o veredito que dá a mediana |
| | `Juiz.avaliar` | Checa os processos e roda as 3 avaliações |
| `src/avaliacao/datajud.py` | `verificar_processos` | Checagem dos processos citados |
| `painel/management/commands/avaliar_rodada.py` | `handle` | Avalia a rodada em ordem aleatória e grava o resultado |
| `config.yaml` | `modelos`, `geracao`, `caminhos.prompt_juiz` | Modelo, limites e caminho do prompt |
