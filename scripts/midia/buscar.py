"""Busca diária de menções na imprensa para a página /na-midia/.

Consulta a busca dos próprios veículos (feeds WordPress da Tribuna e da ES Brasil) e o Google Notícias
com as buscas de scripts/midia/config.json, descarta homônimos e o que já está em data/midia.json
(publicado, pendente ou descartado) e acrescenta o resto ao arquivo. Sempre que há texto da matéria
(no feed ou na página do veículo), o robô confere se o nome aparece perto de um termo de contexto
(economista, Fucape, Tesouro Estadual...): confirmada, a menção entra como "publicado" quando
publicar_confiaveis está ligado; o texto sem o nome descarta o item. Sem texto para conferir, vale a
regra antiga: nome completo em veículo conhecido entra direto, o resto fica "pendente" até a revisão
(scripts/midia/revisar.py).

Grava em --novidades um JSON com o que entrou nesta rodada, lido depois pelo envio do e-mail.

Uso (sem dependências externas):
  python3 -I scripts/midia/buscar.py                    # janela padrão do config
  python3 -I scripts/midia/buscar.py --dias 365         # varredura mais longa (primeira carga)
  python3 -I scripts/midia/buscar.py --feed arquivo.xml # lê um RSS local em vez da rede (teste)
"""

import argparse
import base64
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import html as htmllib
import unicodedata
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import chave_url, id_de, ler_midia, gravar_midia, normalizar, veiculo_de, artigos_externos  # noqa: E402

CONFIG = Path(__file__).resolve().parent / "config.json"
BRASILIA = timezone(timedelta(hours=-3))
AGENTE = "Mozilla/5.0 (compatible; clipagem-eduardoreisaraujo/1.0; +https://www.eduardoreisaraujo.com.br/na-midia/)"
LIMITE_BYTES = 5_000_000
GN = "https://news.google.com/rss/search?q={q}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
CE = "{http://purl.org/rss/1.0/modules/content/}encoded"
NOME = re.compile(r"Eduardo\s+(?:Reis\s+)?Ara[úu]jo", re.I)
ANTES, DEPOIS = 140, 220  # janela de texto em volta do nome onde se procura o contexto


def baixar(url, tentativas=3, aceitar="application/rss+xml, application/xml, text/xml, */*"):
    ultimo = None
    for n in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": aceitar})
            with urllib.request.urlopen(req, timeout=30) as r:
                dados = r.read(LIMITE_BYTES + 1)
            if len(dados) > LIMITE_BYTES:
                raise ValueError("resposta acima do limite de tamanho")
            return dados
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as e:
            ultimo = e
            time.sleep(3 * (n + 1))
    raise RuntimeError(str(ultimo))


def url_segura(u):
    try:
        p = urllib.parse.urlparse((u or "").strip())
    except ValueError:
        return ""
    return u.strip() if p.scheme in ("http", "https") and p.netloc else ""


def link_original(u):
    """Links antigos do Google Notícias trazem o endereço original em base64; os novos não, e ficam como estão."""
    m = re.search(r"news\.google\.com/(?:rss/)?articles/([A-Za-z0-9_-]+)", u or "")
    if not m:
        return u
    try:
        bruto = base64.urlsafe_b64decode(m.group(1) + "=" * (-len(m.group(1)) % 4))
    except (ValueError, TypeError):
        return u
    achado = re.search(rb"https?://[\x21-\x7e]+", bruto)
    if not achado:
        return u
    cand = achado.group(0).decode("ascii", "ignore")
    cand = re.split(r"[\x00-\x20\"<>]", cand)[0]
    return cand if url_segura(cand) and "news.google.com" not in cand else u


def ler_feed(dados):
    """[{titulo, url, data, veiculo, site}] de um RSS do Google Notícias. Recusa DTD e entidades (XML não confiável)."""
    if b"<!ENTITY" in dados.upper() or b"<!DOCTYPE" in dados.upper():
        raise ValueError("feed com DTD recusado")
    raiz = ET.fromstring(sanear(dados))
    itens = []
    for no in raiz.iter("item"):
        titulo = re.sub(r"\s+", " ", no.findtext("title") or "").strip()
        link = url_segura(no.findtext("link"))
        fonte = no.find("source")
        veiculo = (fonte.text or "").strip() if fonte is not None else ""
        site = url_segura(fonte.get("url")) if fonte is not None else ""
        try:
            data = parsedate_to_datetime(no.findtext("pubDate") or "")
            if data.tzinfo is None:
                data = data.replace(tzinfo=timezone.utc)
        except (TypeError, ValueError):
            data = None
        if veiculo and titulo.endswith(" - " + veiculo):
            titulo = titulo[: -len(veiculo) - 3].strip()
        if titulo and link:
            item = {"titulo": htmllib.unescape(titulo), "url": link_original(link), "data": data, "veiculo": veiculo, "site": site}
            corpo = (no.findtext(CE) or "") + " " + (no.findtext("description") or "")
            if no.find(CE) is not None:  # feed do próprio veículo: traz a matéria inteira
                item["texto"] = texto_de(corpo)
            item["categorias"] = [htmllib.unescape(c.text or "") for c in no.findall("category")]
            itens.append(item)
    return itens


