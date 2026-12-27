#!/usr/bin/env python3
"""
Resumo por município para a abertura da ficha do portal Municípios na Reforma.

Não calcula nada novo sobre a reforma: condensa painel-municipios-longo-prazo/ (2029-2097),
cujos arquivos são grandes demais para abrir a cada consulta, e acrescenta a lista de
municípios semelhantes. Grava data/resumo-fichas/<UF>.json. Para cada município:

  t      variação da receita frente ao cenário sem a reforma NO MESMO ANO, de 2029 a 2097,
         em décimos de ponto percentual (40 = +4,0%)
  r78    [receita com a reforma, receita sem a reforma] em 2078, R$ de 2025
  s78    parcela do Seguro-Receita na receita de 2078, em décimos de ponto percentual
  vir    ano em que o sinal de 2033 se inverte de forma duradoura até 2078 (null = não inverte)
  q      classe da base e origem dos 14 valores de 2019-2025:
         [classe, da DCA, do RREO, estimados, com alerta]
  sem    municípios semelhantes: [[código, população média, variação em 2078 (décimos de p.p.)], ...]
  dist   distância ao quinto semelhante, em centésimos de desvio padrão (a ficha avisa acima de 120,
         cerca de 1% dos municípios: não há perfis realmente próximos)

SEMELHANÇA. Compara características do município, nunca o resultado da reforma, para que a
comparação informe algo que a própria seleção não tenha imposto: população, ISS e cota-parte
por habitante, parcela do ISS nessa soma (2025) e renda domiciliar per capita (Censo 2022).
População, receita e renda entram em logaritmo. Cada medida é padronizada (média 0, desvio 1)
e as quatro têm o mesmo peso; valem os cinco municípios à menor distância euclidiana.
Municípios com ressalva na base de 2025 não entram na lista nem recebem uma.

Uso: python3 build-resumo-fichas.py   (depois de build-painel-municipios-longo-prazo.py)
"""
import json
import math
import statistics as st
from pathlib import Path

HERE = Path(__file__).parent
SAIDA = HERE / "resumo-fichas"
ANO_INI, ANO_FIM = 2029, 2097
I33, I78 = 2033 - ANO_INI, 2078 - ANO_INI
LIMIAR = 0.0005      # o mesmo da ficha: abaixo disso a diferença é tratada como nula
N_SEMELHANTES = 5


def sinal(v):
    return 0 if abs(v) <= LIMIAR else (1 if v > 0 else -1)


def ano_virada(var):
    """Primeiro ano da sequência final, até 2078, com sinal oposto ao de 2033."""
    s33, s78 = sinal(var[I33]), sinal(var[I78])
    if not s33 or s78 != -s33:
        return None
    i = I78
    while sinal(var[i - 1]) == s78:
        i -= 1
    return ANO_INI + i


def semelhantes(perfis):
    cods = list(perfis)
    colunas = []
    for k in range(4):
        x = [perfis[c][k] for c in cods]
        m, d = st.fmean(x), st.pstdev(x)
        colunas.append([(v - m) / d for v in x])
    pontos = sorted(zip(*colunas, cods))        # ordenados pela população
    saida = {}
    for i, p in enumerate(pontos):
        melhores = []                           # [(distância², código)], até N_SEMELHANTES
        for passo in (-1, 1):
            j = i + passo
            while 0 <= j < len(pontos):
                q = pontos[j]
                dp = (q[0] - p[0]) ** 2
                # só a população já afasta mais que o pior dos escolhidos: nada adiante melhora
                if len(melhores) == N_SEMELHANTES and dp > melhores[-1][0]:
                    break
                d = dp + sum((q[k] - p[k]) ** 2 for k in (1, 2, 3))
                melhores = sorted(melhores + [(d, q[4])])[:N_SEMELHANTES]
                j += passo
        saida[p[4]] = melhores
    return saida


def main():
    curto, longo = {}, {}
    ufs = sorted(p.stem for p in (HERE / "painel-municipios").glob("??.json"))
    for uf in ufs:
        a = json.loads((HERE / f"painel-municipios/{uf}.json").read_text())["municipios"]
        b = json.loads((HERE / f"painel-municipios-longo-prazo/{uf}.json").read_text())["municipios"]
        assert a.keys() == b.keys(), uf
        curto.update(a)
        longo.update(b)

    var, perfis = {}, {}
    for cod, m in longo.items():
        com = [sum(m[k][i] for k in ("origem", "cpt", "destino", "seguro")) for i in range(ANO_FIM - ANO_INI + 1)]
        var[cod] = [c / s - 1 for c, s in zip(com, m["contra"])]
        c = curto[cod]
        assert abs(var[cod][I33] - c["variacao_por_ano"]["2033"]) < 1e-4, cod
        if c["neutro_aproximado"] or c["neutro_suspeito"]:
            continue
        h = c["historico_por_ano"]["2025"]
        total = h["iss_reais_2025"] + h["cota_parte_reais_2025"]
        renda = c["renda_domiciliar_per_capita_2022"]
        if not (total > 0 and renda and c["pop_media"] > 0):
            continue
        perfis[cod] = (math.log(c["pop_media"]), math.log(total / c["pop_media"]),
                       h["iss_reais_2025"] / total, math.log(renda))
    viz = semelhantes(perfis)

    SAIDA.mkdir(exist_ok=True)
    meta = {"origem": "painel-municipios-longo-prazo/ e painel-municipios/", "ano_inicial": ANO_INI,
            "ano_final": ANO_FIM, "campos": "ver data/build-resumo-fichas.py"}
    total = 0
    for uf in ufs:
        municipios = {}
        for cod in sorted(c for c in longo if curto[c]["uf"] == uf):
            m, q = longo[cod], longo[cod]["ind"]["qualidade"]
            com78 = sum(m[k][I78] for k in ("origem", "cpt", "destino", "seguro"))
            municipios[cod] = {
                "t": [round(v * 1000) for v in var[cod]],
                "r78": [com78, m["contra"][I78]],
                "s78": round(m["seguro"][I78] / com78 * 1000) if com78 else 0,
                "vir": ano_virada(var[cod]),
                "q": [q["classe"], q["componentes_dca"], q["componentes_rreo"], q["componentes_estimados"], q["alertas"]],
                "sem": [[c, round(curto[c]["pop_media"]), round(var[c][I78] * 1000)] for _, c in viz.get(cod, [])],
                "dist": round(math.sqrt(viz[cod][-1][0]) * 100) if cod in viz else None,
            }
        total += len(municipios)
        (SAIDA / f"{uf}.json").write_text(json.dumps({"_meta": meta, "municipios": municipios}, ensure_ascii=False, separators=(",", ":")) + "\n")
    assert total == len(longo)
    print(f"{total} municípios; {len(viz)} com semelhantes")
    return curto, viz, var


if __name__ == "__main__":
    main()
