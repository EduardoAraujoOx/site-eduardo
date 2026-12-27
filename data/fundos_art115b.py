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


def _valida_transferencias(ref):
    """Camada de verificação da transferência declarada pelo Estado (dca_transf_munis_por_uf).

    A cota-parte de cada município é reescalada ao valor que o Estado declara ter repassado; se não houver declaração, usa-se 25% do ICMS
    bruto. A soma da cota-parte declarada pelos próprios municípios (dca_cota_icms_por_uf) é a checagem independente: a razão
    declarado/soma municipal tem mediana de 1,00 e, nos casos legítimos, fica entre 0,8 e 1,1 (RR 2020, por exemplo).
    Desvio dentro dessa faixa ainda pode vir do erro de um só município, como Varginha em MG 2022-2023: ver data/aplica-correcoes-dca.py.
    Valor fora de 0,5 a 1,5 vez a soma municipal é erro de lançamento do Estado (AM 2023: R$ 12 milhões contra R$ 3,6 bilhões) e é
    descartado em memória; o cálculo cai na regra dos 25%. O valor original permanece em data/reforma-tributaria.json."""
    if ref.get("_transf_validada"):
        return ref
    transf = ref.get("dca_transf_munis_por_uf") or {}
    cota = ref.get("dca_cota_icms_por_uf") or {}
    descartadas = {}
    for ano, ufs in transf.items():
        for uf in list(ufs):
            decl, soma = ufs[uf], (cota.get(ano) or {}).get(uf)
            if decl is None or not soma:
                continue
            razao = decl / soma
            if razao < 0.5 or razao > 1.5:
                descartadas.setdefault(ano, {})[uf] = {"declarado": decl, "soma_municipal": soma, "razao": round(razao, 4)}
                del ufs[uf]
    ref["_transf_descartadas"] = descartadas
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
