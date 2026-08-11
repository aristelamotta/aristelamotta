# Skills jurídicas — Baixar Processos + Busca Semântica

Duas skills do Claude Code que trabalham juntas, nascidas da tutoria da comunidade
**FIA ADV** (a skill de baixar processos e a busca semântica que o Marcelo Moreti
mostrou). São o mesmo formato das demais skills do seu ambiente.

```
número(s) do processo
        │  baixar-processos / datajud.py
        ▼
  processos/*.json         ← metadados + movimentações (triagem, andamentos)
        │  (inteiro teor) PJe/eSAJ → autos/<numero>/*.pdf
        ▼  baixar-processos / extrair_texto.py
  textos/*.txt
        │  busca-semantica / indexar.py
        ▼
  indice/                  ← base pesquisável
        │  busca-semantica / buscar.py
        ▼
  "onde falam de horas extras?"  → trechos + fontes → resposta do Claude
```

## Como instalar

Copie as duas pastas para a sua pasta de skills do Claude Code:

```bash
cp -r skills/baixar-processos  ~/.claude/skills/
cp -r skills/busca-semantica   ~/.claude/skills/
```

(Ou deixe-as no projeto, em `.claude/skills/`, se preferir versionar por projeto.)
Reinicie o Claude Code e elas passam a ser acionadas automaticamente pela descrição.

## `baixar-processos`

- **DataJud (CNJ)** — automático, sem certificado. `datajud.py` baixa metadados e
  movimentações de qualquer tribunal (Trabalho, Estadual, Federal, Superiores).
- **PJe/TRT e eSAJ/TJSP** — roteiro semi-manual para baixar os PDFs dos autos
  (`references/pje_esaj_download.md`) e `extrair_texto.py` para virar texto.

## `busca-semantica`

- Indexa `textos/` e responde perguntas em linguagem natural.
- **Semântico** com `voyage-law-2` quando há `VOYAGE_API_KEY`; **lexical (BM25)**
  offline caso contrário.

## Privacidade

Dados de clientes (PDFs de autos, textos, índices) **não** devem ser commitados.
Sugestão de `.gitignore` no seu projeto de trabalho:

```
processos/
autos/
textos/
indice/
```