XML_BASICAS = {"amp", "lt", "gt", "quot", "apos"}


def sanear(dados):
    """Troca entidades nomeadas do HTML (&ndash;, &nbsp;...), que o XML não conhece, por referências numéricas."""
    def troca(m):
        nome = m.group(1)
        if nome in XML_BASICAS:
            return m.group(0)
        ch = htmllib.unescape(f"&{nome};")
        return f"&amp;{nome};" if ch == f"&{nome};" else "".join(f"&#{ord(c)};" for c in ch)
    texto = dados.decode("utf-8", "replace") if isinstance(dados, bytes) else dados
    return re.sub(r"&([A-Za-z][A-Za-z0-9]{1,31});", troca, texto).encode("utf-8")


def texto_de(html):
    """Texto corrido de um trecho de HTML (sem scripts, estilos e marcações)."""
    if isinstance(html, bytes):
        html = html.decode("utf-8", "replace")
    html = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", html)
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", html))).strip()


# Palavras que abrem a frase antes do nome sem fazer parte dele ("Segundo Eduardo Araújo, ...").
INTRODUTORAS = {"segundo", "para", "conforme", "diz", "disse", "afirma", "afirmou", "explica", "explicou", "avalia",
                "avaliou", "observa", "destaca", "ressalta", "lembra", "pontua", "alerta", "acrescenta", "completa",
                "comenta", "analisa", "economista", "professor", "doutor", "mestre", "consultor", "auditor"}


def nome_composto(texto, m):
    """True quando o nome achado é o fim de outro nome (Carlos Eduardo Araújo): a palavra anterior começa com
    maiúscula, não é uma palavra introdutória e não abre a frase."""
    antes = texto[max(0, m.start() - 60):m.start()]
    w = re.search(r"(^|.)\s*([A-ZÀ-Ý][a-zà-ÿ]+)\s+$", antes, re.S)
    if not w:
        return False
    if normalizar(w.group(2)) in INTRODUTORAS:
        return False
    return not (w.group(1) == "" and len(antes) < 60 or w.group(1) in '.!?:;"“(')


def conferir(cfg, texto):
    """'confirmado' quando o nome aparece perto de um termo de contexto; 'nome' quando aparece sem contexto;
    None quando não aparece. Ignora nomes compostos (Carlos Eduardo Araújo)."""
    achou = False
    for m in NOME.finditer(texto or ""):
        if nome_composto(texto, m):
            continue
        achou = True
        janela = texto[max(0, m.start() - ANTES):m.end() + DEPOIS]
        if contem(janela, cfg.get("contexto_texto", [])):
            return "confirmado"
    return "nome" if achou else None


