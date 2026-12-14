#!/usr/bin/env python3
"""
φ de destino composto (três rotas) com a POF 2024-25, base MONETÁRIA. Substitui data/phi-dest-robusto.json
(a versão com a POF 2017-18 fica preservada em data/phi-dest-robusto-pof1718.json).

O desenho é o de data/estima-phi-destino-robusto.py (rotas A, B e C, composto, variantes, validação leave-one-UF-out),
reproduzido com a POF 2017-18 com diferença < 1e-13 p.p. em todas as rotas (ver README.md desta pasta). O que muda:

  1. Base monetária. Entram só as aquisições monetárias (V9002 de 1 a 6: dinheiro e cartão, para a UC ou para outra UC).
     Ficam de fora doação, retirada do negócio, troca, produção própria e "outra" (inclui o aluguel imputado). Fundamento:
     LC 214/2025, art. 4º (o IBS incide sobre operações onerosas; as não onerosas só nas hipóteses expressas, art. 5º).
  2. Salário mínimo das classes: R$ 1.518 (jan/2025, referência dos valores deflacionados da POF 2024-25; as classes das
     tabelas do IBGE são múltiplos de 1.518).
  3. Rota B: a intensidade da POF 2024-25 (renda relativa média da PNAD Contínua 2024-25) é alinhada ao ano do Censo
     (2022): A x (renda_rel_2022 / renda_rel_POF)^eps. É o espelho da versão anterior (2018 -> 2022), preservando a
     estrutura de três rotas. Com A e C apenas, o ES muda < 0,01 p.p.
  4. eps (elasticidade-renda do consumo monetário) reestimada nos microdados 2024-25: 0,785, arredondada a 0,79
     (2017-18, mesmo estimador: 0,788).
  5. Alimentos: a classificação de alíquota zero por família de produto (antigos quadros 63-79) é preservada pelo código
     da POF nova (3QQxxx); a família 89 ("outros" cereais, leguminosas, farinhas, massas, tubérculos, açúcar, legumes,
     verduras) é tratada como alíquota zero; classificá-la como reduzida não altera o ES.

Insumos (em POF_WORK, ver README): microdados 2024-25 (Dados_20261127.zip), tradutor da despesa geral convertido em xlsx,
pesos de replicação (para o erro-padrão), e, com --validar-2017, os microdados 2017-18.

Uso: POF_WORK=/caminho python3 data/pof2425/estima-phi-destino-robusto-pof2425.py [--sem-bootstrap] [--validar-2017]
Saída: data/phi-dest-robusto.json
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
OUT = DATA / "phi-dest-robusto.json"
SM_2425 = 1518.0
UFL, K = pr.UFL, pr.K


def gobetti_t1():
    g = json.loads((DATA / "gobetti-2023-perdas-ganhos-uf.json").read_text(encoding="utf-8"))
    t1 = g["tabela1_static"]
    return {u["uf"]: u["pos"] / t1["total_pos"] * 100 for u in t1["ufs"]}


def bruto_pof_censo():
    pof = json.loads((DATA / "pof-2024-2025-despesa-uf.json").read_text(encoding="utf-8"))["despesa_por_uf"]
    cen = json.loads((DATA / "censo-2022-domicilios-uf.json").read_text(encoding="utf-8"))["por_uf"]
    x = {u: pof[u]["total"] * cen[u]["domicilios_particulares_ocupados"] for u in UFL}
    s = sum(x.values())
    return {u: 100 * v / s for u, v in x.items()}


def main():
    com_boot = "--sem-bootstrap" not in sys.argv
    rd = pr.renda_json()
    for a in ("2024", "2025"):
        assert a in rd["pnadc_renda_media_pc"], f"PNAD Contínua {a} ausente em renda-uf-censo-pnadc.json (rode collect-renda-uf-censo-pnadc.py)"
    uc = pp.monta_uc("2024", mon=True)
    b = pr.Base(uc, SM_2425)
    el = pr.elasticidade(b)
    eps = round(float(el[0]), 2)
    pop22, cl22, r0, r1 = pr.entradas(rd, [2024, 2025], "2022")
    comp, (A, B, C) = pr.composto(b, b.peso, pop22, cl22, r0, r1, eps)
    va = pr.variantes(b, b.peso, pop22, cl22, r0, r1)
    col = b.cons
    A0, B0, C0 = pr.rotas(b, col, b.peso, pop22, cl22, r0, r1, eps)
    brutas = {"A_bruto": A0, "B_bruto": B0, "C_bruto": C0}
    valid = pr.validacao_loo(b)
    erro_est = valid["classes_kappa_regional"]["erro_relativo_medio_pct"] / 100

    ep = None
    if com_boot:
        rep = pd.read_fwf(pp.WORK + "pof2425/Dados/PESOS_REPLICACAO.txt", widths=[9, 2] + [15] * 200, header=None)
        rep.columns = ["COD_UPA", "NUM_DOM"] + [f"r{i}" for i in range(200)]
        W = b.uc[["COD_UPA", "NUM_DOM"]].merge(rep, on=["COD_UPA", "NUM_DOM"], how="left")[[f"r{i}" for i in range(200)]].values
        assert not np.isnan(W).any()
        boot = np.array([pr.composto(b, W[:, r], pop22, cl22, r0, r1, eps)[0] for r in range(200)])
        ep = boot.std(axis=0, ddof=1)

    gob, bru = gobetti_t1(), bruto_pof_censo()

    def rmse(x, y):
        return round(float(np.sqrt(np.mean([(x[u] - y[u]) ** 2 for u in UFL]))), 3)

    cdic = {u: float(comp[i]) for i, u in enumerate(UFL)}
    comparacao = {"phi_atual_POFxCenso_bruto": {"rmse_pp_vs_composto": rmse(cdic, bru), "PR": round(bru["PR"], 3), "rmse_pp_vs_gobetti": rmse(bru, gob)},
                  "gobetti_2023": {"rmse_pp_vs_composto": rmse(cdic, gob), "PR": round(gob["PR"], 3)},
                  "composto": {"PR": round(cdic["PR"], 3), "rmse_pp_vs_gobetti": rmse(cdic, gob)}}
    for nome, v in (("A", A), ("B", B), ("C", C)):
        d = {u: float(v[i]) for i, u in enumerate(UFL)}
        comparacao["rota_" + nome] = {"PR": round(d["PR"], 3), "rmse_pp_vs_gobetti": rmse(d, gob)}

    ant = json.loads((DATA / "phi-dest-robusto-pof1718.json").read_text(encoding="utf-8"))["por_uf"] if (DATA / "phi-dest-robusto-pof1718.json").exists() else {}
    por_uf = {}
    for i, u in enumerate(UFL):
        rs = [A[i], B[i], C[i]]
        disp = float(np.std(rs)) / comp[i]
        vs = [v[i] for v in va.values()]
        por_uf[u] = {"phi_robusto_pct": float(comp[i]), "rota_A_pct": float(A[i]), "rota_B_pct": float(B[i]), "rota_C_pct": float(C[i]),
                     "faixa_variantes_pct": [float(min(vs)), float(max(vs))], "dispersao_rotas_rel": disp,
                     "incerteza_rel": float(np.sqrt(disp ** 2 + erro_est ** 2)), "phi_atual_bruto_pct": bru[u]}
        if ep is not None:
            por_uf[u]["erro_padrao_amostral_pp"] = float(ep[i])
        if u in ant:
            por_uf[u]["phi_robusto_pof1718_pct"] = ant[u]["phi_robusto_pct"]
    saida = {"_meta": {"descricao": "φ de destino robusto (base tributável monetária, três rotas, composto), POF 2024-25; alimenta o modelo via build-phi-dest-pof-censo.py",
                       "rotas": {"A": "POF 2024-25 base tributável monetária por pessoa x moradores Censo 2022",
                                 "B": "A x (renda relativa PNAD Contínua 2022 / média 2024-25)^eps, eps = %.2f" % eps,
                                 "C": "classes de renda do Censo 2022 (SM de R$ 1.518 na POF) x base tributável por pessoa/classe da POF (encolhimento regional 0,5)"},
                       "pesos_base": "LC 214/2025, cenário S1 de teste-base-tributavel-pof.py (aluguel imputado e transporte coletivo fora; alimentação item a item)",
                       "base": "aquisições monetárias (V9002 de 1 a 6); LC 214/2025, art. 4º",
                       "erro_estrutural_rel": erro_est,
                       "elasticidade_monetaria_2425": {"domiciliar": float(el[0]), "ep_domiciliar": float(el[1]), "quantis20": float(el[2]), "ep_quantis20": float(el[3])},
                       "versao_anterior": "data/phi-dest-robusto-pof1718.json (POF 2017-18, consumo total)"},
             "validacao_leave_one_uf_out_POF": valid, "comparacao": comparacao, "por_uf": por_uf,
             "consumo_bruto_rotas_pct": {k: {u: float(v[i]) for i, u in enumerate(UFL)} for k, v in brutas.items()}}
    OUT.write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
    print("eps =", eps, "| soma φ =", round(float(comp.sum()), 6))
    print("validação (leave-one-UF-out):", json.dumps(valid, ensure_ascii=False))
    print("ES: composto %.4f | A %.4f B %.4f C %.4f | EP %s" % (comp[UFL.index("ES")], A[UFL.index("ES")], B[UFL.index("ES")], C[UFL.index("ES")], None if ep is None else round(float(ep[UFL.index("ES")]), 4)))
    print("salvo em", OUT)

    if "--validar-2017" in sys.argv:
        uc17 = pp.monta_uc("2017")                      # consumo total, como na versão anterior
        b17 = pr.Base(uc17, 954.0)
        p17, c17, a0, a1 = pr.entradas(rd, "2018", "2022")
        comp17, _ = pr.composto(b17, b17.peso, p17, c17, a0, a1, 0.75)
        ref = json.loads((DATA / "phi-dest-robusto-pof1718.json").read_text(encoding="utf-8"))["por_uf"]
        dif = max(abs(comp17[i] - ref[u]["phi_robusto_pct"]) for i, u in enumerate(UFL))
        print("validação com a POF 2017-18 (consumo total): máx |dif| vs phi-dest-robusto-pof1718.json = %.2e p.p." % dif)


if __name__ == "__main__":
    main()
