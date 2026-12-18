#!/usr/bin/env python3
"""
Receita corrente líquida (RCL) e receitas correntes dos municípios, para contextualizar o resultado da reforma no orçamento
(Painel Vertex: "quanto a variação de receita representa da RCL").

Fonte: SICONFI/STN (API de dados abertos), RREO Anexo 03 (Demonstrativo da Receita Corrente Líquida), 6º bimestre de 2025,
coluna "TOTAL (ÚLTIMOS 12 MESES)". Os valores são nominais de 2025, o ano-base do painel (as projeções estão em R$ de 2025).
Se o município não entregou o 6º bimestre de 2025, usa o de 2024 e registra o ano em "ano".

Complemento: a receita corrente BRUTA do exercício de 2025 na DCA (Anexo I-C, conta 1.0.0.0.00.0.0, "Receitas Brutas Realizadas"),
que quase todos os municípios entregam e que cobre os que não têm o RREO Anexo 03 (cerca de 40% não entregam esse demonstrativo).
A DCA traz a receita bruta, sem as deduções da RCL; por isso as duas medidas ficam em campos separados.

Saída: data/rcl-municipios.json  {_meta, municipios: {cod: {ano, rcl, receitas_correntes, ano_dca, receita_corrente_dca}}}
Municípios sem demonstrativo entregue ficam com null. Retoma de onde parou (cache em data/raw/rcl-municipios.jsonl).
Uso (a partir da raiz do repositório): python3 data/collect-rcl-municipios.py [--threads 6]
"""
import argparse
import json
import random
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
BASE = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo"
COLUNA = "TOTAL (ÚLTIMOS 12 MESES)"
CONTA_RCL = "RECEITA CORRENTE LÍQUIDA (III) = (I - II)"
CONTA_RC = "RECEITAS CORRENTES (I)"
CACHE = HERE / "raw" / "rcl-municipios.jsonl"
CACHE_DCA = HERE / "raw" / "rc-dca-municipios.jsonl"
BASE_DCA = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca"
CONTA_DCA = "RO1.0.0.0.00.0.0"
OUT = HERE / "rcl-municipios.json"
trava = threading.Lock()


def consulta(cod, ano):
    q = urllib.parse.urlencode({"an_exercicio": ano, "nr_periodo": 6, "co_tipo_demonstrativo": "RREO",
                                "no_anexo": "RREO-Anexo 03", "id_ente": cod})
    for tentativa in range(6):
        try:
            with urllib.request.urlopen(f"{BASE}?{q}", timeout=60) as r:
                return json.load(r).get("items", [])
        except Exception:
            time.sleep(1.5 * (tentativa + 1) + random.random())
    raise RuntimeError(f"falha ao consultar {cod}/{ano}")


def busca_dca(cod):
    """Receita corrente bruta da DCA de 2025 (Anexo I-C); None se o município não entregou."""
    q = urllib.parse.urlencode({"an_exercicio": 2025, "no_anexo": "DCA-Anexo I-C", "id_ente": cod})
    for tentativa in range(6):
        try:
            with urllib.request.urlopen(f"{BASE_DCA}?{q}", timeout=60) as r:
                itens = json.load(r).get("items", [])
            break
        except Exception:
            time.sleep(1.5 * (tentativa + 1) + random.random())
    else:
        raise RuntimeError(f"falha ao consultar a DCA de {cod}")
    for it in itens:
        if it.get("cod_conta") == CONTA_DCA and it.get("coluna") == "Receitas Brutas Realizadas":
            return {"cod": cod, "ano_dca": 2025, "receita_corrente_dca": round(it["valor"], 2)}
    return {"cod": cod, "ano_dca": None, "receita_corrente_dca": None}


def extrai(itens):
    rcl = rc = None
    for it in itens:
        if it.get("coluna") != COLUNA:
            continue
        if it.get("conta") == CONTA_RCL:
            rcl = it.get("valor")
        elif it.get("conta") == CONTA_RC:
            rc = it.get("valor")
    return rcl, rc


