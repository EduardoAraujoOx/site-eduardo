#!/usr/bin/env python3
"""
Trajetória de longo prazo do resultado de cada município, 2029-2097.

Estende o que o Painel de Municípios já mostra para 2029-2033
(build-painel-municipios.py) até o fim da transição federativa, SEM alterar
nenhum arquivo existente: grava arquivos novos em painel-municipios-longo-prazo/.

O que é reaproveitado, sem reescrever regra alguma:
  - project_municipio e a decomposição em 4 partes de build-painel-municipios.py
    (origem, IBS histórico, IBS destino, Seguro-Receita), com os mesmos
    coeficientes por município;
  - a trajetória nacional 2029-2077 de ibs-projecao-longo-prazo.json (ADCT art.
    131, §1º: peso do critério histórico cai 1/45 ao ano e zera em 2078);
  - o nivelamento do Seguro-Receita sobre as 5.596 entidades de
    build-seguro-receita-repasses-longo-prazo.py (mesma função water_fill, mesmo
    seguro_lei.seguro_ano), que ali só gravava o agregado por UF. Aqui o repasse
    é guardado município a município.

O que é novo, e só isto:
  - 2078-2097. O critério histórico já zerou (100% destino). O Seguro-Receita,
    pela LC 227/2026 (art. 110, II), é reduzido a 1/20 do percentual de 5% por
    ano a partir de 2078 (4,75% em 2078 ... 0,25% em 2096) e o ADCT art. 132,
    §3º, manda extingui-lo até 2097: em 2097, 0%. PIB real, razão bolo/PIB, CGIBS
    (0,2%) seguem as mesmas premissas de 2034-2077.

Premissas de longo prazo (cenário, não previsão): PIB real +2,2% a.a.; R$
constantes de 2025; receita de referência e participação no destino de cada
município FIXAS no dado de 2025. Ver _meta do index.json.

Conferência embutida: 2029-2033 precisa bater com painel-municipios/<UF>.json
(componentes_por_ano), e 2029-2077 com o agregado por UF de
seguro-receita-repasses-longo-prazo.json. O script falha se não bater.

Uso: python3 build-painel-municipios-longo-prazo.py
"""

import importlib.util
import json
import statistics as st
from pathlib import Path

import seguro_lei
from fundos_art115b import fold

HERE = Path(__file__).parent
OUT_DIR = HERE / "painel-municipios-longo-prazo"

ANO_INI = 2029
ANO_FIM = 2097
ANO_FIM_MODELO_ATUAL = 2077          # até aqui, ibs-projecao-longo-prazo.json
PIB_REAL_LONGO_PRAZO = 0.022          # mesma premissa de 2034-2077
CA = 0.0020                           # CGIBS, teto permanente (art. 47, I, LC 227/2026)
RHO_BASE = 0.05                       # Seguro-Receita, art. 110, I
ANO_RHO_INICIO_QUEDA = 2078           # art. 110, II
ANO_RHO_ULTIMO = 2096                 # art. 110 / art. 117: retenção vai até 2096
ANO_RHO_ZERO = 2097                   # ADCT art. 132, §3º: extinção até 2097
PASSOS_RHO = 20                       # 1/20 por ano



# ── Indicadores (risco fiscal, qualidade da base, grupos de referência) ──
CAPITAIS = {'AC': '1200401', 'AL': '2704302', 'AM': '1302603', 'AP': '1600303', 'BA': '2927408', 'CE': '2304400',
            'ES': '3205309', 'GO': '5208707', 'MA': '2111300', 'MG': '3106200', 'MS': '5002704', 'MT': '5103403',
            'PA': '1501402', 'PB': '2507507', 'PE': '2611606', 'PI': '2211001', 'PR': '4106902', 'RJ': '3304557',
            'RN': '2408102', 'RO': '1100205', 'RR': '1400100', 'RS': '4314902', 'SC': '4205407', 'SE': '2800308',
            'SP': '3550308', 'TO': '1721000'}
COD_CAPITAIS = set(CAPITAIS.values())
REGIOES = {'N': ['AC', 'AM', 'AP', 'PA', 'RO', 'RR', 'TO'],
           'NE': ['AL', 'BA', 'CE', 'MA', 'PB', 'PE', 'PI', 'RN', 'SE'],
           'CO': ['DF', 'GO', 'MS', 'MT'],
           'SE': ['ES', 'MG', 'RJ', 'SP'],
           'S': ['PR', 'RS', 'SC']}
