"""Gera sitemap.xml a partir das páginas do site.

Entra toda página .html que não esteja numa pasta excluída, não tenha meta robots noindex e cujo
canonical (quando houver) aponte para ela mesma. A data de modificação vem do último commit que
tocou o arquivo (ou de hoje, para arquivos ainda não commitados).

Uso: python3 -I scripts/gerar-sitemap.py
"""

import re
import subprocess
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

RAIZ = Path(__file__).resolve().parents[1]
BASE = "https://www.eduardoreisaraujo.com.br"
EXCLUIR_PASTAS = ("_src/", "enquetes/", "materiais/", "municipios-na-reforma/", "data/", "scripts/",
                  "artigos/", "node_modules/", ".github/", "api/")
EXCLUIR_ARQUIVOS = {"admin.html", "publicacoes/template.html", "404.html",
                    "painel-execucao-orcamentaria-es.html"}  # página avulsa, sem link no site
PRIORIDADE = [("", 1.0), ("estudos/", 0.8), ("publicacoes/", 0.8), ("na-midia/", 0.7), ("ensino/", 0.6)]


def url_de(rel):
    if rel == "index.html":
        return BASE + "/"
    if rel.endswith("/index.html"):
        return f"{BASE}/{rel[:-len('index.html')]}"
    return f"{BASE}/{rel}"


def lastmod(rel):
    try:
        out = subprocess.run(["git", "-C", str(RAIZ), "log", "-1", "--format=%cs", "--", rel],
                             capture_output=True, text=True, timeout=30).stdout.strip()
        status = subprocess.run(["git", "-C", str(RAIZ), "status", "--porcelain", "--", rel],
                                capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        out, status = "", ""
    return date.today().isoformat() if status or not out else out


def indexavel(texto, url):
    robots = re.search(r'<meta[^>]+name=["\']robots["\'][^>]*content=["\']([^"\']+)', texto, re.I)
    if robots and "noindex" in robots.group(1).lower():
        return False
    canon = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]*href=["\']([^"\']+)', texto, re.I)
    if canon:
        alvo = canon.group(1).strip()
        return alvo.rstrip("/") == url.rstrip("/") or alvo.rstrip("/") + "/index.html" == url
    return True


def prioridade(rel):
    if rel in ("index.html",):
        return 1.0
    for pref, p in PRIORIDADE[1:]:
        if rel.startswith(pref):
            return p
    return 0.7


def main():
    paginas = []
    for f in sorted(RAIZ.rglob("*.html")):
        rel = f.relative_to(RAIZ).as_posix()
        if rel in EXCLUIR_ARQUIVOS or rel.startswith(EXCLUIR_PASTAS) or "/assets/" in rel or rel.startswith("."):
            continue
        texto = f.read_text(encoding="utf-8", errors="ignore")
        url = url_de(rel)
        if indexavel(texto, url):
            paginas.append((url, lastmod(rel), prioridade(rel)))

    linhas = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, mod, pri in paginas:
        linhas.append(f"  <url><loc>{escape(url)}</loc><lastmod>{mod}</lastmod><priority>{pri:.1f}</priority></url>")
    linhas.append("</urlset>")
    (RAIZ / "sitemap.xml").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"sitemap.xml: {len(paginas)} páginas")


if __name__ == "__main__":
    main()
