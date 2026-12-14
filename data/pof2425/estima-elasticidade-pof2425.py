#!/usr/bin/env python3
"""
Elasticidade-renda do consumo com os microdados das duas POFs, base MONETÁRIA (V9002 de 1 a 6) e consumo total, mesmos
estimadores de data/estima-elasticidade-pof.py: (a) MQO log-log domiciliar ponderado por pessoas; (b) log-log nas médias
de 20 quantis; (c) entre células UF x situação; (d) entre estratos amostrais da POF. O IV (escolaridade da pessoa de
referência) não é reestimado: o registro de moradores da POF 2024-25 não traz anos de estudo no layout publicado.

Uso: POF_WORK=/caminho python3 data/pof2425/estima-elasticidade-pof2425.py
Saída: data/pof-elasticidade-consumo-pof2425.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phi_pipeline as pp  # noqa: E402
import phi_rotas as pr  # noqa: E402

OUT = Path(pp.D) / "pof-elasticidade-consumo-pof2425.json"


def estima(ano, mon, SM):
    uc = pp.monta_uc(ano, mon=mon)
    b = pr.Base(uc, SM)
    be, se, bq, sq = pr.elasticidade(b)
    u = b.uc.copy()
    u["w"] = u["peso"] * u["pessoas"]
    u["renda_pc"] = u["renda"] / u["pessoas"]
    u["cons"] = u[pp.CATS].sum(axis=1) - (0 if mon else u["alug_imput"])     # total: exclui só o aluguel imputado, como cons_monet de 2017-18
    u = u[(u["renda"] > 0) & (u["cons"] > 0)]
    cel = u.groupby(["UF", "sit"]).apply(lambda s: pd.Series({"renda": np.average(s["renda_pc"], weights=s["w"]), "cons": np.average(s["cons"] / s["pessoas"], weights=s["w"]), "w": s["w"].sum()}), include_groups=False).reset_index()
    bu, su = pr.wols(np.log(cel["renda"].values), np.log(cel["cons"].values), cel["w"].values)
    est = u.groupby("ESTRATO_POF").apply(lambda s: pd.Series({"renda": np.average(s["renda_pc"], weights=s["w"]), "cons": np.average(s["cons"] / s["pessoas"], weights=s["w"]), "w": s["w"].sum(), "n": len(s)}), include_groups=False).reset_index()
    est = est[est["n"] >= 30]
    bs, ss = pr.wols(np.log(est["renda"].values), np.log(est["cons"].values), est["w"].values)
    return {"elasticidade_domiciliar": round(float(be), 4), "ep_domiciliar": round(float(se), 4), "elasticidade_quantis20": round(float(bq), 4), "ep_quantis20": round(float(sq), 4),
            "entre_uf_situacao": {"n_celulas": int(len(cel)), "elasticidade": round(float(bu), 4), "ep": round(float(su), 4)},
            "entre_estratos": {"n_estratos": int(len(est)), "elasticidade": round(float(bs), 4), "ep": round(float(ss), 4)}}


def main():
    saida = {"_meta": {"fonte": "POF 2017-18 e 2024-25, microdados IBGE", "monetario": "aquisições com V9002 de 1 a 6 (aluguel imputado e demais não monetárias fora)",
                       "total": "consumo total (domiciliar e quantis incluem o aluguel imputado; 'entre' o exclui, como em pof-elasticidade-consumo.json)"}}
    for ano, SM, nome in (("2017", 954.0, "pof_2017_18"), ("2024", 1518.0, "pof_2024_25")):
        saida[nome] = {"monetario": estima(ano, True, SM), "total": estima(ano, False, SM)}
        print(nome, json.dumps(saida[nome], ensure_ascii=False))
    OUT.write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
