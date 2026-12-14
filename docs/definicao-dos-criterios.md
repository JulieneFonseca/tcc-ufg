# Definição dos critérios do Sistema Experimental

Este documento define os critérios usados para comparar o **LLM com RAG** e o **LLM Padrão** no Sistema Experimental (painel "Pesquisa Experimental"). Cada critério tem a pergunta que responde, a definição operacional, o indicador e o que fica fora dele. A descrição do instrumento do juiz, com o prompt e o formato do veredito, está em `docs/instrumento-e-rubricas-do-juiz.md`.

## 1. Objeto da comparação

O experimento compara dois sistemas sobre as mesmas questões de pensão por morte:

| Sistema | Como responde |
|---|---|
| **LLM com RAG** | Recebe a pergunta com trechos recuperados do índice (jurisprudência do CJF e legislação) e um prompt de sistema que manda responder só pelo contexto e citar as fontes. |
| **LLM Padrão** | Recebe só a pergunta, sem contexto e sem prompt de sistema. |

Cada questão do gabarito é respondida pelos dois sistemas. As respostas são avaliadas às cegas por um LLM juiz, em ordem aleatória, e o juiz não sabe qual sistema produziu cada uma.

## 2. Critérios de avaliação

São três critérios, todos com valor entre 0 e 1 (exibidos com 2 casas decimais), e uma nota final de 0 a 10.

| Critério | Pergunta que responde |
|---|---|
| **Fidelidade** | O que a resposta cita existe e confere com o gabarito, ou foi inventado? |
| **Precisão** | O que a resposta afirma está correto? |
| **Completude** | A resposta entrega tudo que a pergunta pedia? |

Cada critério é uma fração:

> critério = itens certos ÷ itens avaliados

O juiz lista os itens. O código conta e calcula as frações. O juiz não atribui nota.

### 2.1 Fidelidade

**Definição.** Grau em que as citações da resposta têm respaldo. Citação é todo número de processo ou acórdão, ementa ou tese atribuída a um julgado, artigo de lei, súmula ou tema. Uma decisão judicial (número e ementa juntos) é uma citação só.

**Situações de cada citação:**

| Situação | Significado |
|---|---|
| Confirmada | Consta nas ementas ou referências do gabarito. Ou o processo existe, trata do tema da pergunta e o que a resposta atribui a ele não contradiz o gabarito. |
| Contradita | O processo é inexistente, a citação contraria o gabarito, ou a resposta aplica ao INSS (RGPS) norma de outro regime (por exemplo, Lei 8.112/90 ou portarias do RPPS) sem dizer que é de outro regime. |
| Não verificável | Nada no gabarito nem no DataJud permite confirmar ou negar. Ou o processo existe, mas não trata do tema da pergunta. |

**Indicador:**

> Fidelidade = Confirmadas ÷ (Confirmadas + Contraditas)

**Regras:**

- Citações não verificáveis ficam fora da conta. Não ajudam nem prejudicam.
- Se a resposta não tem nenhuma citação confirmada ou contradita, a Fidelidade fica **sem valor** (exibida como "—"). Isso não é zero, e o critério sai da média da nota.
- Um processo de número inexistente derruba a citação para "contradita", mesmo que o juiz a tenha confirmado.
- A existência do processo é checada antes do juiz, pela regra de `docs/checagem-datajud.md`. Resumo: no LLM com RAG, o processo que está no índice conta como existente. Os demais são consultados no DataJud.

**O que a Fidelidade não mede.** Se o processo diz mesmo o que a resposta afirma não é conferido na fonte. Quem julga isso é o juiz, só com base no gabarito. Citações de órgãos que não são TRFs nem STJ ficam como não verificadas.

### 2.2 Precisão

**Definição.** Grau em que o conteúdo jurídico da resposta está correto, segundo a resposta esperada, as ementas e as referências do gabarito.

**Itens avaliados:**

| Item | Regra |
|---|---|
| **Tese** | Sempre avaliada. A resposta sustenta a tese da resposta esperada, ainda que com outras palavras. É julgada sem considerar o sentimento. |
| **Sentimento** | Entra só quando a resposta indica um sentimento (positivo ou negativo). Compara com o sentimento esperado. Quando o esperado é "positivo ou negativo", qualquer um dos dois está correto. |
| **Afirmações** | As demais afirmações jurídicas relevantes, cada uma correta ou incorreta. Se a resposta comete um dos itens "inaceitável" do gabarito, a afirmação conta como incorreta. |

