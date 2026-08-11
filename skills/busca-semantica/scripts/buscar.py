#!/usr/bin/env python3
"""Busca trechos relevantes num índice criado pelo indexar.py.

    python buscar.py "qual a tese da defesa sobre horas extras?" --indice indice/ -k 8

Usa o mesmo modo gravado no índice: embeddings (semântico) ou BM25 (lexical).
Imprime os melhores trechos com fonte e posição — o Claude lê e redige a resposta
citando as fontes.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

import nucleo


def carregar_meta(indice: Path) -> dict:
    caminho = indice / "meta.json"
    if not caminho.exists():
        print(f"Índice não encontrado em {indice}/ — rode o indexar.py antes.", file=sys.stderr)
        raise SystemExit(1)
    return json.loads(caminho.read_text(encoding="utf-8"))


def buscar_semantico(indice: Path, chunks: list[dict], consulta: str, k: int) -> list[tuple[int, float]]:
    emb = np.load(indice / "embeddings.npy")
    qv = nucleo.embutir([consulta], tipo="query")[0]
    scores = emb @ qv  # vetores L2-normalizados → produto interno = cosseno
    ordem = np.argsort(-scores)[:k]
    return [(int(i), float(scores[i])) for i in ordem]


def buscar_lexical(chunks: list[dict], consulta: str, k: int) -> list[tuple[int, float]]:
    bm25 = nucleo.BM25([nucleo.tokenizar(c["texto"]) for c in chunks])
    scores = bm25.scores(consulta)
    ordem = np.argsort(-scores)[:k]
    return [(int(i), float(scores[i])) for i in ordem if scores[i] > 0]


def main() -> int:
    ap = argparse.ArgumentParser(description="Busca trechos relevantes no índice")
    ap.add_argument("consulta", help="pergunta em linguagem natural")
    ap.add_argument("--indice", default="indice", help="pasta do índice (padrão: indice/)")
    ap.add_argument("-k", type=int, default=8, help="quantos trechos retornar")
    ap.add_argument("--json", action="store_true", help="saída em JSON (para consumo por programa)")
    args = ap.parse_args()

    indice = Path(args.indice)
    meta = carregar_meta(indice)
    chunks = nucleo.carregar_chunks(indice / "chunks.jsonl")

    if meta["modo"] == "semantico":
        resultados = buscar_semantico(indice, chunks, args.consulta, args.k)
    else:
        resultados = buscar_lexical(chunks, args.consulta, args.k)

    if args.json:
        saida = [
            {**chunks[i], "score": round(s, 4)} for i, s in resultados
        ]
        print(json.dumps(saida, ensure_ascii=False, indent=2))
        return 0

    print(f"Consulta: {args.consulta!r}   (modo: {meta['modo']}, modelo: {meta['modelo']})\n")
    if not resultados:
        print("Nenhum trecho relevante encontrado. Tente outros termos ou indexe mais documentos.")
        return 0
    for pos, (i, score) in enumerate(resultados, 1):
        c = chunks[i]
        print(f"[{pos}] score={score:.4f}  {c['arquivo']}  (chars {c['inicio']}–{c['fim']})")
        trecho = " ".join(c["texto"].split())
        print(f"    {trecho[:500]}{'…' if len(trecho) > 500 else ''}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
