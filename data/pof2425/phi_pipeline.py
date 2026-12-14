"""Pipeline unico (POF 2017-18 e 2024-25) do phi de destino composto, espelhando
data/estima-phi-destino-robusto.py + data/teste-base-tributavel-pof.py do repositorio.
Parte 1: monta, por UC, as 17 categorias de consumo e a classificacao de tributabilidade.
Parte 2 (arquivo phi_rotas.py): rotas A, B, C, composto, variantes e validacao."""
import importlib.util
import pickle
import re
import sys

import numpy as np
import pandas as pd

import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = str(HERE.parent) + "/"                                   # data/ do repositório
WORK = os.environ.get("POF_WORK", str(HERE / "trabalho")) + "/"   # microdados baixados e caches (fora do git)
sys.path.insert(0, str(HERE))
from xlsx_min import read_workbook  # noqa: E402

KEY = ["COD_UPA", "NUM_DOM", "NUM_UC"]


def _carrega_tb():
    spec = importlib.util.spec_from_file_location("tb", D + "teste-base-tributavel-pof.py")
    tb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tb)
    return tb


tb = _carrega_tb()
CATS, PESOS, UFS = tb.CATS, tb.PESOS, tb.UFS
QUADROS_ZERO, PALAVRAS_ZERO, PALAVRAS_CHEIA = tb.QUADROS_ZERO, tb.PALAVRAS_ZERO, tb.PALAVRAS_CHEIA
MENSAIS = {
    "2017": {"DESPESA_COLETIVA": {10, 19}, "DESPESA_INDIVIDUAL": {44, 47, 48, 49, 50}},
    "2024": {"DESPESA_COLETIVA": {7, 9}, "DESPESA_INDIVIDUAL": {23, 25, 28, 29, 30, 31, 33}},
}


def classifica(r, ano):
    """r: linha do tradutor com c (codigo), n3, n4, n5, d (descricao do item). Replica tb.classifica."""
    c, n3, n4, n5, d = r.c, r.n3, r.n4, r.n5, r.d
    if n5 == 1102012:
        return "alug_imput"
    if n4 == 110201:
        return "alug_mon"
    if n4 == 110202:
        return "condominio"
    if n4 == 110203 and ("GAS DE BOTIJ" in d or "GAS DE BUJ" in d or "GAS ENCANADO" in d):
        return "gas"
    if n4 == 110401:
        return "transp_urb"
    if n4 in (110402, 110403):
        return "gasolina"
    if n4 == 110406:
        return "viagens"
    if n3 == 1105:
        return "higiene"
    if n3 == 1106:
        return "saude"
    if n3 == 1107:
        return "educacao"
    if n3 == 1110:
        return "serv_pessoais"
    if n4 == 111101:
        return "apostas"
    if n3 == 1101:
        if ano == "2017":
            q = c // 1000
            fora = q in (24, 85)
        else:
            qn, q = c // 100000, (c // 1000) % 100
            fora = (qn == 4 and q == 2) or (qn == 3 and q == 85)
            if qn != 3:
                q = -1
        if fora:
            return "alim_fora"
        if any(p in d for p in PALAVRAS_CHEIA):
            return "alim_cheia"
        zero_fam = q in QUADROS_ZERO or (ano == "2024" and q == 89)
        if zero_fam or any(p in d for p in PALAVRAS_ZERO):
            return "alim_zero"
        return "alim_reduz"
    return "outros"


