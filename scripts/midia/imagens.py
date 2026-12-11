"""Acha a imagem de capa de cada publicação da página /na-midia/ e guarda o endereço em data/midia-imagens.json.

A página mostra a miniatura direto do site do veículo (nada é copiado para cá). Para não pesar, o script
procura no srcset da própria matéria a menor versão da foto de capa com pelo menos LARGURA_MIN pixels;
sem srcset, fica a imagem do og:image. Se a foto some do veículo, o navegador do leitor não a carrega e a
página mostra o item só com o texto.

Cada endereço é consultado uma vez; os que não têm imagem (ou cujo site recusa o acesso) são tentados de
novo depois de TENTAR_DE_NOVO dias.

Uso: python3 -I scripts/midia/imagens.py [--max 80]
"""

import argparse
import html as htmllib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import RAIZ, artigos_externos, chave_url, ler_midia  # noqa: E402

ARQUIVO = RAIZ / "data" / "midia-imagens.json"
AGENTE = "Mozilla/5.0 (compatible; clipagem-eduardoreisaraujo/1.0; +https://www.eduardoreisaraujo.com.br/na-midia/)"
LARGURA_MIN = 240
TENTAR_DE_NOVO = 30
LIMITE_BYTES = 3_000_000
PESO_MAXIMO = 80_000  # foto sem versão reduzida acima disso não vira miniatura


def ler():
    if ARQUIVO.exists():
        return json.loads(ARQUIVO.read_text(encoding="utf-8"))
    return {}


