# Construção do índice vetorial

O índice é a base que o **LLM com RAG** consulta para responder. Ele guarda os trechos de jurisprudência e de legislação, cada um com o seu vetor (embedding) e os seus metadados. Este documento explica como o índice é montado, quais programas participam e quais parâmetros foram usados.

## Visão geral

```mermaid
flowchart TD
    A["Painel: Configuração → Índices → Novo índice"] --> B["painel/views.py<br/>novo_indice"]
    B -->|"cadastra o índice no banco e<br/>inicia em segundo plano"| C["manage.py construir_indice &lt;nome&gt;<br/>painel/management/commands/construir_indice.py"]
    C --> D["src/ingestao/construir_indice.py<br/>construir (uma vez por fonte)"]
    D --> E["src/ingestao/cjf.py<br/>CSVs de base/cjf/"]
    D --> F["src/ingestao/legislacao.py<br/>HTMLs de base/juridica/"]
    E --> G["src/ingestao/modelo.py<br/>número CNJ, siglas e citação"]
    D --> H["Divisão em trechos<br/>RecursiveCharacterTextSplitter"]
    H --> I["Embedding<br/>BAAI/bge-m3 ou Cohere"]
    I --> J[("Chroma<br/>data/index/&lt;nome&gt;/chroma.sqlite3")]
```

## Programas envolvidos

| Etapa | Arquivo | Papel |
|---|---|---|
| Disparo | `painel/views.py`, função `novo_indice` | Recebe o formulário, cadastra o índice no banco e inicia a construção em segundo plano |
| Coordenação | `painel/management/commands/construir_indice.py` | Cria a pasta do índice, processa as duas fontes, grava o andamento e as estatísticas e marca o índice como pronto ou com falha |
| Construção | `src/ingestao/construir_indice.py` | Lê os documentos, divide em trechos, gera os vetores e grava no Chroma |
| Jurisprudência | `src/ingestao/cjf.py` | Lê os CSVs do CJF, filtra pelo tema e extrai a ementa |
| Legislação | `src/ingestao/legislacao.py` | Lê os HTMLs das normas e marca o texto revogado |
| Padronização | `src/ingestao/modelo.py` | Formata o número do processo, as siglas de tribunal e classe e a citação |
| Configuração | `config.yaml` e `Indice.config_aplicada` (`painel/models.py`) | Pastas, modelos e parâmetros, com os valores do índice cadastrado por cima dos do `config.yaml` |

## Passo a passo

### 1. Cadastro do índice

Na tela **Configuração → Índices → Novo índice**, você informa:

- **Prefixo**: o início do nome da pasta. O nome final recebe a data e a hora, por exemplo `indice-bge-m3-2026-11-13-08-53`;
- **Tamanho do chunk** e **Sobreposição**, em caracteres;
- **Modelo de embedding**: um identificador do Hugging Face (como `BAAI/bge-m3`) roda nesta máquina; um do Bedrock (como `cohere.embed-multilingual-v3`) usa a AWS;
- **Limite de documentos por fonte**: opcional, para testes. Vazio usa tudo.

O botão de estimativa mostra, antes de construir, quantos trechos e caracteres o índice terá e uma estimativa de tokens.

Ao confirmar, o painel grava o índice no banco com o status **construindo** e roda em segundo plano o comando `manage.py construir_indice <nome>`. A tela de Índices mostra o percentual e se atualiza sozinha.

### 2. Leitura da jurisprudência (`cjf.py`)

Fonte: `base/cjf/CJF2023.csv` a `CJF2026.csv`. Para cada linha do CSV:

1. **Descarta** decisões com menos de 500 caracteres.
2. **Extrai a ementa**: o texto entre o marcador "EMENTA" e o próximo "RELATÓRIO", "VOTO" ou "ACÓRDÃO", com até 6.000 caracteres. Sem o marcador, usa o começo do conteúdo da decisão, com até 2.500 caracteres. O trecho é marcado como `metodo_ementa: fallback`, e o prompt de geração trata esse caso como relato de caso, não como tese firmada.
3. **Filtra pelo tema**: só fica a ementa que cita, sem considerar acentos, algum destes termos: pensão, dependente, companheir(o/a), união estável, óbito, segurado, cônjuge ou viúv(o/a).
4. **Monta os metadados**: tribunal, turma, julgador, classe, número do processo, data de publicação e citação.

Quando o mesmo processo aparece mais de uma vez nos CSVs, fica a **última ocorrência**.

### 3. Padronização (`modelo.py`)

- **Número do processo**: parte dos CSVs traz o número CNJ como inteiro, sem os zeros à esquerda. O código completa os zeros quando o número tem de 16 a 19 dígitos e formata como `NNNNNNN-DD.AAAA.J.TR.OOOO`.
- **Tribunal**: "Primeira", "Segunda", "Terceira" e "Quarta" Região viram TRF-1 a TRF-4. Sem correspondência, fica "TRF nao identificado".
- **Classe**: extrai a sigla, como `ApCiv` para Apelação Cível.
- **Citação**: no formato `TRF-3, ApCiv 5057432-10.2022.4.03.6301, 30/10/2025`. É assim que o trecho aparece para o modelo.

### 4. Leitura da legislação (`legislacao.py`)

Fonte: os HTMLs de `base/juridica/` (pastas `rgps` e `rpps`), com os dados de cada norma em `base/juridica/fontes.yaml` (nome, endereço de origem e data da captura).

