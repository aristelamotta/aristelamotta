#!/usr/bin/env python3
"""Indexa uma pasta de documentos jurídicos para busca semântica.

    pip install -r requirements.txt
    export VOYAGE_API_KEY=...        # opcional: ativa o modo semântico
    python indexar.py textos/ --indice indice/

Sem VOYAGE_API_KEY, cai no modo lexical (BM25), que não precisa de índice de
embeddings — o buscar.py recalcula o BM25 na hora a partir de chunks.jsonl.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

import nucleo


def main() -> int:
    ap = argparse.ArgumentParser(description="Indexa documentos para busca semântica")
    ap.add_argument("entradas", nargs="+", help="pasta(s) ou arquivo(s) .txt/.md/.pdf")
    ap.add_argument("--indice", default="indice", help="pasta do índice (padrão: indice/)")
    ap.add_argument("--tamanho", type=int, default=1200, help="tamanho do trecho em caracteres")
    ap.add_argument("--sobreposicao", type=int, default=200, help="sobreposição entre trechos")
    ap.add_argument("--lexical", action="store_true", help="força o modo BM25 mesmo com chave Voyage")
    args = ap.parse_args()

    docs = nucleo.coletar_documentos(args.entradas)
    if not docs:
        print("Nenhum documento (.txt/.md/.pdf) encontrado.", file=sys.stderr)
        return 1

    chunks: list[dict] = []
    for doc in docs:
        try:
            texto = nucleo.ler_documento(doc)
        except RuntimeError as e:
            print(f"[ERRO] {doc}: {e}", file=sys.stderr)
            return 1
        segs = nucleo.segmentar(texto, args.tamanho, args.sobreposicao)
        for inicio, fim, trecho in segs:
            chunks.append(
                {"id": len(chunks), "arquivo": str(doc), "inicio": inicio, "fim": fim, "texto": trecho}
            )
        print(f"  {doc}  → {len(segs)} trecho(s)")

    if not chunks:
        print("Nenhum texto extraído (PDFs escaneados? rode OCR antes).", file=sys.stderr)
        return 1

    indice = Path(args.indice)
    indice.mkdir(parents=True, exist_ok=True)
    nucleo.salvar_chunks(indice / "chunks.jsonl", chunks)

    semantico = nucleo.voyage_disponivel() and not args.lexical
    if semantico:
        print(f"\nGerando embeddings ({nucleo.MODELO_VOYAGE}) para {len(chunks)} trecho(s)...")
        try:
            emb = nucleo.embutir([c["texto"] for c in chunks], tipo="document")
        except RuntimeError as e:
            print(f"[ERRO] {e}\nCaindo para o modo lexical (BM25).", file=sys.stderr)
            semantico = False
        else:
            np.save(indice / "embeddings.npy", emb)

    meta = {
        "modo": "semantico" if semantico else "lexical",
        "modelo": nucleo.MODELO_VOYAGE if semantico else "bm25",
        "n_chunks": len(chunks),
        "n_docs": len(docs),
        "tamanho": args.tamanho,
        "sobreposicao": args.sobreposicao,
    }
    (indice / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\nÍndice pronto em {indice}/  —  modo: {meta['modo']}, "
          f"{len(chunks)} trecho(s) de {len(docs)} documento(s).")
    if not semantico:
        print("Dica: defina VOYAGE_API_KEY e reindexe para ativar a busca semântica.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