def slug(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


class Indice:
    """Acha o endereço direto de uma matéria pelo título, no mapa do site do veículo (um arquivo por mês)."""

    def __init__(self, cfg):
        self.modelos = cfg.get("indice_slug", {})
        self.cache = {}

    def mes(self, modelo, ano, mes):
        k = (modelo, ano, mes)
        if k not in self.cache:
            mapa = {}
            try:
                bruto = baixar(modelo.format(ano=ano, mes=f"{mes:02d}"), tentativas=2).decode("utf-8", "replace")
                for loc in re.findall(r"<loc>([^<]+)</loc>", bruto):
                    base = re.sub(r"-\d{4}$", "", loc.rstrip("/").rsplit("/", 1)[-1])
                    mapa.setdefault(base, loc.strip())
            except RuntimeError:
                pass
            self.cache[k] = mapa
        return self.cache[k]

    def achar(self, r):
        d = dominio(r["site"] or r["url"])
        modelo = next((m for dom, m in self.modelos.items() if d == dom or d.endswith("." + dom)), None)
        if not modelo or not r["data"]:
            return None
        alvo = slug(r["titulo"])
        ano, mes = r["data"].year, r["data"].month
        for a, m in ((ano, mes), (ano - (mes == 1), 12 if mes == 1 else mes - 1)):
            u = self.mes(modelo, a, m).get(alvo)
            if u and url_segura(u):
                return u
        return None


def contem(texto, termos):
    t = normalizar(texto)
    return any(re.search(r"(?<![a-z0-9])" + re.escape(normalizar(x)), t) for x in termos)


def dominio(u):
    return urllib.parse.urlparse(u or "").netloc.lower().removeprefix("www.")


def no_dominio(lista, *urls):
    doms = [dominio(u) for u in urls if u]
    return any(d == v or d.endswith("." + v) for d in doms for v in lista)


def conhecido(cfg, *urls):
    return no_dominio(cfg["veiculos_conhecidos"], *urls)


def com_nome(categorias):
    return any(NOME.search(c or "") for c in categorias or [])


def tipo_de(cfg, r):
    d = dominio(r["site"] or r["url"])
    if d.endswith("gov.br"):
        return "institucional"
    if r.get("autoria") or re.search(r"\bpor:\s*Eduardo\s+(?:Reis\s+)?Ara[úu]jo", r.get("texto") or "", re.I):
        return "artigo"  # artigo de opinião (A Gazeta) ou coluna assinada (A Tribuna)
    cats = [normalizar(c) for c in r.get("categorias") or []]
    if com_nome(r.get("categorias")) and any(c in ("artigos", "artigo", "opiniao", "colunistas") for c in cats):
        return "artigo"  # coluna na ES Brasil
    if contem(r["titulo"], ["entrevista"]):
        return "entrevista"
    return "citacao"


def obter_texto(cfg, r, indice):
    """Texto da matéria para conferir a menção: o do próprio feed ou o da página do veículo, quando ele está
    em conferir_texto. Links do Google Notícias são trocados pelo endereço direto achado no mapa do site."""
    if r.get("texto"):
        return r["texto"]
    if not no_dominio(cfg.get("conferir_texto", []), r["site"], r["url"]):
        return None
    if "news.google.com" in r["url"]:
        direto = indice.achar(r)
        if not direto:
            return None
        r["url_busca"], r["url"] = r["url"], direto
    try:
        pagina = baixar(r["url"], tentativas=2, aceitar="text/html, */*").decode("utf-8", "replace")
    except RuntimeError:
        return None
    autor = re.search(r'"contributor_participation","value":"([^"]*)"', pagina)
    if autor and NOME.search(autor.group(1)):
        r["autoria"] = True
    r["texto"] = texto_de(pagina)
    return r["texto"]


def verificar(cfg, r, indice):
    """'texto' (menção conferida no texto, na autoria ou na tag do veículo), 'nome' (o nome aparece, sem
    contexto que confirme), 'ausente' (há texto e o nome não está nele) ou 'titulo' (sem texto para conferir)."""
    if r.get("direta") and not r.get("texto"):
        return "texto" if com_nome(r.get("categorias")) else "ausente"  # busca frouxa: só vale a tag com o nome
    texto = obter_texto(cfg, r, indice)
    if r.get("autoria"):
        return "texto"
    if not texto:
        return "titulo"
    return {"confirmado": "texto", "nome": "nome"}.get(conferir(cfg, texto), "ausente")


def coletar(cfg, dias, feed_local=None):
    """Roda as buscas diretas e as consultas e devolve os resultados com a consulta que os trouxe
    (sem repetir endereço nem título)."""
    vistos, titulos, out, falhas = set(), set(), [], []

    def guardar(r, q):
        k, t = chave_url(r["url"]), normalizar(r["titulo"])
        if k in vistos or t in titulos:
            return
        vistos.add(k)
        titulos.add(t)
        r["consulta"] = q
        out.append(r)

    if not feed_local:
        for fonte in cfg.get("buscas_diretas", []):
            for termo in cfg.get("termos_diretos", []):
                rotulo = f'{fonte["veiculo"]}: {termo}'
                try:
                    dados = baixar(fonte["feed"].format(q=urllib.parse.quote_plus(termo)))
                    lidos = ler_feed(dados)
                except (RuntimeError, ET.ParseError, ValueError) as e:
                    falhas.append(f"{rotulo}: {e}")
                    continue
                for r in lidos:
                    r["veiculo"] = r["veiculo"] or fonte["veiculo"]
                    r["direta"] = True
                    guardar(r, rotulo)
                time.sleep(2)

    for q in cfg["consultas"]:
        if feed_local:
            dados = Path(feed_local).read_bytes()
        else:
            try:
                dados = baixar(GN.format(q=urllib.parse.quote(f"{q} when:{dias}d")))
            except RuntimeError as e:
                falhas.append(f"{q}: {e}")
                continue
            time.sleep(2)
        try:
            lidos = ler_feed(dados)
        except (ET.ParseError, ValueError) as e:
            falhas.append(f"{q}: resposta inválida ({e})")
            continue
        for r in lidos:
            guardar(r, q)
        if feed_local:
            break
    return out, falhas


def descartar(cfg, r, limite):
    """Filtros baratos, antes de baixar qualquer página: fora da janela ou homônimo conhecido."""
    if r["data"] and r["data"] < limite:
        return True
    return contem(f'{r["titulo"]} {r["veiculo"]}', cfg["homonimos"])


def classificar(cfg, r, verif):
    """None quando o resultado deve ser ignorado; senão (status, confianca)."""
    texto = f'{r["titulo"]} {r["veiculo"]}'
    if verif == "ausente":
        return None
    if verif == "texto":
        return ("publicado" if cfg.get("publicar_confiaveis") else "pendente", "alta")
    if verif == "nome":
        return ("pendente", "media")
    nome = any(normalizar(n) in normalizar(r["consulta"]) for n in cfg["nome_completo"])
    if nome and conhecido(cfg, r["site"], r["url"]):
        return ("publicado" if cfg.get("publicar_confiaveis") else "pendente", "alta")
    if nome or contem(texto, cfg["contexto"]) or dominio(r["site"] or r["url"]).endswith("es.gov.br"):
        return ("pendente", "media")
    return ("pendente", "baixa")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dias", type=int, help="janela da busca em dias (padrão: config)")
    ap.add_argument("--feed", help="lê um RSS local em vez de consultar o Google Notícias")
    ap.add_argument("--novidades", help="arquivo JSON onde gravar o que entrou nesta rodada")
    args = ap.parse_args()

    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    dias = max(1, min(args.dias or cfg.get("janela_dias", 14), 3650))
    agora = datetime.now(timezone.utc).replace(microsecond=0)
    limite = agora - timedelta(days=dias)

    doc = ler_midia()
    itens = doc.setdefault("itens", [])
    conhecidos = itens + artigos_externos()
    urls = {chave_url(i.get("url")) for i in conhecidos} | {chave_url(i.get("url_busca")) for i in itens if i.get("url_busca")}
    titulos = {normalizar(i.get("titulo")) for i in conhecidos}

    resultados, falhas = coletar(cfg, dias, args.feed)
    indice = Indice(cfg)
    novos = []
    for r in resultados:
        if chave_url(r["url"]) in urls or normalizar(r["titulo"]) in titulos or descartar(cfg, r, limite):
            continue
        verif = verificar(cfg, r, indice)
        if chave_url(r["url"]) in urls:  # o endereço direto já estava no arquivo
            continue
        c = classificar(cfg, r, verif)
        if not c:
            continue
        status, confianca = c
        dia = (r["data"] or agora).astimezone(BRASILIA).date().isoformat()
        item = {
            "id": id_de(r["url"]),
            "data": dia,
            "veiculo": r["veiculo"] or veiculo_de(r["site"] or r["url"]),
            "titulo": r["titulo"],
            "url": r["url"],
            "tipo": tipo_de(cfg, r),
            "resumo": "",
            "status": status,
            "origem": "busca",
            "confianca": confianca,
            "verificacao": verif,
            "consulta": r["consulta"],
            "visto_em": agora.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "aviso_pendente": True,  # sai só depois que o e-mail for entregue
        }
        if r.get("url_busca"):
            item["url_busca"] = r["url_busca"]
            urls.add(chave_url(r["url_busca"]))
        urls.add(chave_url(r["url"]))
        titulos.add(normalizar(r["titulo"]))
        itens.append(item)
        novos.append(item)

    if novos:
        doc["atualizado"] = agora.astimezone(BRASILIA).date().isoformat()
        gravar_midia(doc)
    pend = [i for i in itens if i.get("status") == "pendente"]
    resumo = {
        "rodada": agora.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dias": dias,
        "consultas": len(cfg["consultas"]),
        "resultados": len(resultados),
        "falhas": falhas,
        "publicados": [i for i in novos if i["status"] == "publicado"],
        "pendentes_novos": [i for i in novos if i["status"] == "pendente"],
        "pendentes_total": len(pend),
    }
    if args.novidades:
        Path(args.novidades).write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(resultados)} resultados em {len(cfg['consultas'])} consultas; {len(novos)} novos "
          f"({len(resumo['publicados'])} publicados, {len(resumo['pendentes_novos'])} pendentes); "
          f"{len(pend)} aguardando revisão; {len(falhas)} falhas")
    for f in falhas:
        print("  falha:", f)
    if falhas and len(falhas) >= len(cfg["consultas"]):
        sys.exit(2)  # nenhuma consulta funcionou: o fluxo avisa


if __name__ == "__main__":
    main()
