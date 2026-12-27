#!/usr/bin/env python3
"""
Coleta "Outras Deduções da Receita" do ISS (DCA Anexo I-C, Siconfi) por município, 2019-2025.

Por que existe: dca_detalhes[ano][cod]["valor"] guarda a receita bruta do ISS. Restituições, descontos e retificações lançados em
"Outras Deduções da Receita" não ficam com o município e devem sair da base (mesma lógica já adotada para o ICMS estadual em
collect-dca-outras-deducoes.py).

Saída: data/dca-iss-deducoes.json  {_meta, por_ano: {ano: {cod: [dedução, receita bruta consultada]}}}; só entram deduções maiores que zero.
A receita bruta vai junto para conferir que a dedução se refere ao mesmo valor de ISS que está na base.

Uso (da raiz do repositório):  python3 data/collect-dca-iss-deducoes.py [ANO ...] [--workers 8]
Retomável: o andamento fica em data/.dca-iss-deducoes-parcial.json, apagado ao final.
"""
import importlib.util
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "dca-iss-deducoes.json"
PARCIAL = HERE / ".dca-iss-deducoes-parcial.json"
CONTA = {True: "RO1.1.1.4.51.1.0", False: "RO1.1.1.8.02.3.0"}   # PCASP 2022 em diante / antes
BRUTA, DED = "Receitas Brutas Realizadas", "Outras Deduções da Receita"

spec = importlib.util.spec_from_file_location("collect_rreo", HERE / "collect-rreo-municipios.py")
RREO = importlib.util.module_from_spec(spec)
spec.loader.exec_module(RREO)


def coletar(par):
    ano, cod = par
    d = RREO.buscar(f"https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca?an_exercicio={ano}&no_anexo=DCA-Anexo%20I-C&id_ente={cod}")
    if d is None:
        return None
    v = {x["coluna"]: x["valor"] for x in d.get("items") or [] if x["cod_conta"] == CONTA[int(ano) >= 2022]}
    return [abs(v.get(DED) or 0), v.get(BRUTA)]


def main():
    args = sys.argv[1:]
    workers = int(args[args.index("--workers") + 1]) if "--workers" in args else 8
    anos = [a for a in args if a.isdigit() and len(a) == 4] or [str(a) for a in range(2019, 2026)]
    det = json.loads((HERE / "reforma-tributaria.json").read_text(encoding="utf-8"))["dca_detalhes"]
    feito = json.loads(PARCIAL.read_text()) if PARCIAL.exists() else {}
    pares = [(a, c) for a in anos for c, x in det[a].items() if x.get("uf") != "DF" and feito.get(f"{a}:{c}") is None]
    print(f"{len(pares)} consultas", flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for i, ((a, c), r) in enumerate(zip(pares, ex.map(coletar, pares)), 1):
            feito[f"{a}:{c}"] = r
            if i % 1000 == 0:
                PARCIAL.write_text(json.dumps(feito))
                print(f"  {i}/{len(pares)} {time.time() - t0:.0f}s", flush=True)
    PARCIAL.write_text(json.dumps(feito))
    falhas = [k for k, r in feito.items() if r is None]
    if falhas:
        raise SystemExit(f"{len(falhas)} consultas falharam; rode de novo para completar.")
    ant = json.loads(OUT.read_text(encoding="utf-8"))["por_ano"] if OUT.exists() else {}
    por_ano = {**ant, **{a: {} for a in anos}}
    for k, r in sorted(feito.items()):
        a, c = k.split(":")
        if r[0] > 0:
            por_ano[a][c] = r
    OUT.write_text(json.dumps({"_meta": {"fonte": "DCA Anexo I-C, Siconfi/Tesouro Nacional", "coletado_em": date.today().isoformat(),
                                         "conteudo": "por_ano[ano][código IBGE] = [outras deduções do ISS, receita bruta do ISS], em R$ correntes"},
                               "por_ano": dict(sorted(por_ano.items()))}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    PARCIAL.unlink()
    print({a: len(v) for a, v in por_ano.items()})


if __name__ == "__main__":
    main()