1. Pega só a área de conteúdo da página e remove scripts e estilos.
2. **Marca o texto revogado**: o que o Planalto mostra riscado recebe `[REVOGADO]` no início da linha. Riscos só de ordinal, como o "o" de "5º", são ignorados. O prompt de geração orienta o modelo a não apresentar esse texto como norma vigente.
3. Separa os blocos em linhas e descarta textos com menos de 500 caracteres.
4. Normas com texto idêntico entram uma vez só: a identificação é o hash SHA-256 do texto.

### 5. Divisão em trechos (`construir_indice.py`)

O texto de cada documento é dividido com o `RecursiveCharacterTextSplitter` do LangChain. Ele tenta cortar no separador maior e só desce para o menor quando o pedaço ainda passa do tamanho:

- **Jurisprudência**: parágrafo (`\n\n`) → linha (`\n`) → frase (`. `) → palavra (` `) → caractere;
- **Legislação**: começa por `\nArt. `, para manter cada artigo junto, e depois segue a mesma ordem.

Cada trecho leva os metadados do documento, como número do processo, data, tribunal, citação e norma.

### 6. Embedding e gravação no Chroma

- Os trechos são enviados ao modelo de embedding em **lotes de 96**.
- **Hugging Face** (`BAAI/bge-m3`): roda nesta máquina, com vetores normalizados.
- **Bedrock** (`cohere.embed-multilingual-v3`): os trechos são codificados como `search_document`. O código espera entre os lotes para não estourar o limite da AWS.
- Cada fonte vai para uma **coleção** própria no Chroma: `jurisprudencia` e `legislacao`. As duas ficam em `data/index/<nome do índice>/chroma.sqlite3`.
- A coleção é zerada antes de gravar, então reconstruir uma fonte não duplica trechos.

### 7. Conclusão

Ao terminar as duas fontes, o comando grava as estatísticas do índice (trechos, caracteres e tamanho mínimo, mediano e máximo por fonte) e marca o índice como **pronto**. Se der erro, marca como **falhou** e guarda a mensagem, que aparece na tela de Índices.

## Índices construídos

| | `indice-2026-11-05-08-59` | `indice-bge-m3-2026-11-13-08-53` (ativo) |
|---|---|---|
| Modelo de embedding | `cohere.embed-multilingual-v3` (Bedrock) | `BAAI/bge-m3` (local) |
| Dimensão dos vetores | 1.024 | 1.024 |
| Tamanho do trecho / sobreposição | 1.500 / 200 caracteres | 1.500 / 200 caracteres |
| Trechos de jurisprudência | 21.090 | 21.090 |
| Trechos de legislação | 4.094 | 4.094 |
| Processos distintos | 10.181 | 10.181 |
| Tamanho mediano do trecho | ~1.280 caracteres (jurisprudência), ~1.290 (legislação) | igual |

**Período da jurisprudência** (data de publicação): de **16/01/2023 a 20/08/2026**.

| Ano | Processos |
|---|---|
| 2023 | 2.783 |
| 2024 | 2.205 |
| 2025 | 3.158 |
| 2026 (até 20/08) | 2.035 |

**Tribunais**: TRF-3 com 9.203 processos, TRF-1 com 437, TRF-2 com 14 e 527 sem tribunal identificado.

Os 4 CSVs somam 23.223 linhas. A diferença para os 10.181 processos vem dos filtros do passo 2 (tamanho mínimo e tema) e dos processos repetidos.

## Como o índice é usado na resposta

A consulta acontece em `src/rag/recuperador.py`, em duas etapas:

1. **Busca vetorial** dos candidatos em cada coleção: 20 de jurisprudência e 10 de legislação. A pergunta é codificada com o mesmo modelo de embedding do índice. A distância é L2, o padrão do Chroma; como os vetores do bge-m3 são normalizados, a ordem é a mesma da similaridade de cosseno.
2. **Rerank** dos candidatos com um cross-encoder: `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` (local) ou `cohere.rerank-v3-5:0` (Bedrock). Os **10 melhores** vão para o modelo, com **no mínimo 2 de cada fonte**.

Esses números ficam em **Padrão do projeto** e no `config.yaml`, na seção `recuperacao`.

## Como construir ou trocar o índice

- **Pelo painel**: **Configuração → Índices → Novo índice**. Para usar um índice nas buscas e rodadas, clique em **Ativar** na lista. Isso grava o caminho e o modelo de embedding no `config.yaml`.
- **Pela linha de comando**, sem cadastrar no painel:

  ```powershell
  .venv\Scripts\python.exe -m src.ingestao.construir_indice --fonte cjf
  .venv\Scripts\python.exe -m src.ingestao.construir_indice --fonte legislacao
  ```

  Nesse caso, o índice é gravado na pasta definida em `caminhos.indice` do `config.yaml`, e a coleção da fonte é recriada.

## Observações

- Cada índice criado pelo painel fica numa **pasta própria**, e os índices anteriores não são alterados. Cada rodada grava qual índice usou, então resultados de índices diferentes podem ser comparados.
- Se os CSVs ou os HTMLs mudarem, é preciso **construir um índice novo**. O índice não se atualiza sozinho.
- Na conferência de processos citados pelo **LLM com RAG**, o juiz consulta a lista de processos do índice usado na rodada. Os processos que estão no índice contam como existentes; os demais são consultados no DataJud.