UF_REGIAO = {uf: r for r, ufs in REGIOES.items() for uf in ufs}
NOMES_REGIAO = {'N': 'Norte', 'NE': 'Nordeste', 'CO': 'Centro-Oeste', 'SE': 'Sudeste', 'S': 'Sul'}
PORTES = [(5000, 'até 5 mil hab.'), (10000, '5 a 10 mil hab.'), (20000, '10 a 20 mil hab.'), (50000, '20 a 50 mil hab.'),
          (100000, '50 a 100 mil hab.'), (500000, '100 a 500 mil hab.'), (float('inf'), 'mais de 500 mil hab.')]
NIVEIS = ['baixo', 'moderado', 'elevado', 'critico']
ANOS_REF = (2033, 2050, 2077, 2097)
# Limiares das classificações. Estão aqui, e descritos no index.json, para poderem ser revistos num só lugar.
LIM_DEP = (0.001, 0.10, 0.30, 0.50)          # parcela máxima do Seguro-Receita na receita: nenhuma | baixa | moderada | alta | muito alta
LIM_PENHASCO_PP = (5, 15, 30)                  # queda da variação entre 2077 e 2097, em pontos percentuais
LIM_ESTRUTURAL = (-0.05, -0.15, -0.30)         # variação em 2097 frente ao cenário sem a reforma
LIM_NEUTRO = 0.01                              # |variação| <= 1%: posição estrutural neutra
TOL = 0.0005                                   # tolerância de 0,05 p.p. para "ganho" e "perda" (mesma da tela)
QUEDA_MATERIAL = 0.005                         # queda de 0,5 p.p. abaixo do pico para considerar que o ganho começou a cair


def porte_de(pop):
    if pop is None:
        return 'sem população'
    for lim, nome in PORTES:
        if pop < lim:
            return nome
    return PORTES[-1][1]


def classe_dep(d):
    if d <= LIM_DEP[0]:
        return 'nenhuma'
    return 'baixa' if d < LIM_DEP[1] else 'moderada' if d < LIM_DEP[2] else 'alta' if d < LIM_DEP[3] else 'muito_alta'


def indicadores_serie(s):
    """Indicadores de risco calculados só a partir da série do município (origem, cpt, destino, seguro, contra)."""
    n = len(s['contra'])
    con, seg = s['contra'], s['seguro']
    if con[0] <= 0:
        return None
    res = [s['origem'][i] + s['cpt'][i] + s['destino'][i] + s['seguro'][i] for i in range(n)]
    antes = [res[i] - seg[i] for i in range(n)]
    ix = lambda a: a - ANO_INI
    var = [(res[i] - con[i]) / con[i] for i in range(n)]
    var_antes = [(antes[i] - con[i]) / con[i] for i in range(n)]
    parcela = [seg[i] / res[i] if res[i] > 0 else 0.0 for i in range(n)]
    i96 = ix(ANO_RHO_ULTIMO)
    dep_max = max(parcela[:i96 + 1])
    seg_max = max(seg)
    ano_pico_seguro = (ANO_INI + seg.index(seg_max)) if seg_max > 1 else None
    anos_com_seguro = sum(1 for v in seg if v > 1)
    v77, v97 = var[ix(2077)], var[ix(2097)]
    queda_pp = (v77 - v97) * 100
    # penhasco: só faz sentido para quem depende do Seguro-Receita
    nv_penhasco = 0 if dep_max < 0.01 else (0 if queda_pp < LIM_PENHASCO_PP[0] else 1 if queda_pp < LIM_PENHASCO_PP[1]
                                            else 2 if queda_pp < LIM_PENHASCO_PP[2] else 3)
    nv_estrutural = (0 if v97 > LIM_ESTRUTURAL[0] else 1 if v97 > LIM_ESTRUTURAL[1] else 2 if v97 > LIM_ESTRUTURAL[2] else 3)
    risco = max(nv_penhasco, nv_estrutural)
    # primeiro ano de redução do ganho: depois do pico, o primeiro ano 0,5 p.p. abaixo dele
    pico = max(var[:i96 + 1])
    ano_pico = ANO_INI + var.index(pico)
    ano_queda = None
    if pico > TOL:
        for j in range(var.index(pico) + 1, n):
            if var[j] < pico - QUEDA_MATERIAL:
                ano_queda = ANO_INI + j
                break
    v33 = var[ix(2033)]
    ano_inicio_perda = ano_recuperacao = None
    for j in range(ix(2033) + 1, n):
        if v33 > TOL and var[j] < -TOL:
            ano_inicio_perda = ANO_INI + j
            break
        if v33 < -TOL and var[j] > TOL:
            ano_recuperacao = ANO_INI + j
            break
    posicao = 'ganho' if v97 > LIM_NEUTRO else 'neutra' if v97 >= -LIM_NEUTRO else 'perda'
    return {
        'risco': NIVEIS[risco], 'risco_penhasco': NIVEIS[nv_penhasco], 'risco_estrutural': NIVEIS[nv_estrutural],
        'dep_seguro': classe_dep(dep_max), 'dep_max_pct': round(dep_max * 100, 1),
        'parcela_seguro_2077_pct': round(parcela[ix(2077)] * 100, 1),
        'ano_pico_seguro': ano_pico_seguro, 'anos_com_seguro': anos_com_seguro,
        'var': {str(a): round(var[ix(a)], 4) for a in ANOS_REF},
        'var_antes': {str(a): round(var_antes[ix(a)], 4) for a in ANOS_REF},
        'queda_2077_2097_pp': round(queda_pp, 1),
        'ano_pico_ganho': ano_pico if pico > TOL else None, 'ano_inicio_queda': ano_queda,
        'ano_inicio_perda': ano_inicio_perda, 'ano_recuperacao': ano_recuperacao,
        'posicao_estrutural': posicao,
    }


