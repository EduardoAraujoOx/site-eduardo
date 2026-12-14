#!/usr/bin/env python3
"""
Checagem estatística da mudança do φ de destino composto entre a POF 2017-18 e a POF 2024-25 (base monetária nas duas):
erro-padrão amostral por UF, teste z da diferença e propagação ao coeficiente final (com compras governamentais e cota-parte).

  - 2024-25: bootstrap com os 200 pesos de replicação do IBGE (PESOS_REPLICACAO.txt);
  - 2017-18 (sem pesos de replicação): bootstrap de Rao-Wu (UPA dentro de estrato, 200 réplicas); validado em 2024-25
    contra o bootstrap do IBGE (razão mediana dos erros-padrão ~1,01);
  - UFs e pesquisas tratadas como amostras independentes; só erro amostral (não inclui erro do Censo, escolhas de método
    ou diferenças de questionário entre as POFs).
O IC95 do coeficiente final vem dos 200 sorteios da POF nova; P(novo > atual) compara com sorteios independentes da POF antiga
(e, no campo *_vs_site, com o φ atualmente publicado, consumo total 2017-18, tratado como ponto fixo + erro Rao-Wu do total).

Uso: POF_WORK=/caminho python3 data/pof2425/checagem-significancia-pof2425.py
Saída: data/pof2425-checagem-significancia.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phi_pipeline as pp  # noqa: E402
import phi_rotas as pr  # noqa: E402

DATA = Path(pp.D)
sys.path.insert(0, str(DATA))
import rateio_consumo_compras as rcc  # noqa: E402

UFL, K = pr.UFL, pr.K
EPS = 0.79
OUT = DATA / "pof2425-checagem-significancia.json"


def raowu(b, rng, R=200):
    d = b.uc[["ESTRATO_POF", "COD_UPA"]].copy()
    d["i"] = np.arange(len(d))
    g = d.groupby(["ESTRATO_POF", "COD_UPA"])["i"].apply(list).reset_index()
    est = g["ESTRATO_POF"].values
    idx = g["i"].values
    out = np.ones((len(d), R))
    for r in range(R):
        f = np.ones(len(g))
        for e in np.unique(est):
            sel = np.where(est == e)[0]
            n = len(sel)
            if n < 2:
                continue
            f[sel] = n / (n - 1) * rng.multinomial(n - 1, [1.0 / n] * n)
        for j, ids in enumerate(idx):
            out[ids, r] = f[j]
    return out


def main():
    rd = pr.renda_json()
    b17 = pr.Base(pp.monta_uc("2017", mon=True), 954.0)
    b24 = pr.Base(pp.monta_uc("2024", mon=True), 1518.0)
    a17 = pr.entradas(rd, "2018", "2022")
    a24 = pr.entradas(rd, [2024, 2025], "2022")
    c17, _ = pr.composto(b17, b17.peso, *a17, EPS)
    c24, _ = pr.composto(b24, b24.peso, *a24, EPS)
    rep = pd.read_fwf(pp.WORK + "pof2425/Dados/PESOS_REPLICACAO.txt", widths=[9, 2] + [15] * 200, header=None)
    rep.columns = ["COD_UPA", "NUM_DOM"] + [f"r{i}" for i in range(200)]
    W24 = b24.uc[["COD_UPA", "NUM_DOM"]].merge(rep, on=["COD_UPA", "NUM_DOM"], how="left")[[f"r{i}" for i in range(200)]].values
    d24 = np.array([pr.composto(b24, W24[:, r], *a24, EPS)[0] for r in range(200)])
    rng = np.random.default_rng(20261202)
    F17 = raowu(b17, rng)
    d17 = np.array([pr.composto(b17, b17.peso * F17[:, r], *a17, EPS)[0] for r in range(200)])
    F24 = raowu(b24, rng)
    d24rw = np.array([pr.composto(b24, b24.peso * F24[:, r], *a24, EPS)[0] for r in range(200)])
    razao_rw = float(np.median(d24rw.std(0, ddof=1) / d24.std(0, ddof=1)))
    ep17, ep24 = d17.std(0, ddof=1), d24.std(0, ddof=1)
    dd = c24 - c17
    z = dd / np.hypot(ep17, ep24)

    cur = json.loads((DATA / "phi-dest-pof-censo.json").read_text(encoding="utf-8"))
    fe, fm = cur["frac_estado_pct"] / 100, cur["frac_muni_pct"] / 100
    cuf = json.loads((DATA / "coeficientes-uf.json").read_text(encoding="utf-8"))
    compras = json.loads((DATA / "compras-governamentais-dca.json").read_text(encoding="utf-8"))
    cpt = json.loads((DATA / "coeficientes-municipios.json").read_text(encoding="utf-8"))["municipios"]
    popm = json.loads((DATA / "populacao-municipios-media-2019-2026.json").read_text(encoding="utf-8"))["municipios"]
    pops = {}
    for cod, r_ in cpt.items():
        if r_["uf"] != "DF" and cod in popm:
            pops.setdefault(r_["uf"], {})[cod] = popm[cod]["pop_media"]
    df_uf = {u for u in UFL if cuf["por_uf"].get(u, {}).get("is_df")}
    zero = rcc.phi_compras_por_uf({u: 0.0 for u in UFL}, UFL, df_uf, fe, fm, compras, pops)
    thE, thM = rcc.THETA_E, rcc.THETA_M
    sE = np.array([zero[u]["phi_E"] / thE for u in UFL])
    sM = np.array([zero[u]["phi_M"] / thM for u in UFL])
    aE, aM = fe / 0.75, fm - fe / 3
    isdf = np.array([u in df_uf for u in UFL])

    def fin(phi):
        p = np.asarray(phi) / 100
        pE = (1 - thE) * p + thE * sE
        pM = (1 - thM) * p + thM * sM
        return np.where(isdf, aE * pE + aM * pM, fe * pE) * 100, np.where(isdf, 0.0, aM * pM + fe / 3 * pE) * 100

    repo = json.loads((DATA / "phi-dest-robusto-pof1718.json").read_text(encoding="utf-8"))["por_uf"]
    phi_site = np.array([repo[u]["phi_robusto_pct"] for u in UFL])
    e17, m17 = fin(c17)
    e24, m24 = fin(c24)
    eS, mS = fin(phi_site)
    t17, t24, tS = e17 + m17, e24 + m24, eS + mS
    tot24 = np.array([sum(fin(v)) for v in d24])
    tot17 = np.array([sum(fin(v)) for v in d17])
    r3 = np.random.default_rng(5)
    i1, i2 = r3.integers(0, 200, 4000), r3.integers(0, 200, 4000)
    por_uf = {}
    for i, u in enumerate(UFL):
        lo, hi = np.percentile(tot24[:, i], [2.5, 97.5])
        por_uf[u] = {"phi_site_pct": float(phi_site[i]), "phi_monetario_1718_pct": float(c17[i]), "ep_1718_pp": float(ep17[i]),
                     "phi_monetario_2425_pct": float(c24[i]), "ep_2425_pp": float(ep24[i]), "delta_pp": float(dd[i]), "z": float(z[i]),
                     "significativo_95": bool(abs(z[i]) > 1.96), "significativo_bonferroni": bool(abs(z[i]) > 2.99),
                     "coef_total_site_pct": float(tS[i]), "coef_total_novo_pct": float(t24[i]), "coef_total_ic95_pct": [float(lo), float(hi)],
                     "p_novo_maior_que_1718": float((tot24[i1, i] - tot17[i2, i] > 0).mean() * 100)}
    saida = {"_meta": {"descricao": "Erro amostral e significância da mudança do φ de destino composto (base monetária) entre a POF 2017-18 e a 2024-25",
                       "eps_rota_B": EPS, "razao_mediana_ep_raowu_sobre_ibge_2425": razao_rw,
                       "n_significativas_95": int((abs(z) > 1.96).sum()), "n_significativas_bonferroni": int((abs(z) > 2.99).sum())},
             "por_uf": por_uf}
    OUT.write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
    es = por_uf["ES"]
    print("ES: φ %.3f -> %.3f (z %.2f); coef. total %.3f -> %.3f, IC95 %s" % (es["phi_monetario_1718_pct"], es["phi_monetario_2425_pct"], es["z"], es["coef_total_site_pct"], es["coef_total_novo_pct"], [round(x, 3) for x in es["coef_total_ic95_pct"]]))
    print("significativas a 95%%: %d | Bonferroni: %d | razão Rao-Wu/IBGE: %.3f" % (saida["_meta"]["n_significativas_95"], saida["_meta"]["n_significativas_bonferroni"], razao_rw))


if __name__ == "__main__":
    main()
