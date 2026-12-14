"""Rotas A, B e C, composto, variantes, validacao leave-one-UF-out e elasticidade-renda.
Espelha data/estima-phi-destino-robusto.py; vetorizado para permitir 200 replicas bootstrap."""
import json
import math
import urllib.request

import numpy as np
import pandas as pd

import phi_pipeline as pp

D = pp.D
CATS, PESOS, UFS = pp.CATS, pp.PESOS, pp.UFS
UFL = sorted(UFS.values())
K = len(UFL)
CLASSES = ["sem", "<=1/4", "1/4-1/2", "1/2-1", "1-2", "2-3", "3-5", "5-10", "10-15", "15-20", ">20"]
COD_CLASSE = ["9692", "9681", "9682", "9683", "9684", "9685", "9686", "9687", "9688", "9689", "9690"]
REG = {"RO": "N", "AC": "N", "AM": "N", "RR": "N", "PA": "N", "AP": "N", "TO": "N", "MA": "NE", "PI": "NE", "CE": "NE", "RN": "NE",
       "PB": "NE", "PE": "NE", "AL": "NE", "SE": "NE", "BA": "NE", "MG": "SE", "ES": "SE", "RJ": "SE", "SP": "SE", "PR": "S",
       "SC": "S", "RS": "S", "MS": "CO", "MT": "CO", "GO": "CO", "DF": "CO"}
REGL = ["N", "NE", "SE", "S", "CO"]
COD = {"RO": 11, "AC": 12, "AM": 13, "RR": 14, "PA": 15, "AP": 16, "TO": 17, "MA": 21, "PI": 22, "CE": 23, "RN": 24, "PB": 25, "PE": 26,
       "AL": 27, "SE": 28, "BA": 29, "MG": 31, "ES": 32, "RJ": 33, "SP": 35, "PR": 41, "SC": 42, "RS": 43, "MS": 50, "MT": 51, "GO": 52, "DF": 53}
INV = {str(v): k for k, v in COD.items()}


def renda_json(anos_extra=()):
    rd = json.load(open(D + "renda-uf-censo-pnadc.json", encoding="utf-8"))
    for ano in anos_extra:
        if str(ano) in rd["pnadc_renda_media_pc"]:
            continue
        u = f"https://apisidra.ibge.gov.br/values/t/7395/n3/all/n1/1/v/4196/p/{ano}?formato=json"
        for r in json.loads(urllib.request.urlopen(u, timeout=120).read())[1:]:
            k = "BR" if r["D1C"] == "1" else INV[r["D1C"]]
            rd["pnadc_renda_media_pc"].setdefault(str(ano), {})[k] = float(r["V"])
    return rd


def sh(v):
    v = np.asarray(v, float)
    return 100.0 * v / v.sum()


class Base:
    """arrays por UC para um ano da POF"""

    def __init__(self, uc, SM):
        uc = uc.copy()
        uc["uf"] = uc["UF"].astype(int).map(UFS)
        self.uf = uc["uf"].map({u: i for i, u in enumerate(UFL)}).values
        self.reg = uc["uf"].map(REG).map({r: i for i, r in enumerate(REGL)}).values
        self.pes = uc["pessoas"].values.astype(float)
        self.renda = uc["renda"].values.astype(float)
        self.peso = uc["peso"].values.astype(float)
        rpc = self.renda / self.pes
        bins = [-1, 1e-9] + [x * SM for x in (0.25, 0.5, 1, 2, 3, 5, 10, 15, 20)] + [1e12]
        self.cl = pd.cut(pd.Series(rpc), bins=bins, labels=False, right=True).values.astype(int)
        self.cons = uc[CATS].sum(axis=1).values
        self.base = {n: sum(uc[c].values * PESOS[n][c] for c in CATS) for n in ("S1", "S1a", "S1b")}
        self.uc = uc


def pc_uf(b, col, peso):
    w = peso * b.pes
    return np.bincount(b.uf, weights=col * peso, minlength=K) / np.bincount(b.uf, weights=w, minlength=K)


def kappa(b, col, peso, mask=None, vazio=None):
    w = peso * b.pes
    y = col / b.pes
    m = np.ones(len(w), bool) if mask is None else mask
    num = np.bincount(b.cl[m], weights=(w * y)[m], minlength=11)
    den = np.bincount(b.cl[m], weights=w[m], minlength=11)
    with np.errstate(invalid="ignore", divide="ignore"):
        k = np.where(den > 0, num / den, np.nan)
    if vazio is not None:
        k = np.where(np.isnan(k), vazio, k)
    return k


def rotas(b, col, peso, pop22, classes22, rel0, rel1, eps, lam=0.5):
    pc = pc_uf(b, col, peso)
    A = sh(pop22 * pc)
    B = sh(pop22 * pc * (rel1 / rel0) ** eps)
    kn = kappa(b, col, peso)
    if np.isnan(kn).any():     # replica bootstrap que zera uma classe rara: usa o kappa da amostra completa
        kn = np.where(np.isnan(kn), kappa(b, col, b.peso), kn)
    v = np.zeros(K)
    for u in range(K):
        r = REGL.index(REG[UFL[u]])
        kr = kappa(b, col, peso, mask=(b.reg == r), vazio=kn)
        k = lam * kr + (1 - lam) * kn
        v[u] = float(np.dot(classes22[u], k))
    return A, B, sh(v)


