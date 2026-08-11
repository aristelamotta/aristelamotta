#!/usr/bin/env python3
"""Extrai o texto de PDFs de autos (baixados do PJe/eSAJ) para arquivos .txt,
prontos para a skill `busca-semantica`.

    pip install -r requirements.txt
    python extrair_texto.py autos/ --saida textos/

- Aceita uma pasta (varre recursivamente) ou PDFs individuais.
- Um .txt por PDF, preservando a subpasta de origem (autos/<numero>/... ).
- PDFs escaneados sem camada de texto saem vazios: nesse caso é preciso OCR
  (a skill `pdf` do ambiente faz OCR) antes de extrair.
"""
import argparse
import sys
from pathlib import Path

try:
    from pypdf import PdfReader
except ImportError:
    print("Instale a dependência: pip install -r requirements.txt", file=sys.stderr)
    raise SystemExit(1)


def extrair(pdf: Path) -> str:
    try:
        reader = PdfReader(str(pdf))
    except Exception as e:  # PDF corrompido/protegido
        print(f"[ERRO] {pdf}: {e}", file=sys.stderr)
        return ""
    partes = []
    for pagina in reader.pages:
        try:
            partes.append(pagina.extract_text() or "")
        except Exception:
            partes.append("")
    return "\n".join(partes).strip()


def coletar_pdfs(entradas: list[str]) -> list[Path]:
    pdfs: list[Path] = []
    for e in entradas:
        p = Path(e)
        if p.is_dir():
            pdfs += sorted(p.rglob("*.pdf"))
        elif p.suffix.lower() == ".pdf":
            pdfs.append(p)
    return pdfs


def main() -> int:
    ap = argparse.ArgumentParser(description="Extrai texto de PDFs de autos para .txt")
    ap.add_argument("entradas", nargs="+", help="pasta(s) ou PDF(s)")
    ap.add_argument("--saida", default="textos", help="pasta de saída (padrão: textos/)")
    args = ap.parse_args()

    pdfs = coletar_pdfs(args.entradas)
    if not pdfs:
        print("Nenhum PDF encontrado.", file=sys.stderr)
        return 1

    saida = Path(args.saida)
    base = Path(args.entradas[0])
    raiz = base if base.is_dir() else base.parent
    ok = vazios = 0
    for pdf in pdfs:
        texto = extrair(pdf)
        try:
            rel = pdf.relative_to(raiz)
        except ValueError:
            rel = Path(pdf.name)
        destino = saida / rel.with_suffix(".txt")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
        if texto:
            ok += 1
            print(f"[OK]    {pdf.name}  ({len(texto)} chars) → {destino}")
        else:
            vazios += 1
            print(f"[VAZIO] {pdf.name}  — provável PDF escaneado; requer OCR")

    print(f"\nConcluído: {ok} com texto, {vazios} vazio(s), total {len(pdfs)} → {saida}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