def busca(cod):
    for ano in (2025, 2024):
        rcl, rc = extrai(consulta(cod, ano))
        if rcl is not None:
            return {"cod": cod, "ano": ano, "rcl": round(rcl, 2), "receitas_correntes": None if rc is None else round(rc, 2)}
    return {"cod": cod, "ano": None, "rcl": None, "receitas_correntes": None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--threads", type=int, default=6)
    args = ap.parse_args()
    cods = sorted(json.load(open(HERE / "painel-municipios" / "index.json", encoding="utf-8"))["municipios"])
    feitos = {}
    if CACHE.exists():
        for linha in CACHE.read_text(encoding="utf-8").splitlines():
            if linha.strip():
                r = json.loads(linha)
                feitos[r["cod"]] = r
    pendentes = [c for c in cods if c not in feitos]
    print(f"{len(cods)} municípios; {len(feitos)} já coletados; {len(pendentes)} a coletar com {args.threads} threads", flush=True)
    CACHE.parent.mkdir(exist_ok=True)
    contador = {"n": 0}

    def tarefa(cod):
        r = busca(cod)
        with trava:
            with open(CACHE, "a", encoding="utf-8") as f:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            feitos[cod] = r
            contador["n"] += 1
            if contador["n"] % 250 == 0:
                print(f"  {contador['n']}/{len(pendentes)}", flush=True)

    with ThreadPoolExecutor(max_workers=args.threads) as ex:
        list(ex.map(tarefa, pendentes))

    # segunda coleta: receita corrente bruta na DCA de 2025 (retomável, como a primeira)
    dca = {}
    if CACHE_DCA.exists():
        for linha in CACHE_DCA.read_text(encoding="utf-8").splitlines():
            if linha.strip():
                r = json.loads(linha)
                dca[r["cod"]] = r
    pend_dca = [c for c in cods if c not in dca]
    print(f"DCA 2025: {len(dca)} já coletados; {len(pend_dca)} a coletar", flush=True)
    cont2 = {"n": 0}

    def tarefa_dca(cod):
        r = busca_dca(cod)
        with trava:
            with open(CACHE_DCA, "a", encoding="utf-8") as f:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            dca[cod] = r
            cont2["n"] += 1
            if cont2["n"] % 250 == 0:
                print(f"  DCA {cont2['n']}/{len(pend_dca)}", flush=True)

    with ThreadPoolExecutor(max_workers=args.threads) as ex:
        list(ex.map(tarefa_dca, pend_dca))

    mun = {c: {"ano": feitos[c]["ano"], "rcl": feitos[c]["rcl"], "receitas_correntes": feitos[c]["receitas_correntes"],
               "ano_dca": dca[c]["ano_dca"], "receita_corrente_dca": dca[c]["receita_corrente_dca"]} for c in cods}
    ok = sum(1 for v in mun.values() if v["rcl"])
    ok_dca = sum(1 for v in mun.values() if v["receita_corrente_dca"])
    meta = {"fonte": "SICONFI/STN, RREO Anexo 03 (Demonstrativo da Receita Corrente Líquida), 6º bimestre, total dos últimos 12 meses",
            "ano_base": 2025, "unidade": "R$ nominais do ano indicado em cada município (2025, salvo onde 'ano' for 2024)",
            "fonte_dca": "SICONFI/STN, DCA 2025, Anexo I-C, conta 1.0.0.0.00.0.0 (Receitas Correntes), Receitas Brutas Realizadas, em R$ nominais de 2025",
            "coletado_em": date.today().isoformat(), "municipios": len(cods), "com_rcl": ok, "sem_rcl": len(cods) - ok,
            "com_receita_corrente_dca": ok_dca,
            "observacao": "Município que não entregou o demonstrativo fica com valores nulos. A RCL (RREO) é líquida de deduções; a receita corrente da DCA é bruta."}
    OUT.write_text(json.dumps({"_meta": meta, "municipios": mun}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Salvo em {OUT}: {ok} com RCL (RREO), {ok_dca} com receita corrente (DCA), {sum(1 for v in mun.values() if not v['rcl'] and not v['receita_corrente_dca'])} sem nenhuma das duas.")


if __name__ == "__main__":
    main()
