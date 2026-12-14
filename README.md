# Pesquisa Experimental — pensão por morte

Painel Django para comparar as respostas do **LLM com RAG** e do **LLM Padrão** (sem RAG) e avaliá-las com um modelo juiz.

Este guia é para rodar o painel no **Windows**, sem AWS:

- a geração das respostas e o juiz usam a API gratuita do **Groq**;
- o embedding e o rerank rodam na sua máquina, com modelos do **Hugging Face**.

O `.zip` que você recebeu já traz o código, o banco (`db.sqlite3`) e a base vetorial (`data/index/`). Não é preciso criar o banco nem construir o índice.

---

## 1. Instalar o Python

O projeto foi testado com o **Python 3.13** e com o **3.14**.

1. Baixe o instalador para Windows em <https://www.python.org/downloads/>.
2. Na primeira tela do instalador, marque **"Add python.exe to PATH"**.
3. Abra um PowerShell novo e confira:

   ```powershell
   py -0p
   ```

   A lista deve mostrar a versão instalada. Nos comandos abaixo, use `-3.13` ou `-3.14`, conforme a sua.

## 2. Extrair o projeto

1. Extraia o `.zip` numa pasta sem acentos nem espaços no caminho, por exemplo `C:\projetos\llm-v.0.1`.
2. Abra o PowerShell dentro dessa pasta. Ela deve conter o `manage.py`, o `db.sqlite3` e a pasta `data\index\`.

## 3. Criar a venv e instalar as bibliotecas

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Chamar o `.venv\Scripts\python.exe` direto dispensa ativar a venv. Assim funciona mesmo quando o PowerShell bloqueia scripts como o `Activate.ps1`.

A instalação baixa e extrai o torch e as outras bibliotecas. Pode levar bastante tempo: espere aparecer `Successfully installed ...` no fim.

## 4. Criar o arquivo `.env`

```powershell
copy .env.exemplo .env
```

Não precisa editar nada. A chave do Groq é informada pelo painel no passo 6, e as variáveis `AWS_*` ficam vazias.

## 5. Rodar o painel

Dê dois cliques no **`executar.bat`**, na pasta do projeto. Ele:

1. confere se a venv existe e cria o `.env` se faltar;
2. abre no navegador a página **"Carregando os componentes…"** (`carregando.html`);
3. sobe o servidor numa janela própria.

A inicialização leva **alguns minutos**, porque o Django carrega o torch, o langchain e o chromadb. A página de espera abre o painel sozinha quando o servidor responde. Deixe a janela do servidor aberta enquanto usa o painel. Para parar, feche essa janela.

Sem o `.bat`, rode `.venv\Scripts\python.exe manage.py runserver` e abra <http://127.0.0.1:8000> depois que aparecer `Starting development server`.

Ao atualizar o código, aplique as migrações do banco antes de subir o painel:

```powershell
.venv\Scripts\python.exe manage.py migrate
```

## 6. Configurar o Groq no painel

1. Crie uma chave gratuita em <https://console.groq.com/keys>.
2. **Padrão do projeto** → seção **Credenciais**: cole a chave e clique em **Salvar chave**. Ela fica gravada no `.env` da sua máquina.
3. Ainda em **Padrão do projeto**: em **Provedor**, escolha **Groq**; em **Modelo no Groq**, escolha um da lista. Clique em **Salvar configurações**.
4. **Índices**: confira se o índice de embedding `BAAI/bge-m3` está ativo. Se não estiver, clique em **Ativar**.
5. **Juiz**: confira o **Modelo juiz no Groq**. O padrão é `openai/gpt-oss-120b`, que aceita a saída estruturada que o juiz exige. Salve.
6. **Padrão do projeto** → **Testar modelos**: todos devem aparecer como "acesso confirmado".

> Na primeira busca ou no primeiro teste, os modelos do Hugging Face são baixados: cerca de 5 GB, sendo 4,3 GB do `BAAI/bge-m3` e 0,5 GB do rerank `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`. Isso acontece uma vez só, e eles ficam no cache do usuário. Depois, cada busca leva uns 3 segundos na CPU. O aviso do Windows sobre *symlinks* pode ser ignorado.

## 7. Usar

- **Busca semântica**: mostra os trechos recuperados, sem LLM.
- **Comparar**: a mesma pergunta em até três colunas, com e sem RAG.
- **Gabarito** → **Importar**: cadastra as questões a partir do documento Word de mapeamento (veja abaixo).
- **Gabarito** → **Rodadas**: responde as questões selecionadas com o LLM com RAG e com o LLM Padrão. A lista mostra a rodada mais recente no topo. Quando a rodada ficar **Concluída**, abra-a e clique em **Avaliar com o juiz**.
- **Exportar selecionadas para Excel**, na tela de Rodadas, gera a planilha.

### Importar o gabarito do Word

Em **Gabarito → Importar**, envie o `.docx` de mapeamento e clique em **Ler documento**. A prévia mostra cada questão como nova ou já cadastrada, com as contagens de ementas, referências, pontos obrigatórios e inaceitáveis e os avisos.

- Se já houver questões cadastradas, escolha **Importar tudo e sobrescrever** (pede confirmação) ou **Importar só as novas**.
- A gravação é tudo ou nada: se houver erro no documento, nada é salvo.
- Formato esperado: título `Questão 01 – Tema` num parágrafo próprio, seguido de **Pergunta**, **Resposta esperada** (com a frase "O sentimento esperado é ..."), **Modelos de Ementas esperadas**, **Referência**, **Pontos obrigatórios** e **Inaceitável**.
- O título de cada questão precisa estar em parágrafo próprio (Enter). Se ele vier depois de uma quebra de linha manual (Shift+Enter), a questão é juntada à anterior e some da prévia.
- Quando a frase de sentimento cita **positivo e negativo**, a questão recebe o sentimento "Positivo ou negativo" (valor `positivo_ou_negativo` no banco). Nesse caso, o juiz aceita qualquer um dos dois como correto.

### Como o juiz confere os processos citados

Cada número de processo (padrão CNJ) citado na resposta é conferido antes do juiz avaliar:

- número com dígito verificador inválido: **inexistente**, sem consulta;
- **LLM com RAG**: se o processo está no índice usado na rodada, conta como **existe**; se não está, é consultado no DataJud;
- **LLM Padrão**: todos os processos são consultados direto no DataJud.

O juiz recebe só "existe", "inexistente" ou "não verificado", sem saber a origem, e segue avaliando às cegas. Se o DataJud falhar, o processo fica como **Não verificável** e a avaliação continua. Avaliações feitas antes dessa checagem só mudam com **Novo julgamento**.

### Na tela da rodada

- A coluna **Nota** usa a escala de cor; **Fidelidade**, **Precisão** e **Completude** ficam com fundo fixo.
- As tabelas das respostas se ajustam à largura da coluna. O cabeçalho "Sentimento sobre a decisão (...)" aparece como **Sentimento Jurídico**. A troca é só na exibição: a resposta gravada, avaliada pelo juiz, não muda.
- Se uma rodada falhar, a tela mostra o erro com as causas encadeadas.

## Limites do Groq gratuito

- **Limite por minuto (TPM):** a geração e o juiz esperam e tentam de novo sozinhos, até 6 vezes, antes de falhar.
- **Limite por dia (TPD):** o juiz `openai/gpt-oss-120b` tem 200 mil tokens por dia. Ele avalia cada resposta 3 vezes, cerca de 17 mil tokens por resposta, o que dá umas 11 ou 12 respostas avaliadas por dia. Quando o limite acaba, a avaliação para com erro 429 `tokens per day`. As avaliações já feitas ficam gravadas: espere o tempo indicado no erro e clique em **Avaliar as respostas pendentes** para continuar de onde parou.
- Os modelos atuais do Groq raciocinam antes de responder, e esse raciocínio conta no **Máximo de tokens**. Se a resposta sair vazia, aumente o máximo ou mantenha o **Raciocínio no Groq** em `low` (gpt-oss) ou `none` (qwen).
- Os resultados com Groq servem para teste. Os resultados finais do TCC são gerados com o Claude no Bedrock.

## Problemas comuns

| Sintoma | Causa e solução |
| --- | --- |
| `KeyError: 'DJANGO_SECRET_KEY'` | O `.env` não existe. Refaça o passo 4. |
| `No module named ...` | O comando não usou o Python da venv. Rode pelo `.venv\Scripts\python.exe` ou pelo `executar.bat`. |
| Navegador mostra "recusou a se conectar" | O servidor ainda está subindo (alguns minutos) ou a janela dele foi fechada. Abra pelo `executar.bat` e espere a página de carregamento. |
| "chave do Groq inválida" com a chave gravada | A chave foi revogada ou copiada incompleta. Crie outra no console do Groq e salve de novo. |
| `BAAI/bge-m3` aparece com erro de credencial AWS em **Testar modelos** | Falso alarme do teste: o embedding funciona normalmente nas buscas e rodadas. |
| `no such column` ou erro ao salvar questão com sentimento "Positivo ou negativo" | Falta aplicar as migrações: `.venv\Scripts\python.exe manage.py migrate`. |
| `no such table` | O `db.sqlite3` não está na raiz do projeto. Extraia o `.zip` de novo, sem mover arquivos. |
| "chave do Groq não configurada" | Refaça o passo 6.2. |
| "modelo não encontrado no Groq" | O Groq troca os modelos com frequência. Escolha outro da lista em Padrão do projeto. |
| Índice aparece sem pasta | A pasta do índice não está em `data\index\`. Extraia o `.zip` de novo, sem mover arquivos. |
| `Can't load the model` | O download do modelo foi interrompido. Tente de novo. |
| Erro de credencial AWS | O índice ativo é o da Cohere ou o provedor está em Bedrock. Ative o índice `BAAI/bge-m3` e escolha o provedor Groq. |