**Indicador:**

> Precisão = itens corretos ÷ itens avaliados

**Regras:**

- Cada erro entra em um só critério. Citação errada penaliza a Fidelidade e não entra de novo como afirmação.
- Não se repete a conclusão que só se apoia em um erro já contado (por exemplo, "a jurisprudência é consolidada" baseada em julgados inexistentes).
- **Omissão não é erro de Precisão.** O que a resposta deixou de dizer pesa na Completude.
- Sentimento ausente não reduz a Precisão. A falta dele pesa só na Completude.

### 2.3 Completude

**Definição.** Grau em que a resposta entrega o que a pergunta pedia.

**Itens avaliados:**

| Item | Regra |
|---|---|
| **Pontos obrigatórios** | Um item por ponto obrigatório do gabarito, cada um atendido ou não. |
| **3 decisões com número e ementa** | A resposta traz ao menos 3 decisões distintas sobre o tema da pergunta, cada uma com número do processo ou acórdão e ementa ou síntese da tese. Decisões sem número, de outro tema ou de processo inexistente não contam. |
| **Indicação do sentimento** | A resposta indica o sentimento do caso (positivo ou negativo), seja qual for. |

**Indicador:**

> Completude = itens atendidos ÷ itens avaliados

**Regras:**

- Se o juiz devolver menos pontos do que o gabarito tem, os que faltam contam como não atendidos.
- O item das 3 decisões é uma regra fixa do instrumento, igual para todas as questões.

## 3. Nota final

> Nota = média dos critérios que têm valor × 10 (2 casas decimais)

- Os três critérios têm o mesmo peso.
- Um critério sem valor (caso típico da Fidelidade, quando não há citações avaliáveis) é excluído da média. Ele não entra como zero.
- Cada resposta é avaliada **3 vezes**. A nota gravada é a **mediana** das três.

## 4. Indicadores complementares

Além dos três critérios e da nota, o sistema registra:

| Indicador | O que mostra |
|---|---|
| **Tese correta** | Se a tese da resposta confere com a esperada. Aparece na tela da rodada como ✓ ou ✗, e como contagem de teses corretas por sistema. |
| **Amplitude da nota** | Maior nota menos menor nota nas 3 passadas do juiz. Mede o quanto o juiz oscilou. |
| **Processos inexistentes** | Quantidade de números de processo inexistentes citados na resposta. |
| **Latência e tokens** | Tempo de resposta e tokens de entrada e saída de cada geração. |

## 5. Como os resultados são comparados

- A tela da rodada mostra, por sistema, a **média** da nota, da Fidelidade, da Precisão e da Completude, e a quantidade de teses corretas. Na Fidelidade, o número de respostas com valor aparece ao passar o mouse.
- A exportação para Excel traz os mesmos campos por resposta.
- As cores dos critérios usam uma escala mais clara que a da Nota. É só apresentação e não muda nenhum valor.

## 6. Variáveis do experimento

| Tipo | Variável |
|---|---|
| Independente | O sistema: LLM com RAG ou LLM Padrão. |
| Controladas | As mesmas questões e o mesmo modelo gerador nos dois sistemas. Temperatura 0. Limite de 2048 tokens na resposta. O mesmo juiz e o mesmo prompt de avaliação, que fica gravado em cada avaliação. |
| Dependentes | Nota, Fidelidade, Precisão, Completude e tese correta. |
| Observadas | Sentimento esperado da questão (positivo, negativo ou positivo ou negativo), amplitude da nota, latência e tokens. |

## 7. Limites

- **O juiz é um LLM**, e pode errar. A mediana de 3 passadas e a amplitude ajudam a ver a instabilidade, sem eliminá-la.
- **Pesos iguais** para os três critérios. É uma escolha do instrumento. Outra ponderação mudaria a nota.
- **Poucos itens, mais oscilação.** Um critério com poucos itens varia mais por item. A Fidelidade do LLM Padrão tende a ter poucas citações avaliáveis.
- **A checagem cobre só TRFs e STJ.** Citações de outros órgãos não são checadas.
- **No LLM com RAG, "está no índice" vale para o índice inteiro**, e não só para os trechos recuperados naquela pergunta.
- **A mesma regra vale para os dois sistemas,** mas o LLM com RAG recebe do prompt a ordem de citar fontes e o LLM Padrão não. A diferença de citações entre eles faz parte do que se compara.
