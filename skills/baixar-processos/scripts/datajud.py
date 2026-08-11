#!/usr/bin/env python3
"""Cliente da API Pública do DataJud (CNJ).

Baixa metadados e movimentações completas de processos de qualquer tribunal a
partir do número único CNJ. Usa apenas a biblioteca padrão do Python (sem pip).

Exemplos:
    python datajud.py 0001234-56.2022.5.02.0001
    python datajud.py --arquivo numeros.txt --saida processos/
    python datajud.py 00012345620228260100 --tribunal tjsp

A API Pública devolve o "espelho" do processo (classe, assuntos, órgão julgador,
grau, datas e a lista completa de movimentações). Ela NÃO devolve os PDFs das
peças — para o inteiro teor use o fluxo PJe/eSAJ.
"""
import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# Chave pública e compartilhada do DataJud, publicada pelo próprio CNJ na
# documentação da API Pública. É limitada por taxa.
API_KEY = "APIKey cDZHYzlZa0JadVREZDJCendQbXY6SkJlTzNjLV9TRENyQk1RdnFKZGRQdw=="
BASE = "https://api-publica.datajud.cnj.jus.br/{alias}/_search"

# TR -> UF para a Justiça Estadual (J=8) e Eleitoral (J=6), em ordem alfabética
# de UF conforme a numeração única (Resolução CNJ 65/2008).
UF_POR_TR = {
    "01": "ac", "02": "al", "03": "ap", "04": "am", "05": "ba", "06": "ce",
    "07": "df", "08": "es", "09": "go", "10": "ma", "11": "mt", "12": "ms",
    "13": "mg", "14": "pa", "15": "pb", "16": "pr", "17": "pe", "18": "pi",
    "19": "rj", "20": "rn", "21": "rs", "22": "ro", "23": "rr", "24": "sc",
    "25": "se", "26": "sp", "27": "to",
}
# Justiça Militar Estadual (J=9): apenas MG, RS e SP possuem TJM próprio.
UF_POR_TR_MILITAR = {"13": "mg", "21": "rs", "26": "sp"}

SEGMENTOS = {
    "1": "Supremo Tribunal Federal",
    "2": "Conselho Nacional de Justiça",
    "3": "Superior Tribunal de Justiça",
    "4": "Justiça Federal",
    "5": "Justiça do Trabalho",
    "6": "Justiça Eleitoral",
    "7": "Justiça Militar da União",
    "8": "Justiça Estadual",
    "9": "Justiça Militar Estadual",
}


def normalizar(numero: str) -> str:
    """Deixa só os 20 dígitos do número CNJ."""
    digitos = re.sub(r"\D", "", numero)
    if len(digitos) != 20:
        raise ValueError(
            f"número inválido: {numero!r} tem {len(digitos)} dígitos (esperado 20)"
        )
    return digitos


def resolver_alias(num20: str) -> str:
    """Descobre o alias do índice DataJud a partir dos dígitos J.TR do número.

    Layout do número (20 dígitos): NNNNNNN DD AAAA J TR OOOO
                                    seq(7) dv(2) ano(4) j(1) tr(2) orig(4)
    """
    j = num20[13]
    tr = num20[14:16]

    if j == "5":  # Justiça do Trabalho
        return "api_publica_tst" if tr == "00" else f"api_publica_trt{int(tr)}"
    if j == "8":  # Justiça Estadual
        uf = UF_POR_TR.get(tr)
        if not uf:
            raise ValueError(f"UF estadual desconhecida para TR={tr}")
        return f"api_publica_tj{uf}"
    if j == "4":  # Justiça Federal
        return "api_publica_stj" if tr == "00" else f"api_publica_trf{int(tr)}"
    if j == "3":  # Superior Tribunal de Justiça
        return "api_publica_stj"
    if j == "6":  # Justiça Eleitoral
        if tr == "00":
            return "api_publica_tse"
        uf = UF_POR_TR.get(tr)
        if not uf:
            raise ValueError(f"UF eleitoral desconhecida para TR={tr}")
        return f"api_publica_tre_{uf}"
    if j == "7":  # Justiça Militar da União
        return "api_publica_stm"
    if j == "9":  # Justiça Militar Estadual
        uf = UF_POR_TR_MILITAR.get(tr)
        if not uf:
            raise ValueError(f"Justiça Militar Estadual sem TJM para TR={tr}")
        return f"api_publica_tjm{uf}"
    if j == "1":
        raise ValueError(
            "STF não é coberto pela API Pública do DataJud; consulte o portal do STF"
        )
    raise ValueError(f"segmento do judiciário desconhecido: J={j}")