def composto(b, peso, pop22, classes22, rel0, rel1, eps, com_B=True, col=None):
    col = b.base["S1"] if col is None else col
    A, B, C = rotas(b, col, peso, pop22, classes22, rel0, rel1, eps)
    rs = [A, B, C] if com_B else [A, C]
    return sh(np.mean(rs, axis=0)), (A, B, C)


def entradas(rd, a0, a1):
    pop22 = np.array([rd["censo_2022"][u]["moradores"] for u in UFL])
    classes22 = np.array([[rd["classes_sm"][u][c] for c in COD_CLASSE] for u in UFL])
    pn = rd["pnadc_renda_media_pc"]

    def rel(a):
        anos = a if isinstance(a, (list, tuple)) else [a]
        return np.mean([[pn[str(x)][u] / pn[str(x)]["BR"] for u in UFL] for x in anos], axis=0)

    return pop22, classes22, rel(a0), rel(a1)


def variantes(b, peso, pop22, classes22, rel0, rel1):
    out = {}
    for nome in ("S1", "S1a", "S1b"):
        col = b.base[nome]
        out[f"A_{nome}"] = rotas(b, col, peso, pop22, classes22, rel0, rel1, 0.75)[0]
        for e in (0.5, 0.75, 1.0):
            out[f"B_{nome}_eps{e}"] = rotas(b, col, peso, pop22, classes22, rel0, rel1, e)[1]
        for lam in (0.0, 0.5, 1.0):
            out[f"C_{nome}_lam{lam}"] = rotas(b, col, peso, pop22, classes22, rel0, rel1, 0.75, lam=lam)[2]
    return out


def validacao_loo(b, classes22_unused=None):
    """leave-one-UF-out: prediz a participacao de cada UF no consumo da propria POF"""
    peso = b.peso
    w = peso * b.pes
    tgt = sh(np.bincount(b.uf, weights=b.cons * peso, minlength=K))
    npc = np.zeros((K, 11))
    for u in range(K):
        npc[u] = np.bincount(b.cl[b.uf == u], weights=w[b.uf == u], minlength=11)
    pop = sh(npc.sum(1))
    massa = sh(np.bincount(b.uf, weights=b.renda * peso, minlength=K))
    loo = {"populacao": pop, "massa_renda": massa}
    for lam, nome in ((0.0, "classes_kappa_nacional"), (0.5, "classes_kappa_regional")):
        pred = np.zeros(K)
        for u in range(K):
            tr = b.uf != u
            kn = kappa(b, b.cons, peso, mask=tr)
            if lam > 0:
                kr = kappa(b, b.cons, peso, mask=tr & (b.reg == REGL.index(REG[UFL[u]])), vazio=kn)
                k = lam * kr + (1 - lam) * kn
            else:
                k = kn
            pred[u] = float((npc[u] * np.nan_to_num(k)).sum())
        loo[nome] = sh(pred)
    valid = {}
    for n, p in loo.items():
        e = p - tgt
        r = e / tgt
        valid[n] = {"rmse_pp": round(float(np.sqrt((e ** 2).mean())), 3), "erro_relativo_medio_pct": round(float(np.abs(r).mean() * 100), 2)}
    return valid


def wols(x, y, w):
    X = np.column_stack([np.ones_like(x), x])
    W = np.sqrt(w)[:, None]
    b, *_ = np.linalg.lstsq(X * W, y * W[:, 0], rcond=None)
    res = y - X @ b
    XtWX_inv = np.linalg.inv((X * w[:, None]).T @ X)
    meat = (X * (w * res)[:, None]).T @ (X * (w * res)[:, None])
    cov = XtWX_inv @ meat @ XtWX_inv * len(y) / (len(y) - 2)
    return b[1], math.sqrt(cov[1, 1])


def elasticidade(b, peso=None):
    peso = b.peso if peso is None else peso
    rpc = b.renda / b.pes
    ok = (b.renda > 0) & (b.cons > 0) & (peso > 0)
    x, y, w = np.log(rpc[ok]), np.log((b.cons / b.pes)[ok]), (peso * b.pes)[ok]
    be, se = wols(x, y, w)
    d = pd.DataFrame({"r": rpc[ok], "c": (b.cons / b.pes)[ok], "w": w}).sort_values("r")
    cw = d["w"].cumsum() / d["w"].sum()
    d["q"] = np.minimum((cw * 20).astype(int), 19)
    q = d.groupby("q").apply(lambda s: pd.Series({"r": np.average(s["r"], weights=s["w"]), "c": np.average(s["c"], weights=s["w"]), "w": s["w"].sum()}), include_groups=False)
    bq, seq = wols(np.log(q["r"].values), np.log(q["c"].values), q["w"].values)
    return round(be, 4), round(se, 4), round(bq, 4), round(seq, 4)
