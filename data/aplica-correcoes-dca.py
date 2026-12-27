#!/usr/bin/env python3
"""
Aplica as correções documentadas de data/correcoes-dca.json a data/reforma-tributaria.json e trava a cadeia se um único município
distorcer a cota-parte da sua UF.

Por que existe: a cota-parte de cada município é reescalada para que a soma da UF iguale o total informado pelo estado. Um erro grande de um
município reduz, portanto, a cota-parte de todos os outros da mesma UF (Varginha-MG, 2022 e 2023: 16 vezes o valor do RREO).

O valor corrigido entra em dca_detalhes com a fonte em "origem"; o declarado fica em "descartado". Os agregados (dca_iss_br, dca_iss_por_uf,
dca_cota_icms_por_uf) recebem a diferença. Idempotente: rodar de novo não altera nada. Se o ente retificar a DCA (valor coletado diferente do
"declarado"), a correção é ignorada, com aviso.

Deduções do ISS: dca-iss-deducoes.json (collect-dca-iss-deducoes.py) traz as "Outras Deduções da Receita" do ISS na DCA. O "valor" passa a
ser a receita bruta menos a dedução, e a bruta fica em "iss_bruto". Só vale para valor vindo da DCA e igual à receita bruta consultada junto
com a dedução; se a base mudou depois, avisa e não desconta. A dedução também é ignorada, com aviso, quando zera o ISS
ou leva metade ou mais dele e afasta o valor do nível dos anos próximos (erro na própria dedução; ver `implausivel`).

Trava: em cada UF e ano, nenhum município pode ter cota-parte declarada na DCA de pelo menos 3 vezes a mediana da sua própria participação na
UF e, ao mesmo tempo, excesso superior a 10% do total da UF. Se houver, o script termina com erro, para conferência antes de publicar.

Uso (da raiz do repositório):  python3 data/aplica-correcoes-dca.py       # primeira etapa de data/rodar-modelo.sh
"""
import json
import math
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "reforma-tributaria.json"
COR = HERE / "correcoes-dca.json"
DED = HERE / "dca-iss-deducoes.json"
ANOS = [str(a) for a in range(2019, 2026)]
LIM_RAZAO, LIM_EXCESSO = 3.0, 0.10


def estimativa(det, cod, uf, campo, ano, excluir):
    """média dos anos vizinhos, cada um x crescimento do componente nos demais municípios da UF com dado nos dois anos."""
    v = []
    for viz in (str(int(ano) - 1), str(int(ano) + 1)):
        base = (det.get(viz, {}).get(cod) or {}).get(campo)
        if not base or (cod, viz, campo) in excluir:
            continue
        a = b = 0.0
        for c, x in det[ano].items():
            w = det[viz].get(c) or {}
            if c != cod and x.get("uf") == uf and (x.get(campo) or 0) > 0 and (w.get(campo) or 0) > 0:
                a += x[campo]
                b += w[campo]
        if b:
            v.append(base * a / b)
    if not v:
        raise SystemExit(f"Sem ano vizinho para estimar {cod}/{ano}/{campo}")
    return round(sum(v) / len(v), 2)


def aplica(ref, correcoes):
    det = ref["dca_detalhes"]
    # a estimativa nunca usa como vizinho um ano que também está por corrigir com estimativa
    excluir = {(c["cod"], c["ano"], k) for c in correcoes for k, i in c["campos"].items() if i["fonte"] == "estimativa_serie"}
    ordem = sorted(((c, k, i) for c in correcoes for k, i in c["campos"].items()), key=lambda t: t[2]["fonte"] == "estimativa_serie")
    feitas = []
    for c, campo, info in ordem:
        reg = det[c["ano"]][c["cod"]]
        atual = reg.get(campo)
        ja = (reg.get("origem") or {}).get(campo) == info["fonte"]
        coletado = (campo == "valor" and reg.get("iss_bruto")) or atual   # o declarado na correção é a receita bruta
        if coletado is not None and not ja and abs(coletado - info["declarado"]) >= 0.005:
            print(f"AVISO: {c['nome']}/{c['uf']} {c['ano']} {campo}: valor coletado ({coletado:,.2f}) difere do declarado na correção "
                  f"({info['declarado']:,.2f}); possível retificação. Correção não aplicada.", file=sys.stderr)
            continue
        novo = info["adotado"] if info["fonte"] == "rreo" else estimativa(det, c["cod"], c["uf"], campo, c["ano"], excluir)
        delta = novo - (atual or 0.0)
        if abs(delta) >= 0.005:
            if campo == "valor":
                ref["dca_iss_br"][c["ano"]] += delta
                ref["dca_iss_por_uf"][c["ano"]][c["uf"]] += delta
            else:
                ref["dca_cota_icms_por_uf"][c["ano"]][c["uf"]] += delta
            reg[campo] = novo
        reg.setdefault("origem", {})[campo] = info["fonte"]
        reg.setdefault("descartado", {})[campo] = [{"fonte": "dca", "valor": info["declarado"], "esperado": novo}]
        feitas.append((c["nome"], c["uf"], c["ano"], campo, info["declarado"], novo, info["fonte"]))
    return feitas


