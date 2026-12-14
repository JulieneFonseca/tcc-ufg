# Documentos do diretório `base`

O diretório `base` guarda as fontes usadas para construir o índice do RAG. Tem duas pastas: `cjf`, com a jurisprudência, e `juridica`, com a legislação.

| Pasta | Conteúdo | Arquivos |
|---|---|---|
| `base/cjf` | Jurisprudência (CSV) | 4 |
| `base/juridica/rgps` | Legislação do regime geral (HTML) | 4 |
| `base/juridica/rpps` | Legislação do regime dos servidores e normas gerais (14 HTML) e 2 anexos em Word | 16 |
| `base/juridica/fontes.yaml` | Registro de origem de cada norma | 1 |

## 1. Jurisprudência (`base/cjf`)

Um arquivo CSV por ano. A jurisprudência cobre de 16/01/2023 a 20/08/2026.

| Arquivo |
|---|
| `CJF2023.csv` |
| `CJF2024.csv` |
| `CJF2025.csv` |
| `CJF2026.csv` |

## 2. Legislação (`base/juridica`)

O arquivo `fontes.yaml` registra, para cada documento HTML, o nome da norma, o endereço de origem e a data de captura. Todos foram capturados em 31/10/2026.

### 2.1 Regime Geral de Previdência Social (`rgps/`)

| Arquivo | Norma | Origem |
|---|---|---|
| `lei-8213-1991.html` | Lei 8.213/91 | https://www.planalto.gov.br/ccivil_03/leis/l8213cons.htm |
| `lei-8212-1991.html` | Lei 8.212/91 | https://www.planalto.gov.br/ccivil_03/leis/l8212cons.htm |
| `decreto-3048-1999.html` | Decreto 3.048/99 | https://www.planalto.gov.br/ccivil_03/decreto/d3048.htm |
| `in-inss-128-2022.html` | IN INSS 128/2022 | https://portalin.inss.gov.br/in |

### 2.2 Regime Próprio e normas gerais (`rpps/`)

| Arquivo | Norma | Origem |
|---|---|---|
| `cf-1988.html` | CF/88 | https://www.planalto.gov.br/ccivil_03/constituicao/constituicao.htm |
| `ec-41-2003.html` | EC 41/2003 | https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc41.htm |
| `ec-47-2005.html` | EC 47/2005 | https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc47.htm |
| `ec-70-2012.html` | EC 70/2012 | https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc70.htm |
| `ec-103-2019.html` | EC 103/2019 | https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc103.htm |
| `lei-8112-1990.html` | Lei 8.112/90 | https://www.planalto.gov.br/ccivil_03/leis/l8112cons.htm |
| `lei-10887-2004.html` | Lei 10.887/04 | https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l10.887.htm |
| `lei-13135-2015.html` | Lei 13.135/15 | https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2015/lei/l13135.htm |
| `lei-3373-1958.html` | Lei 3.373/58 | https://www.planalto.gov.br/ccivil_03/leis/1950-1969/l3373.htm |
| `decreto-lei-3347-1941.html` | Decreto-Lei 3.347/41 | https://www.planalto.gov.br/ccivil_03/decreto-lei/1937-1946/del3347.htm |
| `lei-10406-2002-codigo-civil.html` | Código Civil (Lei 10.406/02) | https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm |
| `portaria-me-424-2020.html` | Portaria ME 424/2020 | https://www.in.gov.br/en/web/dou/-/portaria-me-n-424-de-29-de-dezembro-de-2020-296880511 |
| `portaria-sgp-sedgg-me-4645-2022.html` | Portaria SGP/SEDGG/ME 4.645/2022 | https://www.in.gov.br/web/dou/-/portaria-sgp/sedgg/me-n-4645-de-24-de-maio-de-2022-402962466 |
| `pensao-por-morte-inss-rppu.html` | Página do INSS sobre pensão por morte (RPPU) | https://www.gov.br/inss/pt-br/assuntos/servidores-aposentados-e-pensionistas-rppu/concessao/pensao-por-morte |

## 3. Observações

- A pasta `rpps/` mistura normas do regime dos servidores com normas que valem para os dois regimes, como a CF/88 e o Código Civil. A divisão em pastas é de organização e não indica que toda a norma seja só do RPPS.
- Os dois anexos em Word de `rpps/` (`anexo I - listagem fontes utilizadas.docx` e `anexo II - listagem fontes utilizadas na integra.docx`) não são lidos pela construção do índice, que só processa arquivos `.html`.
- O `fontes.yaml` traz 20 normas, mas a pasta tem só 18 arquivos HTML. As MPVs 664/2014 e 871/2019 (revogadas) constam no `fontes.yaml`, e os HTMLs delas não estão mais em `base/`. Os índices construídos enquanto os arquivos existiam, como o ativo (`indice-bge-m3-2026-11-13-08-53`, com 4.094 trechos de legislação), contêm as duas MPVs. O índice `indice-2026-11-23-11-38` não as contém (4.034 trechos). Um novo índice construído com a base atual também não as terá.
- O total é de 4 CSVs, 18 HTMLs, 2 anexos em Word e 1 arquivo de registro.
