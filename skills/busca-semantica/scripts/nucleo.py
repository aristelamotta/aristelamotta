"""Funções compartilhadas pela busca semântica: leitura de documentos,
segmentação em trechos, embeddings (Voyage) e ranking lexical (BM25).

Mantém a superfície de dependências pequena: numpy sempre; voyageai só no modo
semântico; pypdf só se houver PDFs para ler.
"""
from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from pathlib import Path

import numpy as np

MODELO_VOYAGE = "voyage-law-2"  # embeddings de domínio jurídico
EXTENSOES_TEXTO = {".txt", ".md"}


# --------------------------------------------------------------------------- #
# Leitura de documentos
# --------------------------------------------------------------------------- #
def ler_documento(caminho: Path) -> str:
    if caminho.suffix.lower() in EXTENSOES_TEXTO:
        return caminho.read_text(encoding="utf-8", errors="replace")
    if caminho.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as e:
            raise RuntimeError("para indexar PDFs instale o pypdf (requirements.txt)") from e
        reader = PdfReader(str(caminho))
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    return ""


def coletar_documentos(entradas: list[str]) -> list[Path]:
    exts = EXTENSOES_TEXTO | {".pdf"}
    docs: list[Path] = []
    for e in entradas:
        p = Path(e)
        if p.is_dir():
            docs += sorted(f for f in p.rglob("*") if f.suffix.lower() in exts)
        elif p.suffix.lower() in exts:
            docs.append(p)
    return docs


# --------------------------------------------------------------------------- #
# Segmentação em trechos
# --------------------------------------------------------------------------- #
def segmentar(texto: str, tamanho: int = 1200, sobreposicao: int = 200) -> list[tuple[int, int, str]]:
    """Divide o texto em janelas de ~`tamanho` caracteres com sobreposição,
    tentando cortar em fronteira de parágrafo/frase. Devolve (inicio, fim, texto).
    """
    texto = texto.replace("\r\n", "\n")
    n = len(texto)
    if n == 0:
        return []
    passo = max(1, tamanho - sobreposicao)
    trechos: list[tuple[int, int, str]] = []
    inicio = 0
    while inicio < n:
        fim = min(inicio + tamanho, n)
        if fim < n:  # tenta terminar num limite natural
            janela = texto[fim - 120 : fim]
            corte = max(janela.rfind("\n\n"), janela.rfind(". "), janela.rfind("\n"))
            if corte != -1:
                fim = fim - 120 + corte + 1
        trecho = texto[inicio:fim].strip()
        if trecho:
            trechos.append((inicio, fim, trecho))
        if fim >= n:
            break
        inicio += passo
    return trechos


# --------------------------------------------------------------------------- #
# Embeddings (modo semântico)
# --------------------------------------------------------------------------- #
def voyage_disponivel() -> bool:
    return bool(os.environ.get("VOYAGE_API_KEY"))


def _cliente_voyage():
    try:
        import voyageai
    except ImportError as e:
        raise RuntimeError("modo semântico requer o pacote voyageai (requirements.txt)") from e
    return voyageai.Client()  # lê VOYAGE_API_KEY do ambiente


def embutir(textos: list[str], tipo: str) -> np.ndarray:
    """Gera embeddings L2-normalizados. `tipo` é 'document' ou 'query'."""
    cliente = _cliente_voyage()
    vetores: list[list[float]] = []
    for i in range(0, len(textos), 128):  # respeita o limite de lote da API
        lote = textos[i : i + 128]
        resp = cliente.embed(lote, model=MODELO_VOYAGE, input_type=tipo)
        vetores.extend(resp.embeddings)
    mat = np.asarray(vetores, dtype=np.float32)
    normas = np.linalg.norm(mat, axis=1, keepdims=True)
    normas[normas == 0] = 1.0
    return mat / normas


# --------------------------------------------------------------------------- #
# Ranking lexical (modo offline, BM25)
# --------------------------------------------------------------------------- #
_TOKEN = re.compile(r"[0-9a-záàâãéêíóôõúüç]+", re.IGNORECASE)


def tokenizar(texto: str) -> list[str]:
    return _TOKEN.findall(texto.lower())


class BM25:
    """BM25 Okapi em Python puro — sem dependências externas."""

    def __init__(self, corpus_tokens: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = corpus_tokens
        self.N = len(corpus_tokens)
        self.dl = [len(d) for d in corpus_tokens]
        self.avgdl = (sum(self.dl) / self.N) if self.N else 0.0
        self.tf = [Counter(d) for d in corpus_tokens]
        df: Counter = Counter()
        for termos in self.tf:
            df.update(termos.keys())
        self.idf = {
            t: math.log(1 + (self.N - n + 0.5) / (n + 0.5)) for t, n in df.items()
        }

    def scores(self, consulta: str) -> np.ndarray:
        q = tokenizar(consulta)
        out = np.zeros(self.N, dtype=np.float32)
        for i in range(self.N):
            dl = self.dl[i] or 1
            s = 0.0
            for termo in q:
                f = self.tf[i].get(termo, 0)
                if not f:
                    continue
                idf = self.idf.get(termo, 0.0)
                s += idf * (f * (self.k1 + 1)) / (
                    f + self.k1 * (1 - self.b + self.b * dl / (self.avgdl or 1))
                )
            out[i] = s
        return out


# --------------------------------------------------------------------------- #
# Persistência do índice
# --------------------------------------------------------------------------- #
def salvar_chunks(caminho: Path, chunks: list[dict]) -> None:
    with caminho.open("w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")


def carregar_chunks(caminho: Path) -> list[dict]:
    with caminho.open(encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]