def qualidade_base(m, n_alertas, versao):
    """Classificação da base fiscal (ISS e cota-parte do ICMS, DCA 2019-2025) de um município."""
    n_dca = n_rreo = n_est = n_desc = 0
    for h in m['historico_por_ano'].values():
        o = h.get('origem') or {}
        d = o.get('descartado') or {}
        for k in ('iss', 'cota'):
            if o.get(k) == 'rreo':
                n_rreo += 1
            elif o.get(k) == 'estimativa_serie':
                n_est += 1
            else:
                n_dca += 1
            if d.get(k):
                n_desc += 1
    aprox, susp = bool(m['neutro_aproximado']), bool(m['neutro_suspeito'])
    if susp or n_est >= 3:
        classe = 'insuficiente'
    elif aprox or n_alertas > 0 or n_desc > 0 or n_est >= 1 or n_rreo > 2:
        classe = 'com_ressalvas'
    elif n_rreo >= 1:
        classe = 'satisfatoria'
    else:
        classe = 'robusta'
    return {'classe': classe, 'componentes_dca': n_dca, 'componentes_rreo': n_rreo, 'componentes_estimados': n_est,
            'valores_descartados': n_desc, 'alertas': n_alertas, 'neutro_aproximado': aprox, 'neutro_suspeito': susp,
            'anos_historico': '2019-2025', 'atualizado_em': versao['data']}


def grupo_de(cod, uf, m):
    pop = m.get('pop_media')
    h25 = (m['historico_por_ano'].get('2025') or {})
    tot = h25.get('total_reais_2025') or 0
    iss_pct = (h25.get('iss_reais_2025') or 0) / tot * 100 if tot > 0 else None
    perfil = None if iss_pct is None else ('iss' if iss_pct >= 40 else 'cota' if iss_pct <= 15 else 'misto')
    return {'porte': porte_de(pop), 'regiao': UF_REGIAO.get(uf), 'capital': cod in COD_CAPITAIS,
            'perfil': perfil, 'iss_pct': None if iss_pct is None else round(iss_pct)}


def resumo_grupo(itens):
    med = lambda xs: round(st.median(xs), 4) if xs else None
    n = len(itens)
    return {'n': n,
            'mediana_var_2033': med([i['var']['2033'] for i in itens]),
            'mediana_var_2077': med([i['var']['2077'] for i in itens]),
            'mediana_var_2097': med([i['var']['2097'] for i in itens]),
            'pct_ganha_2033': round(100 * sum(1 for i in itens if i['var']['2033'] > TOL) / n, 1) if n else None,
            'pct_ganha_2097': round(100 * sum(1 for i in itens if i['var']['2097'] > TOL) / n, 1) if n else None,
            'pct_risco_elevado_critico': round(100 * sum(1 for i in itens if i['risco'] in ('elevado', 'critico')) / n, 1) if n else None,
            'pct_depende_seguro': round(100 * sum(1 for i in itens if i['dep_seguro'] != 'nenhuma') / n, 1) if n else None}


def _carrega(nome, arquivo):
    spec = importlib.util.spec_from_file_location(nome, HERE / arquivo)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


slp = _carrega("slp", "build-seguro-receita-repasses-longo-prazo.py")
brc = _carrega("brc", "build-resultados-consolidados.py")
UFS = slp.UFS


