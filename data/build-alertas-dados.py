#!/usr/bin/env python3
"""
Alertas de qualidade de dados por município (ISS e cota-parte do ICMS da DCA, 2019-2025), exibidos na ficha do portal.

O portal mantém o valor oficial declarado ao Siconfi; o alerta só informa o ente de que a série tem um ponto a conferir. Considera
apenas valores declarados na DCA (os anos preenchidos por RREO ou estimativa não entram), e dois critérios, por componente (ISS e cota-parte):

  repeticao  o mesmo valor, com centavos iguais, em dois anos seguidos, de pelo menos R$ 1 milhão (padrão de duplicidade de lançamento,
             como ocorreu em Varginha-MG em 2022 e 2023, hoje corrigido em data/correcoes-dca.json);
  desvio     valor de um ano pelo menos 5 vezes acima, ou 5 vezes abaixo, da mediana dos demais anos declarados (mínimo de 4 anos de
             comparação), com diferença de pelo menos R$ 5 milhões (evita marcar municípios pequenos, onde a oscilação é só ruído).

Saída: data/alertas-dados.json  {criterios, municipios: {cod: [{campo, anos, valor, repetido, mediana}]}, correcoes: {cod: nota}}
"correcoes" traz a nota exibida na ficha dos municípios com valor da DCA corrigido (data/correcoes-dca.json, campo notas_ficha).
Nada aqui altera o cálculo do modelo. Executar a partir da raiz do repositório (depois de qualquer coleta da DCA).
"""
import json
import statistics as st
from pathlib import Path

HERE = Path(__file__).parent
ANOS = [str(a) for a in range(2019, 2026)]
CAMPOS = (("valor", "ISS"), ("cota_parte_icms", "cota-parte do ICMS"))
MIN_REPETICAO = 1e6
MIN_DESVIO = 5e6
RAZAO = 5
MIN_ANOS_COMPARACAO = 4


def declarados(det, cod, campo):
    out = {}
    for a in ANOS:
        x = (det.get(a) or {}).get(cod) or {}
        v = x.get(campo)
        if v and not (x.get("origem") or {}).get(campo):
            out[a] = v
    return out


def reais(v):
    if v < 1e6:
        return "R$ " + f"{v / 1e3:.1f}".replace(".", ",") + " mil"
    return "R$ " + f"{v / 1e6:.1f}".replace(".", ",") + " mi"


def nota(itens):
    """Texto padrão da ficha para valor da DCA trocado pelo RREO."""
    partes = [f"{campo} de {ano}: {reais(i['declarado'])} na DCA e {reais(i['adotado'])} no RREO" for ano, campo, i in itens]
    return ("O valor declarado na DCA destoa da série do município, e o RREO do mesmo ano, também declarado ao Siconfi, a acompanha. "
            "O cálculo usa o RREO. " + "; ".join(partes) + ". Se o município retificar a declaração, o portal passará a usar o valor retificado.")


def main():
    ref = json.loads((HERE / "reforma-tributaria.json").read_text(encoding="utf-8"))
    det = ref["dca_detalhes"]
    cods = sorted({c for a in ANOS for c in (det.get(a) or {})})
    saida = {}
    for cod in cods:
        uf = next(((det[a].get(cod) or {}).get("uf") for a in ANOS if cod in (det.get(a) or {})), None)
        if uf == "DF":
            continue
        itens = []
        for campo, rotulo in CAMPOS:
            dec = declarados(det, cod, campo)
            marcados = {}   # valor (centavos) -> anos marcados
            for a, b in zip(ANOS, ANOS[1:]):
                if a in dec and b in dec and abs(dec[a] - dec[b]) < 0.005 and dec[a] >= MIN_REPETICAO:
                    marcados.setdefault(round(dec[a], 2), {"anos": set(), "repetido": True})["anos"].update((a, b))
            for a, v in dec.items():
                outros = [dec[x] for x in dec if x != a]
                if len(outros) < MIN_ANOS_COMPARACAO:
                    continue
                m = st.median(outros)
                if m > 0 and abs(v - m) >= MIN_DESVIO and (v / m >= RAZAO or v / m <= 1 / RAZAO):
                    marcados.setdefault(round(v, 2), {"anos": set(), "repetido": False})["anos"].add(a)
            for valor, info in marcados.items():
                anos = sorted(info["anos"])
                outros = [dec[x] for x in dec if x not in anos]
                med = st.median(outros) if len(outros) >= MIN_ANOS_COMPARACAO else None
                itens.append({"campo": rotulo, "anos": anos, "valor": valor, "repetido": info["repetido"],
                              "mediana": round(med, 2) if med is not None else None})
        if itens:
            saida[cod] = itens
    # só exibe a nota da correção de fato aplicada; sem texto próprio em notas_ficha, usa o texto padrão
    cor = json.loads((HERE / "correcoes-dca.json").read_text(encoding="utf-8"))
    feitos = {}
    for c in cor["correcoes"]:
        orig = det[c["ano"]][c["cod"]].get("origem") or {}
        for k, i in c["campos"].items():
            if orig.get(k) == i["fonte"]:
                feitos.setdefault(c["cod"], []).append((c["ano"], dict(CAMPOS)[k], i))
    lista = [{"nome": c["nome"], "uf": c["uf"], "ano": c["ano"], "receita": dict(CAMPOS)[k], "declarado": i["declarado"],
              "adotado": det[c["ano"]][c["cod"]][k], "fonte": i["fonte"]}
             for c in sorted(cor["correcoes"], key=lambda c: (c["uf"], c["nome"], c["ano"])) for k, i in c["campos"].items()
             if (det[c["ano"]][c["cod"]].get("origem") or {}).get(k) == i["fonte"]]
    notas = {cod: cor["notas_ficha"].get(cod) or nota(itens) for cod, itens in feitos.items()}
    out = {
        "criterios": {
            "repeticao": f"mesmo valor em dois anos seguidos, de pelo menos R$ {MIN_REPETICAO / 1e6:.0f} milhão",
            "desvio": f"valor {RAZAO} vezes acima ou abaixo da mediana dos demais anos declarados (mín. {MIN_ANOS_COMPARACAO} anos), com diferença de pelo menos R$ {MIN_DESVIO / 1e6:.0f} milhões",
            "base": "somente valores declarados na DCA (anos preenchidos por RREO ou estimativa ficam de fora)",
        },
        "n_municipios": len(saida),
        "municipios": saida,
        "correcoes": notas,
        "lista_correcoes": lista,
    }
    (HERE / "alertas-dados.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(saida)} municípios com alerta")


if __name__ == "__main__":
    main()