def gravar(dados):
    ARQUIVO.write_text(json.dumps(dict(sorted(dados.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def baixar(url):
    req = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "text/html, */*"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read(LIMITE_BYTES).decode("utf-8", "replace")


def https(u, base):
    u = htmllib.unescape((u or "").strip())
    if not u:
        return ""
    u = urllib.parse.urljoin(base, u)
    p = urllib.parse.urlparse(u)
    return u if p.scheme == "https" and p.netloc and not re.search(r"[\s\"'<>]", u) else ""


def meta(pagina, prop):
    for padrao in (rf'<meta[^>]+(?:property|name)="{prop}"[^>]*\scontent="([^"]+)"',
                   rf'<meta[^>]+content="([^"]+)"[^>]*\s(?:property|name)="{prop}"'):
        m = re.search(padrao, pagina, re.I)
        if m:
            return m.group(1)
    return ""


def raiz_arquivo(u):
    """Nome do arquivo sem o sufixo de tamanho do WordPress (foto-1024x576.jpg -> foto)."""
    nome = urllib.parse.urlparse(u).path.rsplit("/", 1)[-1]
    nome = re.sub(r"\.(jpe?g|png|webp|gif|avif)$", "", nome, flags=re.I)
    return re.sub(r"-(\d+x\d+|scaled|e\d+)$", "", nome)


def menor_versao(pagina, capa, base):
    """A menor versão (largura >= LARGURA_MIN) da foto de capa listada num srcset ou citada na página."""
    raiz = raiz_arquivo(capa)
    melhor = None
    # versões no padrão do WordPress (pasta/foto-300x168.jpg) citadas em qualquer ponto da página
    pasta = urllib.parse.urlparse(capa).path.rsplit("/", 1)[0]
    for u, largura in re.findall(rf'(https?://[^"\'\s,]*{re.escape(pasta)}/{re.escape(raiz)}-(\d+)x\d+\.(?:jpe?g|png|webp))', pagina, re.I):
        u = https(u, base)
        if u and int(largura) >= LARGURA_MIN and (melhor is None or int(largura) < melhor[0]):
            melhor = (int(largura), u)
    if len(raiz) < 6:
        return melhor[1] if melhor else ""
    for srcset in re.findall(r'srcset="([^"]+)"', pagina):
        if raiz not in srcset:
            continue
        for parte in htmllib.unescape(srcset).split(","):
            pedacos = parte.strip().split()
            if len(pedacos) != 2 or not pedacos[1].endswith("w") or raiz not in pedacos[0]:
                continue
            try:
                largura = int(pedacos[1][:-1])
            except ValueError:
                continue
            u = https(pedacos[0], base)
            if u and largura >= LARGURA_MIN and (melhor is None or largura < melhor[0]):
                melhor = (largura, u)
    return melhor[1] if melhor else ""


GENERICAS = re.compile(r"(og-default|default-image|placeholder|logo|-horizontal\.\w+)[^/]*$", re.I)
# Serviços de imagem que aceitam a largura no endereço (o d'A Gazeta): pede-se a versão pequena.
REDIMENSIONAVEIS = {"netdeal.com.br": "files.ndeal.app", "files.ndeal.app": "files.ndeal.app"}


def reduzir(u):
    p = urllib.parse.urlparse(u)
    q = urllib.parse.parse_qsl(p.query)
    host = REDIMENSIONAVEIS.get(p.netloc.lower().removeprefix("www."))
    if host and "/api/images/proxy" in p.path:
        q = [("quality", "75"), ("width", "320")] + [(k, v) for k, v in q if k not in ("width", "quality", "height")]
        return urllib.parse.urlunparse(p._replace(netloc=host, query=urllib.parse.urlencode(q, safe=":/")))
    chaves = {k for k, _ in q}
    if {"width", "height", "rmode"} <= chaves:  # redimensionador dos sites do governo do ES (?width=600&height=600&rmode=max)
        q = [(k, "320" if k in ("width", "height") else v) for k, v in q]
        return urllib.parse.urlunparse(p._replace(query=urllib.parse.urlencode(q, safe=":/")))
    return u


def peso(u):
    """Tamanho da imagem em bytes (0 se não houver imagem nesse endereço; -1 se o site não informar)."""
    req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": AGENTE})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            if r.status != 200 or r.headers.get_content_maintype() != "image":
                return 0
            return int(r.headers.get("Content-Length") or -1)
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return 0


def existe(u):
    return peso(u) != 0


def miniatura_wordpress(pagina, capa):
    """O WordPress grava, ao lado da foto, a versão de 300 px de largura (foto-300x169.jpg), mesmo quando a
    página não a lista. A altura sai da proporção informada em og:image:width/height; confere-se se existe."""
    p = urllib.parse.urlparse(capa)
    m = re.match(r"(.*/wp-content/uploads/.+?)(-scaled)?\.(jpe?g|png|webp)$", p.path, re.I)
    if not m or re.search(r"-\d+x\d+$", m.group(1)):
        return ""
    try:
        w, h = int(meta(pagina, "og:image:width")), int(meta(pagina, "og:image:height"))
    except ValueError:
        return ""
    if w <= 400 or h <= 0:
        return ""
    for alt in (round(300 * h / w), int(300 * h / w)):
        u = urllib.parse.urlunparse(p._replace(path=f"{m.group(1)}-300x{alt}.{m.group(3)}", query=""))
        if existe(u):
            return u
    return ""


def capa_de(url):
    pagina = baixar(url)
    capa = https(meta(pagina, "og:image") or meta(pagina, "twitter:image"), url)
    if not capa or GENERICAS.search(urllib.parse.urlparse(capa).path) or "/social-image/" in capa:
        return ""
    escolhida = reduzir(menor_versao(pagina, capa, url) or miniatura_wordpress(pagina, capa) or capa)
    # Sem versão pequena, a foto original só entra se for leve; se pesar demais, o item fica só com o texto.
    if escolhida == capa and peso(capa) > PESO_MAXIMO:
        return ""
    return escolhida


def itens_da_pagina():
    vistos, out = set(), []
    for it in ler_midia().get("itens", []) + artigos_externos():
        k = chave_url(it.get("url"))
        if it.get("status", "publicado") == "publicado" and k and k not in vistos and "news.google.com" not in k:
            vistos.add(k)
            out.append(it)
    out.sort(key=lambda x: x.get("data") or "", reverse=True)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--max", type=int, default=80, help="máximo de páginas consultadas nesta rodada")
    ap.add_argument("--minutos", type=float, default=0, help="teto de tempo da rodada (0 = sem teto)")
    args = ap.parse_args()

    dados = ler()
    hoje = date.today()
    prazo = time.monotonic() + 60 * args.minutos if args.minutos > 0 else None
    feitos = achadas = 0
    for it in itens_da_pagina():
        if feitos >= args.max or (prazo and time.monotonic() > prazo):
            break
        k = chave_url(it["url"])
        reg = dados.get(k)
        if reg and (reg.get("imagem") or reg.get("visto", "") > (hoje - timedelta(days=TENTAR_DE_NOVO)).isoformat()):
            continue
        feitos += 1
        try:
            imagem = capa_de(it["url"])
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            imagem = ""
        dados[k] = {"imagem": imagem, "visto": hoje.isoformat()}
        achadas += bool(imagem)
        time.sleep(0.7)
    if feitos:
        gravar(dados)
    print(f"imagens: {feitos} páginas consultadas, {achadas} com imagem; {sum(1 for v in dados.values() if v.get('imagem'))} no total")


if __name__ == "__main__":
    main()
