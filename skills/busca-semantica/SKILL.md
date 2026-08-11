---
name: busca-semantica
description: Cria uma busca semântica sobre os processos e documentos jurídicos já baixados — indexa o conteúdo (PDFs/textos) e permite perguntar em linguagem natural, encontrando os trechos relevantes mesmo sem as palavras exatas. Use sempre que a usuária quiser "procurar dentro dos processos", perguntar "onde falam de X", localizar precedentes ou trechos por significado, montar uma base pesquisável de autos, jurisprudência ou modelos, ou dar seguimento à skill baixar-processos. Usa embeddings jurídicos (Voyage voyage-law-2) quando há chave de API, com fallback lexical (BM25) que funciona 100% offline.
---

# Busca Semântica

Transforma uma pasta de documentos jurídicos (autos baixados, jurisprudência,
modelos, pareceres) numa **base pesquisável por significado**: a usuária pergunta em
linguagem natural e o sistema devolve os **trechos** mais relevantes, com a fonte e a
posição, mesmo que ela não use as palavras exatas do texto.

Combina naturalmente com a skill `baixar-processos`: baixe os autos, extraia o texto
(`extrair_texto.py`) e indexe a pasta `textos/` aqui.

## Dois modos (escolhidos automaticamente)

| Modo | Quando | Como é |
|---|---|---|
| **Semântico** | variável `VOYAGE_API_KEY` definida | Embeddings do modelo jurídico **`voyage-law-2`**. Entende sinônimos e conceitos ("verba rescisória" acha "acerto trabalhista"). |
| **Lexical (BM25)** | sem chave | Ranking por palavras (offline, sem custo). Bom para termos exatos; não capta sinônimos. |

O `indexar.py` grava no índice qual modo foi usado; o `buscar.py` respeita o mesmo.
Para o modo semântico: `pip install -r scripts/requirements.txt` e
`export VOYAGE_API_KEY=...` (chave em voyageai.com — a Voyage é a parceira de
embeddings da Anthropic; há cota gratuita).

## Passo 1 — Indexar

```bash
pip install -r scripts/requirements.txt          # numpy, pypdf, voyageai
python scripts/indexar.py textos/ --indice indice/
```

- Aceita pasta (varre `.txt`, `.md` e `.pdf` recursivamente) ou arquivos soltos.
- Quebra cada documento em trechos com sobreposição e gera o índice em `indice/`
  (`chunks.jsonl`, `meta.json` e, no modo semântico, `embeddings.npy`).
- Reindexe sempre que adicionar documentos novos.

## Passo 2 — Buscar

```bash
python scripts/buscar.py "houve pedido de horas extras e qual a tese da defesa?" --indice indice/ -k 8
```

Retorna os melhores trechos com: posição no ranking, score, arquivo de origem,
intervalo de caracteres e o texto do trecho.

## Como responder à usuária (importante)

O `buscar.py` **recupera** os trechos; **você** (Claude) redige a resposta:

1. Rode a busca com a pergunta dela.
2. Leia os trechos retornados.
3. Responda em linguagem clara **citando a fonte** de cada afirmação
   (arquivo + posição), como faria um assistente de pesquisa jurídica.
4. Se os trechos não sustentarem a resposta, diga isso — **não invente**. Ofereça
   refazer a busca com outros termos ou indexar mais documentos.
5. Para perguntas amplas, faça 2–3 buscas com formulações diferentes e junte os
   resultados antes de responder (aumenta a cobertura).

## Dicas de qualidade

- **Modo semântico** é bem melhor para perguntas conceituais; instale a chave Voyage
  se a pesquisa for parte importante do trabalho.
- Documentos escaneados precisam de OCR antes (veja a skill `baixar-processos`); PDF
  sem camada de texto não indexa nada.
- O índice é **local**. Não suba `indice/`, `textos/` nem `autos/` com dados de
  clientes para repositórios remotos.
- Ajuste o tamanho do trecho com `--tamanho`/`--sobreposicao` se as respostas vierem
  fragmentadas demais ou longas demais.
