"""Gera a lista estática da página /na-midia/ a partir de data/midia.json e data/artigos.json.

A lista vai escrita no HTML (entre os marcadores MIDIA:INICIO e MIDIA:FIM) para que buscadores e
leitores sem JavaScript vejam o conteúdo; o script da página só filtra o que já está ali.

Uso: python3 -I scripts/midia/gerar_pagina.py
"""

import html
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import PAGINA, TIPOS, artigos_externos, chave_url, ler_midia  # noqa: E402

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]


def data_br(iso):
    try:
        d = date.fromisoformat(iso[:10])
    except ValueError:
        return iso
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def publicados():
    vistos, itens = set(), []
    for it in ler_midia().get("itens", []) + artigos_externos():
        if it.get("status", "publicado") != "publicado":
            continue
        k = chave_url(it.get("url"))
        if not k or k in vistos:
            continue
        vistos.add(k)
        itens.append(it)
    itens.sort(key=lambda x: (x.get("data") or "", x.get("titulo") or ""), reverse=True)
    return itens


def veiculo_base(v):
    """Nome do veículo para o filtro, sem o complemento entre parênteses (A Tribuna (Tribuna Online) -> A Tribuna)."""
    return (v or "").split(" (")[0].strip()


def render(itens):
    e = lambda s: html.escape(s or "", quote=True)  # noqa: E731
    linhas, ano_atual = [], None
    for it in itens:
        ano = (it.get("data") or "")[:4] or "s.d."
        if ano != ano_atual:
            if ano_atual is not None:
                linhas.append("            </ol>\n        </section>")
            linhas.append(f'        <section class="midia-bloco" data-ano="{e(ano)}">\n'
                          f'            <h2 class="midia-ano-titulo">{e(ano)}</h2>\n'
                          f'            <ol class="midia-lista">')
            ano_atual = ano
        tipo = it.get("tipo") if it.get("tipo") in TIPOS else "citacao"
        resumo = f'\n                    <p class="midia-resumo">{e(it.get("resumo"))}</p>' if it.get("resumo") else ""
        linhas.append(
            f'                <li class="midia-item" data-tipo="{tipo}" data-ano="{e(ano)}" data-veiculo="{e(veiculo_base(it.get("veiculo")))}">\n'
            f'                    <div class="midia-meta"><span class="midia-veiculo">{e(it.get("veiculo"))}</span>'
            f'<time datetime="{e(it.get("data"))}">{e(data_br(it.get("data") or ""))}</time>'
            f'<span class="midia-tipo" data-tipo="{tipo}">{TIPOS[tipo]}</span></div>\n'
            f'                    <h3 class="midia-titulo"><a href="{e(it.get("url"))}" target="_blank" rel="noopener">{e(it.get("titulo"))}</a></h3>'
            f'{resumo}\n'
            f'                </li>')
    if ano_atual is not None:
        linhas.append("            </ol>\n        </section>")
    return "\n".join(linhas)


def main():
    itens = publicados()
    texto = PAGINA.read_text(encoding="utf-8")
    ini, fim = "<!-- MIDIA:INICIO -->", "<!-- MIDIA:FIM -->"
    a, b = texto.index(ini) + len(ini), texto.index(fim)
    novo = texto[:a] + "\n" + render(itens) + "\n" + texto[b:]
    if novo != texto:
        PAGINA.write_text(novo, encoding="utf-8")
    print(f"página /na-midia/: {len(itens)} publicações")


if __name__ == "__main__":
    main()
