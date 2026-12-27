"""Soma ao FECOP, em memória, o ajuste dos fundos estaduais do art. 115, I, "b"
(LC 227/2026) e art. 350, II, "b" (LC 214/2025).

O ajuste mora na chave ``ajuste_fundos_art115b`` de data/reforma-tributaria.json,
gravada por data/build-fundos-art115-b.py. Fica em chave própria porque o fluxo
collect-dca-estados.yml reescreve ``dca_fecop_br`` e ``dca_fecop_por_uf`` por
inteiro a cada coleta, o que apagaria qualquer valor misturado ali.

Tratamento: como o FECOP, a contribuição pertence só ao Estado e não passa pela
cota-parte municipal do ICMS (art. 115, I, "b": "após a aplicação, quando
couber, do disposto na alínea 'a' do inciso IV do caput do art. 158 da CF").
"""


FAIXA_TRANSF = (0.9, 1.1)      # razão aceita entre a transferência declarada pelo Estado e a soma municipal


def _valida_transferencias(ref):
    """Camada de verificação da transferência declarada pelo Estado (dca_transf_munis_por_uf).

    A cota-parte de cada município é reescalada ao valor que o Estado declara ter repassado. A soma da cota-parte declarada pelos próprios
    municípios (dca_cota_icms_por_uf) é a checagem independente: a razão declarado/soma municipal tem mediana de 1,00.
    A soma municipal substitui a transferência do Estado, em memória, em dois casos:
      - o Estado não declara o valor (41 pares UF x ano de 2019 a 2025). Antes se usavam 25% do ICMS bruto, que é teto teórico e não repasse;
      - a razão fica fora de 0,9 a 1,1 (RR 2020: 0,80, com repasse de 19,9% do ICMS; AM 2023: R$ 12 milhões contra R$ 3,6 bilhões).
    O valor original permanece em data/reforma-tributaria.json. Sem soma municipal, o cálculo ainda cai nos 25%.
    A soma municipal precisa estar limpa: ver data/aplica-correcoes-dca.py (Varginha distorcia o total de MG em 2022-2023)."""
    if ref.get("_transf_validada"):
        return ref
    transf = ref.setdefault("dca_transf_munis_por_uf", {})
    cota = ref.get("dca_cota_icms_por_uf") or {}
    descartadas, ausentes = {}, {}
    for ano, icms in (ref.get("dca_icms_por_uf") or {}).items():
        ufs = transf.get(ano)
        if ufs is None:
            ufs = transf[ano] = {}
        for uf in icms:
            decl, soma = ufs.get(uf), (cota.get(ano) or {}).get(uf)
            if uf == "DF" or not soma:
                continue
            if decl is None:
                ausentes.setdefault(ano, []).append(uf)
                ufs[uf] = soma
            elif not FAIXA_TRANSF[0] <= decl / soma <= FAIXA_TRANSF[1]:
                descartadas.setdefault(ano, {})[uf] = {"declarado": decl, "soma_municipal": soma, "razao": round(decl / soma, 4)}
                ufs[uf] = soma
    ref["_transf_descartadas"], ref["_transf_ausentes"] = descartadas, ausentes
    ref["_transf_validada"] = True
    return ref


def fold(ref):
    """Devolve ``ref`` com o ajuste somado a dca_fecop_por_uf e dca_fecop_br e com a transferência estadual validada.
    Idempotente: uma segunda chamada não soma de novo."""
    _valida_transferencias(ref)
    aj = ref.get("ajuste_fundos_art115b")
    if not aj or ref.get("_fundos_art115b_aplicado"):
        return ref
    por_uf = ref.setdefault("dca_fecop_por_uf", {})
    for ano, ufs in aj.get("fecop_por_uf", {}).items():
        d = por_uf.setdefault(ano, {})
        for uf, v in ufs.items():
            d[uf] = (d.get(uf) or 0) + v
    br = ref.setdefault("dca_fecop_br", {})
    for ano, v in aj.get("fecop_br", {}).items():
        br[ano] = (br.get(ano) or 0) + v
    ref["_fundos_art115b_aplicado"] = True
    return ref
