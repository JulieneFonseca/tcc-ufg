# Funcionalidades do sistema Pesquisa Experimental

O sistema é um painel web (Django) para comparar as respostas do **LLM com RAG** e do **LLM Padrão** sobre pensão por morte, e avaliá-las com um **LLM juiz**. O menu lateral tem três grupos: **Testes do RAG**, **Avaliação** e **Configuração**.

| Grupo | Telas |
|---|---|
| Testes do RAG | Busca semântica, Comparar, Histórico |
| Avaliação | Gabarito, Rodadas |
| Configuração | Índices, Padrão do projeto, Normas, Modelos, Juiz |

Além delas há a tela **Início**, aberta pelo nome "Pesquisa Experimental" no topo do menu.

---

## 1. Início

- Atalhos para **Busca semântica** e **Comparar**.
- Lista das **5 últimas execuções** (data, pergunta, temperatura e latência), cada uma com link para o detalhe.

---

## 2. Testes do RAG

### 2.1 Busca semântica

Mostra o que o recuperador encontra para uma pergunta, **sem chamar o LLM** (sem custo de geração).

- Você escreve a pergunta e escolhe um dos índices prontos.
- O sistema busca os candidatos de jurisprudência e de legislação, reordena pelo rerank e mostra **todos os trechos em ordem de relevância**.
- Os trechos que seriam enviados ao modelo ficam marcados como **escolhidos**, conforme o número de trechos enviados (`top_k`) e o piso por fonte.
- Se não houver índice pronto, a tela avisa. Erros de acesso a modelos aparecem com diagnóstico.

### 2.2 Comparar

Roda a **mesma pergunta** em **2 ou 3 colunas** (A, B e C), cada uma com seus próprios ajustes, e mostra as respostas lado a lado.

- Cada coluna pode ser ativada ou não, e precisam estar ativas **ao menos duas**.
- Ajustes por coluna: usar RAG ou não, índice, provedor (Bedrock ou Groq), modelo, raciocínio no Groq, temperatura, máximo de tokens, candidatos de jurisprudência e de legislação, trechos enviados ao modelo e piso por fonte.
- Com RAG, a coluna usa a cadeia de recuperação e geração (com o índice escolhido). Sem RAG, envia só a pergunta.
- Os ajustes são validados: os trechos enviados não podem superar a soma dos candidatos, e o dobro do piso não pode superar os trechos enviados.
- Cada execução fica **gravada no Histórico**, com a resposta, os trechos usados, os ajustes, os tokens e a latência.
- Uma coluna com erro mostra o diagnóstico sem derrubar as outras.

### 2.3 Histórico

- Lista as execuções registradas (50 por página): data, pergunta, índice (ou **LLM Padrão**, quando não houve RAG), temperatura e latência.
- O **detalhe** de cada execução mostra a pergunta, a resposta, os trechos recuperados, os ajustes usados e as métricas (latência e tokens).

---

## 3. Avaliação

### 3.1 Gabarito

O gabarito é o conjunto de **questões** com a resposta esperada. Cada questão tem: código, número, título, sentimento esperado, pergunta, resposta esperada, ementas esperadas, referências, pontos obrigatórios, itens inaceitáveis e observação.

- **Lista** de questões, com título e sentimento esperado.
- **Nova questão**, **editar** e **excluir**. As listas (ementas, referências, pontos e inaceitáveis) são editadas com um item por linha.
- O sentimento esperado pode ser **Positivo**, **Negativo** ou **Positivo ou negativo**. No último caso, o juiz aceita qualquer um dos dois como correto.

**Importar do Word.** O botão **Importar**, ao lado de "Nova questão", cadastra questões a partir do documento de mapeamento (`.docx`).

1. Você envia o arquivo e clica em **Ler documento**.
2. A **prévia** mostra cada questão como nova ou já cadastrada, com as contagens de ementas, referências, pontos e inaceitáveis, além de avisos e erros.
3. Se já houver questões cadastradas, você escolhe **Importar tudo e sobrescrever** (pede confirmação) ou **Importar só as novas**.

Regras da importação:

- Reconhece o título `Questão 01 – Tema` e as seções Pergunta, Resposta esperada, Modelos de Ementas esperadas, Referência, Pontos obrigatórios, Inaceitável e Observação.
- A quebra de linha manual (Shift+Enter) separa o texto como outro parágrafo.
- Se a frase de sentimento cita positivo e negativo, grava "Positivo ou negativo".
- Se o número de uma questão já pertence a outra, a importação é bloqueada.
- A gravação é **tudo ou nada**: havendo erro no documento, nada é salvo.
- Sobrescrever pode afetar execuções ligadas às questões existentes, e a prévia informa quantas são.

