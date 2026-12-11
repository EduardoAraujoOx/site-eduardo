"""Funções comuns da clipagem (página /na-midia/): leitura dos dados, veículos e identificadores."""

import hashlib
import json
import re
import unicodedata
import urllib.parse
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
MIDIA = RAIZ / "data" / "midia.json"
ARTIGOS = RAIZ / "data" / "artigos.json"
PAGINA = RAIZ / "na-midia" / "index.html"
DOMINIO_PROPRIO = "eduardoreisaraujo.com.br"

VEICULOS = {
    "agazeta.com.br": "A Gazeta",
    "tribunaonline.com.br": "A Tribuna (Tribuna Online)",
    "folhavitoria.com.br": "Folha Vitória (TV Vitória)",
    "g1.globo.com": "g1",
    "diariodorio.com": "Diário do Rio",
    "eshoje.com.br": "ES Hoje",
    "esbrasil.com.br": "ES Brasil",
    "seculodiario.com.br": "Século Diário",
    "gazetadopovo.com.br": "Gazeta do Povo",
    "sefaz.es.gov.br": "Portal da Sefaz-ES",
    "es.gov.br": "Governo do Espírito Santo",
    "brasil61.com": "Brasil 61",
    "cofecon.org.br": "Cofecon",
    "corecon-es.org.br": "Corecon-ES",
    "valor.globo.com": "Valor Econômico",
    "folha.uol.com.br": "Folha de S.Paulo",
    "estadao.com.br": "O Estado de S. Paulo",
}

TIPOS = {
    "artigo": "Artigo",
    "entrevista": "Entrevista",
    "citacao": "Citação",
    "institucional": "Institucional",
}


def normalizar(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).strip()


def chave_url(u):
    """Forma canônica para comparar endereços (sem esquema, www, barra final e parâmetros de rastreio)."""
    try:
        p = urllib.parse.urlparse((u or "").strip())
    except ValueError:
        return ""
    host = p.netloc.lower().removeprefix("www.")
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if not k.lower().startswith(("utm_", "fbclid", "gclid"))]
    caminho = urllib.parse.unquote(p.path).rstrip("/")
    return host + caminho + ("?" + urllib.parse.urlencode(q) if q else "")


def id_de(url):
    return hashlib.sha1(url.encode()).hexdigest()[:12]


def veiculo_de(url):
    host = urllib.parse.urlparse(url).netloc.lower().removeprefix("www.")
    for dom, nome in VEICULOS.items():
        if host == dom or host.endswith("." + dom):
            return nome
    return host


def ler_midia():
    if not MIDIA.exists():
        return {"itens": []}
    return json.loads(MIDIA.read_text(encoding="utf-8"))


def gravar_midia(doc):
    doc["itens"].sort(key=lambda x: (x.get("data") or "", x.get("titulo") or ""), reverse=True)
    MIDIA.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def artigos_externos():
    """Artigos do site (data/artigos.json) publicados originalmente em outro veículo."""
    if not ARTIGOS.exists():
        return []
    dados = json.loads(ARTIGOS.read_text(encoding="utf-8"))
    lista = dados.get("artigos", dados) if isinstance(dados, dict) else dados
    out = []
    for a in lista if isinstance(lista, list) else []:
        url = (a.get("linkExterno") or "").strip()
        if not url or DOMINIO_PROPRIO in url:
            continue
        out.append({
            "id": id_de(url),
            "data": (a.get("data") or "")[:10],
            "veiculo": veiculo_de(url),
            "titulo": a.get("titulo", ""),
            "url": url,
            "tipo": "artigo",
            "resumo": a.get("subtitulo") or a.get("resumo") or "",
            "status": "publicado",
            "origem": "artigos.json",
        })
    return out