def implausivel(ref, por_ano, corrigidos, ano, cod, liquido, bruta):
    """A dedução leva metade ou mais do ISS e afasta o valor do nível dos anos próximos (até dois antes e dois
    depois): o líquido fica abaixo da metade da mediana deles e mais longe dela do que a bruta. O erro está na
    dedução, e vale a receita bruta."""
    if liquido <= 0:
        return True
    if liquido > bruta / 2:
        return False
    outros = []
    for a in por_ano:
        reg = ref["dca_detalhes"][a].get(cod) or {}
        v = reg.get("valor")
        if a == ano or abs(int(a) - int(ano)) > 2 or v is None or (a, cod) in corrigidos:
            continue
        ded, br = por_ano[a].get(cod, (0, None))
        if br and (reg.get("origem") or {}).get("valor") in (None, "dca"):
            v = br - ded
        if v > 0:
            outros.append(v)
    if len(outros) < 2:
        return False
    med = st.median(outros)
    return liquido < med / 2 and abs(math.log(bruta / med)) < abs(math.log(liquido / med))


def corrigidos_iss(ref, correcoes):
    """(ano, cod) cujo ISS será de fato trocado por `aplica`. Se o município retificou a DCA, a correção não vale
    mais, e o valor novo recebe a dedução como qualquer outro."""
    out = set()
    for c in correcoes:
        info = c["campos"].get("valor")
        reg = ref["dca_detalhes"][c["ano"]].get(c["cod"]) or {}
        if info and (reg.get("valor") is None or (reg.get("origem") or {}).get("valor") == info["fonte"]
                     or abs(reg["valor"] - info["declarado"]) < 0.005):
            out.add((c["ano"], c["cod"]))
    return out


def deducoes(ref, por_ano, corrigidos):
    """Roda antes de `aplica`, para que a estimativa por anos vizinhos já use valores líquidos.
    Parte sempre da receita bruta ("iss_bruto", se já houve desconto): dedução retificada ou retirada é refeita."""
    n = 0
    for ano, entes in por_ano.items():
        for cod, reg in ref["dca_detalhes"][ano].items():
            atual, orig = reg.get("valor"), (reg.get("origem") or {}).get("valor")
            ded, bruta = entes.get(cod, (0, None))
            if atual is None or orig not in (None, "dca") or (ano, cod) in corrigidos or not (bruta or reg.get("iss_bruto")):
                continue
            base = reg.get("iss_bruto") or atual
            novo = base
            if bruta:
                liquido = round(bruta - ded, 2)
                if abs(base - bruta) >= 0.01 or implausivel(ref, por_ano, corrigidos, ano, cod, liquido, bruta):
                    print(f"AVISO: {reg['ente']}/{reg['uf']} {ano}: dedução do ISS não aplicada (base {base:,.2f}; bruta {bruta:,.2f}; dedução {ded:,.2f}).",
                          file=sys.stderr)
                else:
                    novo = liquido
            delta = novo - atual
            if abs(delta) >= 0.005:
                reg["valor"] = novo
                ref["dca_iss_br"][ano] += delta
                ref["dca_iss_por_uf"][ano][reg["uf"]] += delta
                if reg["uf"] == "ES" and (ref.get("dca_iss_es") or {}).get(ano) is not None:
                    ref["dca_iss_es"][ano] += delta
            if novo != base:
                reg["iss_bruto"] = base
                n += 1
            else:
                reg.pop("iss_bruto", None)
    return n


def distorcoes(ref):
    det, tot = ref["dca_detalhes"], {}
    for a in ANOS:
        for v in det[a].values():
            tot[(a, v["uf"])] = tot.get((a, v["uf"]), 0.0) + (v.get("cota_parte_icms") or 0.0)
    out = []
    for cod, v0 in det[ANOS[-1]].items():
        uf = v0["uf"]
        if uf == "DF":
            continue
        part = {a: ((det[a].get(cod) or {}).get("cota_parte_icms") or 0.0) / tot[(a, uf)] for a in ANOS}
        med = st.median(part.values())
        for a, p in part.items():
            if med > 0 and p / med >= LIM_RAZAO and p - med > LIM_EXCESSO and not ((det[a][cod].get("origem") or {}).get("cota_parte_icms")):
                out.append(f"{v0['ente']}/{uf} {a}: {p:.1%} da cota-parte da UF, contra mediana de {med:.1%}")
    return out


def main():
    texto = SRC.read_text(encoding="utf-8")
    ref = json.loads(texto)
    correcoes = json.loads(COR.read_text(encoding="utf-8"))["correcoes"]
    corrigidos = corrigidos_iss(ref, correcoes)
    print(f"deduções do ISS aplicadas: {deducoes(ref, json.loads(DED.read_text(encoding='utf-8'))['por_ano'], corrigidos)}")
    for n, uf, ano, campo, d, novo, f in aplica(ref, correcoes):
        print(f"{n}/{uf} {ano} {campo}: {d:,.2f} -> {novo:,.2f} ({f})")
    erros = distorcoes(ref)
    if erros:
        raise SystemExit("Cota-parte municipal que distorce o total da UF; conferir no RREO antes de publicar:\n  " + "\n  ".join(erros))
    novo_texto = json.dumps(ref, ensure_ascii=False, indent=2)
    if novo_texto != texto:
        SRC.write_text(novo_texto, encoding="utf-8")


if __name__ == "__main__":
    main()