### 3.2 Rodadas

Uma **rodada** responde as questões escolhidas do gabarito com os **dois sistemas** e depois as avalia com o juiz.

**Criar uma rodada**

- Você escolhe o **índice** usado no RAG e as **questões** (todas vêm marcadas por padrão).
- A rodada grava a **configuração vigente** do projeto naquele momento, e ela fica guardada com a rodada.
- Cada questão gera duas respostas (LLM com RAG e LLM Padrão). A rodada roda em segundo plano, e a tela se atualiza sozinha a cada 10 segundos enquanto executa.
- A lista mostra as rodadas da mais recente para a mais antiga, com a situação de cada uma.

**Tela da rodada**

- Cabeçalho com a situação, a data, o índice e quantas respostas já foram gravadas. Mostra também o erro, se houver, com as causas encadeadas.
- Botões **Configuração** (provedor, modelo, temperatura, parâmetros de recuperação, embedding e rerank usados) e **Prompt do juiz** (texto exato usado nas avaliações).
- **Mapa de avaliação:** uma linha por questão e, para cada sistema, **Nota**, **Fidelidade**, **Precisão**, **Completude** e **Tese** (✓ ou ✗). Mostra ainda a diferença de nota entre os sistemas (**Δ nota**) e uma linha de **Média** por sistema.
  - A Nota usa uma escala de cor. Os critérios usam a mesma escala em tom mais claro.
  - Célula hachurada: resposta sem citações verificáveis (Fidelidade sem valor).
- **Painel de detalhe** da questão selecionada, com abas:
  - **Pergunta**;
  - **Respostas** dos dois sistemas lado a lado, com latência, tokens e link para o detalhe da execução;
  - **Fidelidade**, **Precisão** e **Completude**, com os itens avaliados e o motivo de cada um;
  - filtro **Só falhas**.
- **Leitura por critério:** clicar no cabeçalho Fidelidade, Precisão ou Completude mostra aquele critério em **todas as questões**, com o resumo por sistema (acertos de total e distribuição das situações).

**Avaliar com o juiz**

- **Avaliar com o juiz** inicia a avaliação, em segundo plano, quando a rodada está concluída.
- **Avaliar as respostas pendentes** continua de onde parou, por exemplo depois de um limite de uso do provedor.
- **Novo julgamento** reavalia todas as respostas com o prompt e o modelo atuais, **sem apagar** os julgamentos anteriores. Os julgamentos ficam navegáveis (1º, 2º...).
- A avaliação é às cegas e em ordem aleatória, e o juiz não sabe qual sistema respondeu. Os critérios estão em `docs/definicao-dos-criterios.md`, e o instrumento do juiz em `docs/instrumento-e-rubricas-do-juiz.md`.

**Checagem dos processos citados.** Antes do juiz, cada número de processo (padrão CNJ) é conferido: dígito verificador, índice (só no LLM com RAG) e DataJud (TRFs e STJ). Detalhes em `docs/checagem-datajud.md`.

**Exportar para Excel.** Na lista de Rodadas, as rodadas avaliadas selecionadas viram uma planilha (aba `respostas`) com uma linha por resposta avaliada:

- questão, rodada, julgamento, pergunta, quem respondeu (RAG ou LLM) e resposta;
- tokens de entrada e de saída e latência;
- nota, Fidelidade, Precisão, Completude, tese correta e amplitude da nota;
- número de processos inexistentes;
- justificativa do juiz, com as falhas e seus motivos.

---

## 4. Configuração

### 4.1 Índices

O índice é a base vetorial (jurisprudência do CJF e legislação) usada pelo RAG.

- **Lista** com nome, situação (construindo, pronto etc.), tamanho do chunk, sobreposição, modelo de embedding e total de chunks. Mostra qual índice está **ativo**.
- **Ativar** troca o índice padrão do projeto (e o embedding correspondente). Os demais continuam guardados.
- **Novo índice:**
  - parâmetros: prefixo do nome, tamanho do chunk, sobreposição, modelo de embedding (Bedrock ou Hugging Face) e limite opcional de documentos por fonte;
  - **Estimar** mede os chunks e os caracteres por fonte e dá uma estimativa de tokens, **antes** de construir;
  - **Construir** roda em segundo plano, e a lista mostra o progresso (fonte, percentual e documento atual) e se atualiza sozinha.