def rho_seguro(ano):
    """Percentual retido para o Seguro-Receita (LC 227/2026, art. 110)."""
    if ano <= ANO_FIM_MODELO_ATUAL:
        return RHO_BASE
    if ano <= ANO_RHO_ULTIMO:
        return RHO_BASE * (1 - (ano - ANO_FIM_MODELO_ATUAL) / PASSOS_RHO)
    return 0.0


def nacional_ate_2097(nacional):
    """2029-2077 vem do arquivo existente; 2078-2097 segue a mesma conta de
    build-ibs-projecao-longo-prazo.py com alpha_a = 0 e rho decrescente."""
    por_ano = {r["ano"]: dict(r) for r in nacional["projecao"]}
    razao = nacional["_meta"]["razao_bolo_pib_base"] / 100
    pib = por_ano[ANO_FIM_MODELO_ATUAL]["pib_real"]
    for a in range(ANO_FIM_MODELO_ATUAL + 1, ANO_FIM + 1):
        pib *= (1 + PIB_REAL_LONGO_PRAZO)
        bolo = razao * pib
        ibs_bruto = bolo
        alpha = 0.0
        rho = rho_seguro(a)
        ibs_historico = ibs_bruto * alpha
        ibs_destino_bruto = ibs_bruto * (1 - alpha)
        seguro = ibs_destino_bruto * rho
        destino_liq_seguro = ibs_destino_bruto * (1 - rho)
        cgibs = destino_liq_seguro * CA
        destino_liq = destino_liq_seguro * (1 - CA)
        por_ano[a] = {
            "ano": a, "bolo_projetado": bolo, "pib_real": pib,
            "bolo_pct_pib": bolo / pib * 100, "fa": 0.0, "sa": 1.0,
            "icms_iss_residual": 0.0, "ibs_bruto": ibs_bruto, "alpha_a": alpha,
            "ca": CA, "ibs_historico": ibs_historico,
            "ibs_destino_liquido": destino_liq, "ibs_seguro_receita": seguro,
            "ibs_cgibs": cgibs,
        }
    return por_ano


def entidades_nivelamento(ref_data, coeficientes_uf, coef_muni_data, phi_dest_data,
                          rateio_muni, pop_uf, pop_muni):
    """Mesma montagem de build-seguro-receita-repasses-longo-prazo.py (main())."""
    dca_icms_2025 = ref_data.get("dca_icms_por_uf", {}).get("2025", {})
    dca_iss_2025 = ref_data.get("dca_iss_por_uf", {}).get("2025", {})
    dca_fecop_2025 = ref_data.get("dca_fecop_por_uf", {}).get("2025", {})
    dca_cota_decl_2025 = ref_data.get("dca_transf_munis_por_uf", {}).get("2025", {})
    dca_outras_2025 = ref_data.get("dca_icms_outras_deducoes_por_uf", {}).get("2025", {})
    total_br_2025 = sum(
        (dca_icms_2025.get(uf, 0) or 0) - (dca_outras_2025.get(uf, 0) or 0)
        + (dca_iss_2025.get(uf, 0) or 0) + (dca_fecop_2025.get(uf, 0) or 0)
        for uf in UFS
    )
    params_estado = slp.compute_params_estado(
        dca_icms_2025, dca_iss_2025, dca_fecop_2025, dca_cota_decl_2025,
        total_br_2025, coeficientes_uf, phi_dest_data)
    pop_by_uf = {uf: v["pop_media"] for uf, v in pop_uf["ufs"].items()}

    entidades = []
    for uf in UFS:
        p = params_estado[uf]
        denom = (p["coef_cpt_total"] if p["is_df"] else p["coef_cpt_estado"]) * total_br_2025
        entidades.append({"id": f"UF-{uf}", "uf": uf, "esfera": "estado", "is_df": p["is_df"],
                          "denom": denom, "phi_dest": p["phi_dest_estado"],
                          "pop": pop_by_uf.get(uf, 0)})
    for cod, r in coef_muni_data["municipios"].items():
        rd = rateio_muni["municipios"].get(cod)
        pm = pop_muni["municipios"].get(cod)
        if rd is None or pm is None:
            continue
        entidades.append({"id": f"MUN-{cod}", "uf": r["uf"], "esfera": "municipio", "is_df": False,
                          "denom": r["receita_media_referencia"], "phi_dest": rd["phi_dest_pct"] / 100,
                          "pop": pm["pop_media"]})

    grupo_estado = [e for e in entidades if e["esfera"] == "estado"]
    denom_df_icms = next(p["coef_cpt_estado"] * total_br_2025 for p in params_estado.values() if p["is_df"])
    soma_denom_estado = sum((denom_df_icms if e["is_df"] else e["denom"]) for e in grupo_estado)
    soma_pop_estado = sum(e["pop"] for e in grupo_estado)
    media_pc_estado = soma_denom_estado / soma_pop_estado if soma_pop_estado > 0 else 0

    grupo_muni = [e for e in entidades if e["esfera"] == "municipio"]
    denom_df_iss = next(p["iss_2025"] for p in params_estado.values() if p["is_df"])
    pop_df = next(e["pop"] for e in grupo_estado if e["is_df"])
    soma_denom_muni = sum(e["denom"] for e in grupo_muni) + denom_df_iss
    soma_pop_muni = sum(e["pop"] for e in grupo_muni) + pop_df
    media_pc_muni = soma_denom_muni / soma_pop_muni if soma_pop_muni > 0 else 0

    for e in entidades:
        if e["is_df"]:
            teto = 3 * (media_pc_estado + media_pc_muni) * e["pop"]
        elif e["esfera"] == "estado":
            teto = 3 * media_pc_estado * e["pop"]
        else:
            teto = 3 * media_pc_muni * e["pop"]
        e["denom_capado"] = min(e["denom"], teto) if e["pop"] > 0 else e["denom"]
    return entidades