def consultar(alias: str, num20: str, tentativas: int = 4) -> dict:
    """POST na API Pública com retry/backoff para erros de rede e 429."""
    url = BASE.format(alias=alias)
    corpo = json.dumps({"size": 10, "query": {"match": {"numeroProcesso": num20}}})
    espera = 2.0
    ultimo_erro = None
    for _ in range(tentativas):
        req = urllib.request.Request(
            url,
            data=corpo.encode("utf-8"),
            method="POST",
            headers={"Authorization": API_KEY, "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429:  # rate limit — espera e tenta de novo
                ultimo_erro = e
                time.sleep(espera)
                espera *= 2
                continue
            detalhe = e.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(f"HTTP {e.code} em {url}: {detalhe}") from e
        except urllib.error.URLError as e:
            ultimo_erro = e
            time.sleep(espera)
            espera *= 2
    raise RuntimeError(f"falha ao consultar {url}: {ultimo_erro}")


def resumir(fonte: dict) -> str:
    """Monta um resumo legível de um _source do DataJud."""
    def nome(campo):
        v = fonte.get(campo)
        return v.get("nome") if isinstance(v, dict) else v

    linhas = []
    linhas.append(f"  Classe:   {nome('classe')}")
    assuntos = fonte.get("assuntos") or []
    if assuntos:
        nomes = ", ".join(a.get("nome", "?") for a in assuntos[:5])
        linhas.append(f"  Assuntos: {nomes}")
    linhas.append(f"  Órgão:    {nome('orgaoJulgador')}")
    linhas.append(f"  Grau:     {fonte.get('grau', '?')}")
    linhas.append(f"  Ajuizado: {fonte.get('dataAjuizamento', '?')}")
    linhas.append(f"  Sistema:  {fonte.get('sistema', {}).get('nome', fonte.get('sistema', '?'))}")

    movs = sorted(
        fonte.get("movimentos") or [],
        key=lambda m: m.get("dataHora", ""),
    )
    linhas.append(f"  Movimentações: {len(movs)} (últimas 5)")
    for m in movs[-5:]:
        data = (m.get("dataHora") or "")[:10]
        linhas.append(f"    - {data}  {m.get('nome', '?')}")
    return "\n".join(linhas)


def processar(numero: str, saida: Path, tribunal: str | None) -> bool:
    try:
        num20 = normalizar(numero)
    except ValueError as e:
        print(f"[ERRO] {e}", file=sys.stderr)
        return False

    alias = f"api_publica_{tribunal}" if tribunal else None
    try:
        if alias is None:
            alias = resolver_alias(num20)
    except ValueError as e:
        print(f"[ERRO] {numero}: {e}", file=sys.stderr)
        return False

    j = num20[13]
    print(f"\n{'='*60}\n{numero}")
    print(f"  Justiça:  {SEGMENTOS.get(j, '?')}  →  índice {alias}")

    try:
        dados = consultar(alias, num20)
    except RuntimeError as e:
        print(f"[ERRO] {e}", file=sys.stderr)
        return False

    hits = dados.get("hits", {}).get("hits", [])
    if not hits:
        print("  Nenhum registro encontrado (verifique o número ou o tribunal).")
        return False

    saida.mkdir(parents=True, exist_ok=True)
    destino = saida / f"{num20}.json"
    destino.write_text(
        json.dumps([h["_source"] for h in hits], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(resumir(hits[0]["_source"]))
    print(f"  → salvo em {destino}")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description="Baixa processos pela API Pública do DataJud (CNJ)")
    ap.add_argument("numeros", nargs="*", help="número(s) do processo (com ou sem pontuação)")
    ap.add_argument("--arquivo", help="arquivo texto com um número por linha")
    ap.add_argument("--saida", default="processos", help="pasta de saída (padrão: processos/)")
    ap.add_argument("--tribunal", help="força o alias do tribunal, ex.: tjsp, trt2, trf3")
    args = ap.parse_args()

    numeros = list(args.numeros)
    if args.arquivo:
        conteudo = Path(args.arquivo).read_text(encoding="utf-8")
        numeros += [l.strip() for l in conteudo.splitlines() if l.strip()]
    if not numeros:
        ap.error("informe ao menos um número ou --arquivo")

    saida = Path(args.saida)
    ok = 0
    for i, numero in enumerate(numeros):
        if processar(numero, saida, args.tribunal):
            ok += 1
        if i < len(numeros) - 1:
            time.sleep(0.5)  # espaça as requisições (chave compartilhada)

    print(f"\n{'='*60}\nConcluído: {ok}/{len(numeros)} processo(s) baixado(s) em {saida}/")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
