---
name: baixar-processos
description: Baixa processos judiciais de qualquer tribunal — metadados e movimentações completas pela API Pública do DataJud (CNJ), sem certificado digital nem login; e conduz o download dos autos completos (PDFs das peças) no PJe/TRT (trabalhista) e no eSAJ/TJSP (cível). Use sempre que a usuária pedir para baixar, consultar, acompanhar ou monitorar processos, informar número(s) de processo pedindo dados/andamentos, montar uma pasta de autos para análise, fazer triagem de uma carteira de processos, ou preparar processos para a busca semântica. Aceita um número único ou uma lista de números de qualquer justiça (Trabalho, Estadual, Federal, Superiores).
---

# Baixar Processos

Skill para **baixar processos judiciais** a partir do número único CNJ. Trabalha
em duas camadas, porque nenhuma fonte pública entrega tudo:

| Fonte | O que entrega | Automação |
|---|---|---|
| **DataJud (API Pública CNJ)** | Metadados + **movimentações completas** (o "espelho"/andamentos) de qualquer tribunal | ✅ Total — sem login, sem certificado |
| **PJe / TRT** e **eSAJ / TJSP** | **Autos completos** — PDFs das peças (petições, decisões, laudos) | ⚠️ Semi-manual — exige login/certificado |

Regra de ouro: **comece sempre pelo DataJud**. Ele resolve triagem, acompanhamento
e monitoramento na hora. Só vá ao PJe/eSAJ quando precisar do **conteúdo das peças**
(ex.: para depois rodar a busca semântica ou uma análise de mérito).

## Quando usar cada caminho

- "Me dá os andamentos / a situação desses processos" → **DataJud** (`datajud.py`).
- "Esse processo já transitou em julgado? Qual a última movimentação?" → **DataJud**.
- "Faz a triagem dessa lista de números" → **DataJud** em lote.
- "Preciso ler as peças / a sentença / o laudo" → **PJe/eSAJ** (`references/pje_esaj_download.md`).
- "Quero baixar tudo pra depois pesquisar por dentro" → **DataJud** para o índice de
  andamentos + **PJe/eSAJ** para os PDFs, e então a skill `busca-semantica`.

## 1) DataJud — metadados e movimentações (automático)

Requisitos: só Python 3 (usa a biblioteca padrão, **nada de `pip`**).

```bash
# Um processo (com ou sem pontuação — o script normaliza)
python scripts/datajud.py 0001234-56.2022.5.02.0001

# Vários de uma vez, um por linha em um arquivo
python scripts/datajud.py --arquivo numeros.txt --saida processos/

# Forçar o endpoint do tribunal (se a detecção automática falhar)
python scripts/datajud.py 00012345620228260100 --tribunal tjsp
```

O script:
1. Normaliza o número (tira pontuação, valida os 20 dígitos).
2. **Detecta o tribunal** a partir dos dígitos J.TR do número (Trabalho→TRT,
   Estadual→TJ da UF, Federal→TRF, Superiores). Veja `references/tribunais_datajud.md`.
3. Consulta a API Pública e salva o JSON bruto em `processos/<numero>.json`.
4. Imprime um **resumo**: classe, assuntos, órgão julgador, data de ajuizamento,
   grau e as últimas movimentações.

**Depois de rodar**, leia o JSON salvo e/ou o resumo impresso e responda à usuária
em linguagem clara (situação atual, última movimentação relevante, alertas de prazo).
Para carteiras grandes, consolide numa tabela: número, classe, órgão, última
movimentação, data.

> A API Pública **não** entrega os PDFs das peças — apenas dados estruturados e a
> lista de movimentações. Deixe isso claro e vá ao PJe/eSAJ se a usuária precisar do
> inteiro teor.

## 2) PJe / eSAJ — autos completos (semi-manual)

O download dos PDFs exige sessão autenticada (login + certificado digital, às vezes
CAPTCHA), então **não** é totalmente automatizável de forma confiável. Siga o roteiro
de `references/pje_esaj_download.md`, que cobre:

- PJe (TRTs): baixar autos em PDF único ou peças avulsas.
- eSAJ (TJSP e outros TJs): "Pasta digital" / cópia integral.
- Onde salvar (`autos/<numero>/`) para a busca semântica achar depois.

Quando a usuária já tiver os PDFs numa pasta, extraia o texto para indexar:

```bash
pip install -r scripts/requirements.txt   # instala o pypdf (uma vez)
python scripts/extrair_texto.py autos/ --saida textos/
```

Isso gera um `.txt` por PDF em `textos/`, prontos para a skill `busca-semantica`.

## Fluxo recomendado ponta a ponta

```
número(s) do processo
        │
        ▼
  datajud.py ──► processos/*.json   (andamentos, triagem, monitoramento)
        │
        ▼  (se precisar do inteiro teor)
  PJe/eSAJ  ──► autos/<numero>/*.pdf
        │
        ▼
  extrair_texto.py ──► textos/*.txt
        │
        ▼
  skill busca-semantica  (perguntar em linguagem natural por dentro dos autos)
```

## Boas práticas e limites

- A chave da API Pública do DataJud é **compartilhada e limitada por taxa**. Em lotes
  grandes, o script já espaça as requisições; se tomar `429`, aguarde e repita.
- Confirme sempre o número antes de baixar em lote (um dígito errado = tribunal errado).
- Dados de partes podem vir mascarados/ausentes em processos com segredo de justiça —
  isso é esperado.
- Nunca commite PDFs de autos nem dados sensíveis de clientes no repositório.