- **Detalhe do índice:** navegação pelos chunks gravados (50 por página), com filtro por fonte (jurisprudência ou legislação) e por documento, mostrando o texto e os metadados de cada chunk.

### 4.2 Padrão do projeto

Os ajustes que valem como padrão para as rodadas e para o Comparar:

- **Provedor:** Bedrock ou Groq.
- **Modelos** de geração em cada provedor, com a lista de modelos do Groq para escolher.
- **Raciocínio no Groq**, **temperatura** (0 a 1) e **máximo de tokens**.
- **Recuperação:** candidatos de jurisprudência, candidatos de legislação, trechos enviados ao modelo e piso por fonte, com as mesmas validações do Comparar.
- **Credenciais:** grava a chave da API do Groq no `.env`, sem mostrá-la na tela.
- **Testar modelos:** verifica, um a um, o acesso aos modelos em uso e mostra o diagnóstico de cada um.

### 4.3 Normas

Cadastro das normas de legislação, gravado em `base/juridica/fontes.yaml`. A construção de um índice lê esse arquivo para dar nome, URL e data de captura a cada HTML.

- **Tabela editável** com uma linha por norma: arquivo, regime (RGPS ou RPPS), norma, URL de origem e data de captura. O **nome do arquivo é a chave** da norma e não pode ser editado.
- **Situação** de cada linha: *cadastrada*, *arquivo ausente* (consta no cadastro, mas o HTML não está em `base/juridica` e a norma não entra no índice) ou *sem cadastro* (o HTML existe, mas faltam os dados e a construção do índice dá erro).
- **Remover do cadastro:** botão que aparece só nas linhas com *arquivo ausente*. Tira a entrada do `fontes.yaml`, pede confirmação e não apaga nenhum arquivo. Normas que têm HTML em `base/juridica` não podem ser removidas por aqui.
- **Salvar cadastro** valida tudo antes de gravar: norma preenchida (até 200 caracteres), URL começando com `http://` ou `https://` e data no formato `AAAA-MM-DD`. Havendo erro em qualquer linha, nada é gravado. A versão anterior fica em `fontes.yaml.bak`.
- **Enviar HTML de uma norma nova:** o arquivo é gravado na pasta do regime escolhido e cadastrado de uma vez. O nome precisa ter só letras minúsculas sem acento, números e hífens (por exemplo `lei-8213-1991.html`), o arquivo precisa estar em UTF-8, ter até 20 MB e render ao menos 500 caracteres de texto. Se algo falhar, nada fica gravado.
- Mudanças no cadastro e arquivos novos valem só para **índices construídos depois**. Os índices prontos guardam o nome da norma como estava na construção.
- A jurisprudência não usa cadastro: os CSVs de `base/cjf` são lidos diretamente.

### 4.4 Modelos

Fichas dos modelos usados no projeto: papel de cada um (geração, juiz, embedding, rerank), fornecedor, descrição, identificadores por provedor e guia de acesso.

### 4.5 Juiz

- Modelo juiz no Bedrock e no Groq e o **raciocínio** do juiz no Groq.
- **Editor do prompt do juiz**, gravado em `prompts/juiz.txt`. Os campos do veredito são fixos, e a mudança no prompt vale para os próximos julgamentos.
- Cada avaliação guarda o texto do prompt e o modelo que a produziram.

---

## 5. Comandos de terminal

As telas acima chamam estes comandos em segundo plano, e eles também podem ser rodados à mão com `.venv\Scripts\python.exe manage.py <comando>`:

| Comando | O que faz |
|---|---|
| `construir_indice` | Constrói um índice. |
| `executar_rodada` | Responde as questões de uma rodada com os dois sistemas. |
| `avaliar_rodada` | Avalia as respostas de uma rodada com o juiz (`--novo` abre um novo julgamento). |
| `exportar_rodadas` | Exporta rodadas avaliadas. |
| `importar_gabarito` | Importa questões a partir do `docs/gabarito.json`. |

---

## 6. Executar

O arquivo `executar.bat` abre uma página de carregamento e sobe o servidor. A página entra no painel sozinha quando o servidor termina de iniciar, o que leva alguns minutos na primeira vez. O passo a passo de instalação está no `README.md`.