def main():
    ref_data = fold(brc.load("reforma-tributaria.json"))
    coef_uf = brc.load("coeficientes-uf.json")
    phi_dest = brc.load("phi-dest-pof-censo.json")
    coef_muni_data = brc.load("coeficientes-municipios.json")
    rateio_muni_data = brc.load("rateio-destino-municipios.json")
    pop_uf = brc.load("populacao-uf-media-2019-2026.json")
    pop_muni_data = brc.load("populacao-municipios-media-2019-2026.json")
    nacional_arq = brc.load("ibs-projecao-longo-prazo.json")
    seguro_lp_arq = brc.load("seguro-receita-repasses-longo-prazo.json")

    coef_muni = coef_muni_data["municipios"]
    rateio_muni = rateio_muni_data["municipios"]
    _, total_br_2025 = brc.compute_params_uf(ref_data, coef_uf, phi_dest)
    r0_neutro_muni = brc.compute_neutro_municipal_2025(ref_data)

    nac = nacional_ate_2097(nacional_arq)
    anos = list(range(ANO_INI, ANO_FIM + 1))

    entidades = entidades_nivelamento(ref_data, coef_uf, coef_muni_data, phi_dest,
                                      rateio_muni_data, pop_uf, pop_muni_data)
    print(f"Entidades no nivelamento: {len(entidades)} | anos: {anos[0]}-{anos[-1]}")
    idx_mun = {e["id"]: i for i, e in enumerate(entidades) if e["esfera"] == "municipio"}

    # ── Nivelamento do Seguro-Receita, ano a ano, guardando o repasse por município ──
    repasse = {}                      # {ano: lista de repasses alinhada a entidades}
    resumo_ano = {}
    agregado_uf_calc = {}             # só para a conferência com o arquivo existente
    for a in anos:
        reps, nums = seguro_lei.seguro_ano(
            [e["denom_capado"] for e in entidades], [e["phi_dest"] for e in entidades],
            nac, a, slp.water_fill)
        repasse[a] = reps
        benef = [r for r in reps if r > 1e-6]
        mun_benef = sum(1 for e, r in zip(entidades, reps) if e["esfera"] == "municipio" and r > 1e-6)
        resumo_ano[a] = {"n_beneficiarios": len(benef), "n_municipios_beneficiarios": mun_benef,
                         "soma_repasses": sum(reps)}
        agg = {uf: {"estado": 0.0, "municipio": 0.0} for uf in UFS}
        for e, r in zip(entidades, reps):
            agg[e["uf"]][e["esfera"]] += r
        agregado_uf_calc[a] = agg
        if a % 10 == 9 or a in (2033, 2034, 2077, 2078, 2096, 2097):
            print(f"  {a}: pool R$ {nac[a]['ibs_seguro_receita']/1e9:7.2f} bi | "
                  f"beneficiários {len(benef)} ({mun_benef} municípios)", flush=True)

    # ── Conferência 1: 2029-2077 contra o agregado por UF já publicado ──
    maior = 0.0
    for a in range(ANO_INI, ANO_FIM_MODELO_ATUAL + 1):
        pub = seguro_lp_arq["anos"][str(a)]["repasse_por_uf"]
        for uf in UFS:
            for esfera in ("estado", "municipio"):
                v_pub, v_calc = pub[uf][esfera], agregado_uf_calc[a][uf][esfera]
                dif = abs(v_pub - v_calc) / max(1.0, abs(v_pub), abs(v_calc))
                maior = max(maior, dif)
    print(f"Conferência 1 (agregado por UF vs seguro-receita-repasses-longo-prazo.json): "
          f"maior diferença relativa = {maior:.2e}")
    assert maior < 1e-6, "O nivelamento não reproduz o agregado já publicado."

    # ── Série por município ──
    municipios = {}
    for cod, cm in coef_muni.items():
        rd = rateio_muni.get(cod)
        if rd is None:
            continue
        coef_cpt = (cm.get("coeficiente_pct") or 0) / 100
        coef_pleno = (rd.get("phi_dest_pct") or 0) / 100
        r0 = r0_neutro_muni.get(cod)
        if r0 is None:
            r0 = coef_cpt * total_br_2025
        coef_neutro = r0 / total_br_2025 if total_br_2025 else 0
        i_ent = idx_mun.get(f"MUN-{cod}")
        serie = {"origem": [], "cpt": [], "destino": [], "seguro": [], "contra": []}
        for a in anos:
            n = nac[a]
            ca = n.get("ca", 0.0)
            rep = repasse[a][i_ent] if i_ent is not None else 0.0
            serie["origem"].append(round(n["icms_iss_residual"] * coef_neutro))
            serie["cpt"].append(round((1 - ca) * n["ibs_historico"] * coef_cpt))
            serie["destino"].append(round(n["ibs_destino_liquido"] * coef_pleno))
            serie["seguro"].append(round((1 - ca) * rep))
            serie["contra"].append(round((n["icms_iss_residual"] + n["ibs_bruto"]) * coef_neutro))
        municipios[cod] = {"uf": cm["uf"], "serie": serie}

    # ── Conferência 2: 2029-2033 contra painel-municipios/<UF>.json ──
    # A saída é arredondada ao real; por isso a diferença absoluta admitida é de 1 real
    # (meio real de arredondamento, com folga). Em valores grandes, vale também o relativo.
    max_abs, max_rel_grandes, n_comp = 0.0, 0.0, 0
    existentes = {}
    for uf in UFS:
        arq = HERE / "painel-municipios" / f"{uf}.json"
        if arq.exists():
            existentes[uf] = json.load(open(arq, encoding="utf-8"))["municipios"]
    for uf, existente in existentes.items():
        for cod, m in existente.items():
            novo = municipios.get(cod)
            if novo is None:
                continue
            for j, a in enumerate(range(2029, 2034)):
                comp = m["componentes_por_ano"][str(a)]
                for k in ("origem", "cpt", "destino", "seguro"):
                    v_old, v_new = comp[k], novo["serie"][k][j]
                    d = abs(v_old - v_new)
                    max_abs = max(max_abs, d)
                    if abs(v_old) > 1e4:
                        max_rel_grandes = max(max_rel_grandes, d / abs(v_old))
                    n_comp += 1
    print(f"Conferência 2 ({n_comp} valores 2029-2033 vs painel-municipios): "
          f"maior diferença absoluta = R$ {max_abs:.2f} | maior relativa (valores > R$ 10 mil) = {max_rel_grandes:.2e}")
    assert n_comp > 0 and max_abs <= 1.0, "A decomposição 2029-2033 não reproduz o painel atual."

    # ── Indicadores por município: risco fiscal, qualidade da base e grupo de referência ──
    hist_versoes = json.load(open(HERE / "historico-versoes.json", encoding="utf-8"))
    v_atual = next(v for v in hist_versoes["versoes"] if v["versao"] == hist_versoes["versao_atual"])
    versao = {"versao": v_atual["versao"], "data": v_atual["data"]}
    alertas = json.load(open(HERE / "alertas-dados.json", encoding="utf-8"))["municipios"]
    indicadores = {}
    for uf, existente in existentes.items():
        for cod, m in existente.items():
            novo = municipios.get(cod)
            if novo is None:
                continue
            ind = indicadores_serie(novo["serie"])
            if ind is None:
                continue
            ind["qualidade"] = qualidade_base(m, len(alertas.get(cod, [])), versao)
            ind["grupo"] = grupo_de(cod, uf, m)
            indicadores[cod] = ind
    cont = lambda f: {k: sum(1 for i in indicadores.values() if f(i) == k)
                      for k in dict.fromkeys(f(i) for i in indicadores.values())}
    contagens = {"risco": cont(lambda i: i["risco"]), "dep_seguro": cont(lambda i: i["dep_seguro"]),
                 "qualidade": cont(lambda i: i["qualidade"]["classe"]),
                 "posicao_estrutural": cont(lambda i: i["posicao_estrutural"])}
    print("Indicadores:", {k: v for k, v in contagens.items()})

    # Grupos de referência: só municípios sem ressalva forte de dados entram nas estatísticas do grupo
    grupos = {}
    for cod, i in indicadores.items():
        if i["qualidade"]["classe"] == "insuficiente" or i["qualidade"]["neutro_suspeito"]:
            continue
        g = i["grupo"]
        chaves = [f"porte:{g['porte']}", f"regiao:{g['regiao']}", f"porte_regiao:{g['porte']}|{g['regiao']}"]
        if g["perfil"]:
            chaves += [f"perfil:{g['perfil']}", f"porte_perfil:{g['porte']}|{g['perfil']}"]
        if g["capital"]:
            chaves.append("capitais")
        for c in chaves:
            grupos.setdefault(c, []).append(i)
    grupos_resumo = {c: resumo_grupo(v) for c, v in sorted(grupos.items()) if len(v) >= 5}

    # ── Saída ──
    OUT_DIR.mkdir(exist_ok=True)
    por_uf = {}
    for cod, m in municipios.items():
        por_uf.setdefault(m["uf"], {})[cod] = dict(m["serie"], ind=indicadores.get(cod))
    meta_curta = {"ano_inicial": ANO_INI, "ano_final": ANO_FIM,
                  "unidade": "R$ de 2025 (constantes), arredondado ao real",
                  "partes": ["origem", "cpt", "destino", "seguro", "contra"],
                  "resultado": "origem + cpt + destino + seguro",
                  "contra": "receita sem a reforma (ICMS+ISS crescendo com o bolo nacional)",
                  "versao_modelo": versao["versao"], "atualizado_em": versao["data"],
                  "ind": "indicadores do município: risco fiscal, dependência do Seguro-Receita, qualidade da base e grupo de referência (regras em index.json, _meta.indicadores)"}
    for uf, muns in por_uf.items():
        with open(OUT_DIR / f"{uf}.json", "w", encoding="utf-8") as f:
            json.dump({"_meta": meta_curta, "uf": uf, "municipios": muns}, f,
                      ensure_ascii=False, separators=(",", ":"))

    caminho_nacional = []
    for a in anos:
        n = nac[a]
        caminho_nacional.append({
            "ano": a,
            "alpha_historico": round(n["alpha_a"], 6),
            "rho_seguro": round(rho_seguro(a), 6),
            "bolo": round(n["bolo_projetado"]), "ibs_bruto": round(n["ibs_bruto"]),
            "ibs_historico": round(n["ibs_historico"]),
            "ibs_destino_liquido": round(n["ibs_destino_liquido"]),
            "pool_seguro_receita": round(n["ibs_seguro_receita"]),
            "n_beneficiarios": resumo_ano[a]["n_beneficiarios"],
            "n_municipios_beneficiarios": resumo_ano[a]["n_municipios_beneficiarios"],
        })
    meta = {
        "descricao": ("Trajetória do resultado de cada município de 2029 a 2097, em quatro partes "
                      "(ICMS/ISS residual, IBS pelo critério histórico, IBS pelo destino, "
                      "Seguro-Receita) e a receita sem a reforma. Extensão de painel-municipios/ "
                      "(2029-2033), mesma fórmula de project_municipio."),
        **meta_curta,
        "cronograma_legal": {
            "peso_historico": "ADCT art. 131, §1º e LC 227/2026 art. 109: 80% (2029-2032), 90% (2033), cai 1/45 ao ano e zera em 2078.",
            "seguro_receita": ("ADCT art. 132 e LC 227/2026 art. 110: 5% do IBS de destino de 2029 a 2077; de 2078 a 2096 o "
                               "percentual cai 1/20 ao ano (4,75% em 2078, 0,25% em 2096); ADCT art. 132, §3º: extinção até 2097. "
                               "Modelado com 0% em 2097."),
            "cgibs": "0,2% do IBS de destino (art. 47, I, LC 227/2026), mantido de 2033 em diante.",
        },
        "premissas": [
            "PIB real de +2,2% ao ano, a mesma taxa da IFI usada até 2033, apenas continuada (estado estacionário, sem ciclo econômico).",
            "Valores em R$ constantes de 2025, sem IPCA.",
            "Receita média de referência e participação no destino de cada município ficam FIXAS no dado de 2025: a projeção não prevê migração de base, crescimento diferencial nem mudanças de população.",
            "Cenário de destino pleno, mesma metodologia do Estudo 15.",
        ],
        "aviso": ("Ele é construído a partir das regras da lei e de premissas simples. "
                  "Quanto mais longe o ano, maior a incerteza: use a forma da trajetória (quando o ganho começa a cair, "
                  "quanto depende do Seguro-Receita) mais do que o valor de um ano isolado."),
        "conferencias": {
            "agregado_uf_2029_2077": "idêntico a seguro-receita-repasses-longo-prazo.json",
            "decomposicao_2029_2033": "idêntica a painel-municipios/<UF>.json (componentes_por_ano)",
        },
    }
    meta["indicadores"] = {
        "risco": ("É o maior entre o risco de penhasco e o risco estrutural. Penhasco: só para quem depende do Seguro-Receita "
                  f"(parcela máxima na receita de 1% ou mais); mede a queda da variação frente ao cenário sem a reforma entre 2077 e 2097, "
                  f"em pontos percentuais: baixo abaixo de {LIM_PENHASCO_PP[0]}, moderado de {LIM_PENHASCO_PP[0]} a {LIM_PENHASCO_PP[1]}, "
                  f"elevado de {LIM_PENHASCO_PP[1]} a {LIM_PENHASCO_PP[2]}, crítico de {LIM_PENHASCO_PP[2]} ou mais. Estrutural: a variação "
                  f"em 2097, quando não há mais nenhuma compensação: baixo acima de {LIM_ESTRUTURAL[0]*100:.0f}%, moderado de "
                  f"{LIM_ESTRUTURAL[0]*100:.0f}% a {LIM_ESTRUTURAL[1]*100:.0f}%, elevado de {LIM_ESTRUTURAL[1]*100:.0f}% a "
                  f"{LIM_ESTRUTURAL[2]*100:.0f}%, crítico abaixo de {LIM_ESTRUTURAL[2]*100:.0f}%."),
        "dependencia_seguro": (f"Maior parcela do Seguro-Receita na receita projetada, de 2029 a 2096: nenhuma (até {str(round(LIM_DEP[0]*100, 1)).replace('.', ',')}%), baixa "
                               f"(abaixo de {LIM_DEP[1]*100:.0f}%), moderada (abaixo de {LIM_DEP[2]*100:.0f}%), alta (abaixo de {LIM_DEP[3]*100:.0f}%), "
                               "muito alta (acima disso)."),
        "ano_inicio_queda": f"Primeiro ano em que a variação fica {str(round(QUEDA_MATERIAL*100, 1)).replace('.', ',')} ponto percentual abaixo do seu pico, para quem teve ganho.",
        "ano_inicio_perda": "Primeiro ano, depois de 2033, em que a variação passa de ganho para perda (só para quem tem ganho em 2033).",
        "ano_recuperacao": "Primeiro ano, depois de 2033, em que a variação passa de perda para ganho (só para quem tem perda em 2033).",
        "posicao_estrutural": f"Variação em 2097: ganho acima de {LIM_NEUTRO*100:.0f}%, neutra entre -{LIM_NEUTRO*100:.0f}% e {LIM_NEUTRO*100:.0f}%, perda abaixo disso.",
        "qualidade": ("Base fiscal (ISS e cota-parte do ICMS, 2019-2025; 14 valores por município): robusta quando todos os valores vêm da DCA, sem alertas; "
                      "satisfatória com até 2 valores completados pelo RREO; com ressalvas quando há valor estimado pela série, descartado, alerta "
                      "de dados, mais de 2 valores do RREO ou participação neutra aproximada; insuficiente com 3 ou mais valores estimados ou "
                      "participação neutra suspeita."),
        "grupos": ("Estatísticas por grupo de referência (porte, região, perfil de dependência do ISS, capitais), sem os municípios de base "
                   "insuficiente, só para grupos com 5 municípios ou mais. Perfil: ISS com 40% ou mais da receita de referência, cota-parte "
                   "quando o ISS tem 15% ou menos, misto no meio."),
        "contagens": contagens,
    }
    with open(OUT_DIR / "index.json", "w", encoding="utf-8") as f:
        json.dump({"_meta": dict(meta, versao_modelo=versao["versao"], atualizado_em=versao["data"]),
                   "caminho_nacional": caminho_nacional, "grupos": grupos_resumo,
                   "n_municipios": len(municipios)}, f, ensure_ascii=False, separators=(",", ":"))

    tam = sum(p.stat().st_size for p in OUT_DIR.glob("*.json"))
    print(f"Salvo em {OUT_DIR}/ ({len(por_uf)} arquivos por UF + index.json) | {tam/1e6:.1f} MB no total")
    print(f"Municípios: {len(municipios)}")


if __name__ == "__main__":
    main()