def traduz(ano):
    if ano == "2017":
        r = list(read_workbook(WORK + "conv/trad17.xlsx").values())[0]
        t = pd.DataFrame(r[1:], columns=r[0])
        t = t[t["Nivel_2"] == 11].copy()
        c17 = list(read_workbook(WORK + "conv/cad17.xlsx").values())[0]
        cad = pd.DataFrame(c17[1:], columns=["q", "c", "d"])
        cad["k"] = cad["c"].map(lambda x: int(x.strip()) // 100 if isinstance(x, str) else int(float(x)) // 100)
        desc = cad.groupby("k")["d"].first()
        t["c"] = t["Codigo"].astype(int)
        t["n3"], t["n4"], t["n5"] = t["Nivel_3"], t["Nivel_4"], t["Nivel_5"]
        t["d"] = t["c"].map(desc).fillna("").astype(str)
    else:
        r = list(read_workbook(WORK + "conv/trad2425.xlsx").values())[0]
        t = pd.DataFrame(r[1:], columns=r[0])
        t = t[(t["VARIAVEL"] == "v8000") & (t["NIVEL_2"] == 11)].copy()
        t["c"] = t["CODIGO"].astype(int)
        t["n3"], t["n4"], t["n5"] = t["NIVEL_3"], t["NIVEL_4"], t["NIVEL_5"]
        t["d"] = t["ITEM"].astype(str)
    for k in ("n3", "n4", "n5"):
        t[k] = t[k].fillna(0).astype(int)
    assert t["c"].is_unique
    t["cat"] = [classifica(r, ano) for r in t.itertuples(index=False)]
    return t[["c", "cat", "d"]]


LAYOUTS_2425 = {
    "ALUGUEL_ESTIMADO": ([2, 4, 1, 9, 2, 1, 2, 8, 2, 10, 2, 2, 12, 10, 1, 2, 14, 14, 10],
                         ["UF", "ESTRATO_POF", "TIPO_SITUACAO_REG", "COD_UPA", "NUM_DOM", "NUM_UC", "QUADRO", "V9001", "V9002", "V8000", "V9010", "V9011", "DEFLATOR", "V8000_DEFLA", "COD_IMPUT_VALOR", "FATOR_ANUALIZACAO", "PESO", "PESO_FINAL", "RENDA_TOTAL"]),
    "DESPESA_COLETIVA": ([2, 4, 1, 9, 2, 1, 2, 2, 8, 2, 10, 2, 2, 10, 12, 10, 10, 1, 2, 14, 14, 10, 1],
                         ["UF", "ESTRATO_POF", "TIPO_SITUACAO_REG", "COD_UPA", "NUM_DOM", "NUM_UC", "QUADRO", "SEQ", "V9001", "V9002", "V8000", "V9010", "V9011", "V020904", "DEFLATOR", "V8000_DEFLA", "V020904_DEFLA", "COD_IMPUT_VALOR", "FATOR_ANUALIZACAO", "PESO", "PESO_FINAL", "RENDA_TOTAL", "V9012"]),
    "CADERNETA_COLETIVA": ([2, 4, 1, 9, 2, 1, 2, 3, 2, 8, 2, 10, 12, 10, 1, 2, 14, 14, 10],
                           ["UF", "ESTRATO_POF", "TIPO_SITUACAO_REG", "COD_UPA", "NUM_DOM", "NUM_UC", "QUADRO", "SEQ", "SEQ_PAI", "V9001", "V9002", "V8000", "DEFLATOR", "V8000_DEFLA", "COD_IMPUT_VALOR", "FATOR_ANUALIZACAO", "PESO", "PESO_FINAL", "RENDA_TOTAL"]),
    "DESPESA_INDIVIDUAL": ([2, 4, 1, 9, 2, 1, 2, 2, 2, 8, 2, 10, 2, 2, 12, 10, 1, 2, 14, 14, 10, 1],
                           ["UF", "ESTRATO_POF", "TIPO_SITUACAO_REG", "COD_UPA", "NUM_DOM", "NUM_UC", "COD_INFORMANTE", "QUADRO", "SEQ", "V9001", "V9002", "V8000", "V9010", "V9011", "DEFLATOR", "V8000_DEFLA", "COD_IMPUT_VALOR", "FATOR_ANUALIZACAO", "PESO", "PESO_FINAL", "RENDA_TOTAL", "V9012"]),
}


def layouts(ano):
    if ano == "2017":
        t = open(WORK + "pof1718/Programas_de_Leitura/R/Leitura dos Microdados - R.R", encoding="latin1").read()
        out = {}
        for m in re.finditer(r'read\.fwf\("([A-Z_0-9]+)\.txt"\s*,\s*widths\s*=\s*c\((.*?)\)\s*,\s*na\.strings.*?col\.names\s*=\s*c\((.*?)\)\s*,\s*dec', t, re.S):
            if m.group(1) in {"MORADOR", "DESPESA_COLETIVA", "DESPESA_INDIVIDUAL", "CADERNETA_COLETIVA", "ALUGUEL_ESTIMADO"}:
                w = [int(x) for x in re.sub(r"\s+", "", m.group(2)).split(",")]
                c = [x.strip().strip('"') for x in re.sub(r"\s+", "", m.group(3)).split(",")]
                assert len(w) == len(c)
                out[m.group(1)] = (w, c)
        return out
    L = dict(LAYOUTS_2425)
    L["MORADOR"] = ([2, 4, 1, 9, 2, 1, 2, 2, 1, 3, 1, 14, 14, 10],
                    ["UF", "ESTRATO_POF", "TIPO_SITUACAO_REG", "COD_UPA", "NUM_DOM", "NUM_UC", "COD_INFORMANTE", "V010106", "V010301", "V010303", "V010304", "PESO", "PESO_FINAL", "RENDA_TOTAL"])
    return L


def monta_uc(ano, mon=False):
    """mon=True: so aquisicoes monetarias (V9002 de 1 a 6); exclui doacao, retirada do negocio, troca, producao propria, outra (incl. aluguel imputado)"""
    os.makedirs(WORK + "cache", exist_ok=True)
    pkl = WORK + "cache/" + f"uc_cat_{ano}" + ("_mon" if mon else "") + ".pkl"
    try:
        return pickle.load(open(pkl, "rb"))
    except Exception:
        pass
    base = WORK + ("pof1718/Dados/" if ano == "2017" else "pof2425/Dados/")
    lay = layouts(ano)
    tr = traduz(ano)
    mapa = dict(zip(tr["c"], tr["cat"]))
    partes = []
    for nome in ("DESPESA_COLETIVA", "DESPESA_INDIVIDUAL", "CADERNETA_COLETIVA", "ALUGUEL_ESTIMADO"):
        w, cols = lay[nome]
        use = [c for c in KEY + ["V9001", "V9002", "V8000_DEFLA", "FATOR_ANUALIZACAO", "V9011", "QUADRO"] if c in cols]
        df = pd.read_fwf(base + nome + ".txt", widths=w, names=cols, header=None, usecols=use)
        if mon:
            assert "V9002" in df.columns, nome
            df = df[df["V9002"] <= 6].copy()
        if "V9011" not in df.columns:
            df["V9011"] = 1
        df["valor"] = df["V8000_DEFLA"] * df["FATOR_ANUALIZACAO"] / 12.0
        if nome == "ALUGUEL_ESTIMADO":
            df["valor"] *= df["V9011"]
        elif nome in MENSAIS[ano]:
            m = df["QUADRO"].isin(MENSAIS[ano][nome])
            df.loc[m, "valor"] *= df.loc[m, "V9011"]
        df["c"] = (df["V9001"] // 100).astype(int)
        df = df[df["c"].isin(mapa)].copy()
        df["cat"] = df["c"].map(mapa)
        partes.append(df.groupby(KEY + ["cat"])["valor"].sum().reset_index())
    d = pd.concat(partes).groupby(KEY + ["cat"])["valor"].sum().unstack(fill_value=0.0)
    for c in CATS:
        if c not in d.columns:
            d[c] = 0.0
    d = d[CATS].reset_index()
    w, cols = lay["MORADOR"]
    mor = pd.read_fwf(base + "MORADOR.txt", widths=w, names=cols, header=None,
                      usecols=["UF", "ESTRATO_POF", "TIPO_SITUACAO_REG"] + KEY + ["PESO_FINAL", "RENDA_TOTAL"])
    g = mor.groupby(KEY).agg(UF=("UF", "first"), ESTRATO_POF=("ESTRATO_POF", "first"), sit=("TIPO_SITUACAO_REG", "first"),
                             peso=("PESO_FINAL", "first"), renda=("RENDA_TOTAL", "first"), pessoas=("UF", "size")).reset_index()
    uc = g.merge(d, on=KEY, how="left").fillna(0.0)
    pickle.dump(uc, open(pkl, "wb"))
    return uc


if __name__ == "__main__":
    for ano in ("2017", "2024"):
        uc = monta_uc(ano)
        uc["uf"] = uc["UF"].astype(int).map(UFS)
        tot = (uc[CATS].sum(axis=1) * uc["peso"]).sum()
        comp = {c: round(float((uc[c] * uc["peso"]).sum() / tot), 4) for c in CATS}
        print(ano, uc.shape, comp)
