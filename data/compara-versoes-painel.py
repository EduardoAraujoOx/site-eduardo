#!/usr/bin/env python3
"""
Compara o resultado municipal de 2033 entre duas versões de data/painel-municipios/ (dois commits do git) e resume
quantos municípios mudaram e quais mudaram mais. Alimenta o campo "municipios_alterados" de historico-versoes.json.

Uso (a partir da raiz do repositório):  python3 data/compara-versoes-painel.py <ref_anterior> [<ref_nova>=HEAD]
Saída: JSON no stdout.
"""
import json
import os
import statistics as st
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def carrega(ref):
    out = {}
    for f in sorted((RAIZ / "data" / "painel-municipios").glob("??.json")):
        r = subprocess.run(["git", "show", f"{ref}:data/painel-municipios/{f.name}"], capture_output=True, text=True, cwd=RAIZ)
        if r.returncode:
            continue
        for cod, m in json.loads(r.stdout)["municipios"].items():
            out[cod] = (m["nome"], m["uf"], m["variacao_por_ano"]["2033"])
    return out


def main():
    ant_ref = sys.argv[1]
    nov_ref = sys.argv[2] if len(sys.argv) > 2 else "HEAD"
    ant, nov = carrega(ant_ref), carrega(nov_ref)
    comuns = [c for c in ant if c in nov]
    d = {c: (nov[c][2] - ant[c][2]) * 100 for c in comuns}
    sinal = lambda v: v > 0.0005
    trocaram = [c for c in comuns if sinal(ant[c][2]) != sinal(nov[c][2]) and abs(nov[c][2] - ant[c][2]) > 0.0005]
    maiores = sorted(comuns, key=lambda c: -abs(d[c]))[:8]
    print(json.dumps({
        "comparado_com": f"resultado de 2033 em {ant_ref}",
        "indicador": "variação da receita em 2033 frente ao cenário sem a reforma, em pontos percentuais",
        "total_municipios": len(comuns),
        "mais_de_0_5_pp": sum(1 for x in d.values() if abs(x) > 0.5),
        "mais_de_2_pp": sum(1 for x in d.values() if abs(x) > 2),
        "mais_de_5_pp": sum(1 for x in d.values() if abs(x) > 5),
        "mais_de_10_pp": sum(1 for x in d.values() if abs(x) > 10),
        "mudaram_de_sinal": len(trocaram),
        "mediana_da_mudanca_pp": round(st.median(d.values()), 2),
        "maiores_mudancas": [{"cod": c, "nome": nov[c][0], "uf": nov[c][1], "antes": round(ant[c][2], 4),
                              "depois": round(nov[c][2], 4)} for c in maiores],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
