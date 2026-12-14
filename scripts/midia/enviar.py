"""E-mail diário da clipagem (página /na-midia/).

Manda um e-mail com as menções ainda não avisadas (marca aviso_pendente em data/midia.json): o
que entrou no site e o que aguarda revisão, com os ids prontos para publicar ou retirar. A marca só
sai depois da entrega; se o envio falhar, as mesmas menções voltam no e-mail seguinte. O resumo
gravado por buscar.py (--novidades) entra só para relatar consultas que falharam. Sem novidade,
não envia nada.
Cada destinatário recebe a sua cópia, sem ver o endereço dos outros.

Configuração por variáveis de ambiente (segredos e variáveis do repositório no GitHub; nada disso vai para o código):
  SMTP_USUARIO, SMTP_SENHA          conta que envia (no Gmail, use uma senha de app)
  SMTP_HOST (padrão smtp.gmail.com), SMTP_PORTA (padrão 587; 465 usa SSL direto)
  SMTP_REMETENTE                    opcional; padrão é o próprio SMTP_USUARIO
  SMTP_NOME                         opcional; nome exibido como remetente
  MIDIA_DESTINATARIOS               opcional; vírgula ou ponto e vírgula. Padrão: SMTP_REMETENTE ou SMTP_USUARIO
Sem SMTP_USUARIO e SMTP_SENHA o envio fica desativado e o script sai sem erro.

Uso:
  python3 -I scripts/midia/enviar.py --novidades novidades.json
  python3 -I scripts/midia/enviar.py --novidades novidades.json --teste           # envia mesmo sem novidade
  python3 -I scripts/midia/enviar.py --novidades novidades.json --prever a.html   # só grava o HTML
"""

import argparse
import html
import json
import os
import re
import smtplib
import ssl
import sys
from datetime import date, datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import TIPOS, gravar_midia, ler_midia  # noqa: E402

BRASILIA = timezone(timedelta(hours=-3))
SITE = "https://www.eduardoreisaraujo.com.br/na-midia/"
ACAO = "https://github.com/{repo}/actions/workflows/midia-diaria.yml"
COR = "#1A3A5C"
OURO = "#B8963E"


def e(s):
    return html.escape(s or "", quote=True)


def data_curta(iso):
    try:
        return date.fromisoformat(iso[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return iso


def link_seguro(u):
    return u if re.match(r"https?://", u or "") else ""


def destinatarios(bruto):
    vistos, out = set(), []
    for x in re.split(r"[,;\s]+", bruto or ""):
        x = x.strip()
        if re.fullmatch(r"[^@\s<>\",]+@[^@\s<>\",]+\.[^@\s<>\",]+", x) and x.lower() not in vistos:
            vistos.add(x.lower())
            out.append(x)
    return out


VERIF = {
    "texto": "nome conferido no texto",
    "nome": "nome no texto, sem contexto que confirme",
    "titulo": "não foi possível ler o texto",
}


def bloco_html(titulo, itens, rotulo_id, vazio=""):
    if not itens:
        return f'<p style="color:#666;margin:0 0 18px">{e(vazio)}</p>' if vazio else ""
    linhas = []
    for i in itens:
        url = link_seguro(i.get("url"))
        tit = f'<a href="{e(url)}" style="color:{COR};text-decoration:none;font-weight:600">{e(i.get("titulo"))}</a>' if url else e(i.get("titulo"))
        conf = {"alta": "confiança alta", "media": "confiança média", "baixa": "confiança baixa"}.get(i.get("confianca"), "")
        verif = VERIF.get(i.get("verificacao"), "")
        meta = " · ".join(x for x in (e(i.get("veiculo")), data_curta(i.get("data") or ""), TIPOS.get(i.get("tipo"), ""), conf, verif) if x)
        linhas.append(
            f'<tr><td style="padding:10px 0;border-bottom:1px solid #eee">'
            f'<div style="font-size:15px;line-height:1.4">{tit}</div>'
            f'<div style="font-size:12px;color:#666;margin-top:3px">{meta}</div>'
            f'<div style="font-size:12px;color:#444;margin-top:3px">{rotulo_id}: <code style="background:#f4f1ea;padding:1px 5px;border-radius:3px">{e(i.get("id"))}</code></div>'
            f'</td></tr>')
    return (f'<h2 style="font-size:16px;color:{COR};margin:22px 0 6px;border-bottom:2px solid {OURO};padding-bottom:4px">{e(titulo)} ({len(itens)})</h2>'
            f'<table role="presentation" width="100%" cellspacing="0" cellpadding="0">{"".join(linhas)}</table>')


def bloco_texto(titulo, itens, rotulo_id):
    if not itens:
        return ""
    out = [f"{titulo} ({len(itens)})", "-" * len(titulo)]
    for i in itens:
        verif = VERIF.get(i.get("verificacao"), "")
        meta = " · ".join(x for x in (i.get("veiculo"), data_curta(i.get("data") or ""), verif) if x)
        out.append(f'* {i.get("titulo")}\n  {meta}\n  {i.get("url")}\n  {rotulo_id}: {i.get("id")}')
    return "\n".join(out) + "\n"


def montar(nov, pendentes, ultimos, acao_url, teste):
    pub, pn = nov.get("publicados", []), nov.get("pendentes_novos", [])
    antigos = [p for p in pendentes if p["id"] not in {x["id"] for x in pn}]
    falhas = nov.get("falhas", [])
    intro = ("Envio de teste da clipagem diária." if teste else
             "A busca diária encontrou novas menções ao seu nome na imprensa.")
    instr = (f'Para publicar um pendente ou retirar algo do site, abra <a href="{e(acao_url)}" style="color:{COR}">Na mídia (busca diária)</a> '
             f'no GitHub, clique em <b>Run workflow</b> e informe os ids no campo correspondente. '
             f'Para corrigir o tipo ao publicar, use id:tipo (artigo, entrevista, citacao ou institucional).')
    corpo = [
        f'<div style="font-family:Georgia,serif;max-width:640px;margin:0 auto;color:#222">',
        f'<p style="font-size:13px;color:{OURO};letter-spacing:.06em;text-transform:uppercase;margin:0">Na mídia · clipagem diária</p>',
        f'<p style="font-size:15px;line-height:1.55">{e(intro)}</p>',
        bloco_html("Entrou no site", pub, "Para retirar"),
        bloco_html("Para revisar (novos)", pn, "Para publicar"),
        bloco_html("Ainda aguardando revisão", antigos, "Para publicar"),
    ]
    if teste and not (pub or pn or antigos):
        corpo.append(bloco_html("Últimas publicações no site", ultimos, "Para retirar"))
    if falhas:
        corpo.append(f'<p style="font-size:12px;color:#a33">Consultas que falharam nesta rodada: {e("; ".join(falhas))}</p>')
    corpo.append(f'<p style="font-size:13px;line-height:1.55;color:#444;margin-top:22px">{instr}</p>')
    corpo.append(f'<p style="font-size:13px"><a href="{SITE}" style="color:{COR}">Abrir a página Na mídia</a></p></div>')

    txt = [intro, "", bloco_texto("Entrou no site", pub, "Para retirar"), bloco_texto("Para revisar (novos)", pn, "Para publicar"),
           bloco_texto("Ainda aguardando revisão", antigos, "Para publicar")]
    if teste and not (pub or pn or antigos):
        txt.append(bloco_texto("Últimas publicações no site", ultimos, "Para retirar"))
    if falhas:
        txt.append("Consultas que falharam: " + "; ".join(falhas))
    txt.append(f"Para publicar ou retirar, rode o fluxo Na mídia (busca diária) no GitHub ({acao_url}) informando os ids.")
    txt.append(f"Página: {SITE}")
    return "".join(corpo), "\n".join(t for t in txt if t is not None)


def assunto(nov, pendentes_total, teste):
    p, n = len(nov.get("publicados", [])), len(nov.get("pendentes_novos", []))
    hoje = datetime.now(BRASILIA).strftime("%d/%m")
    partes = []
    if p:
        partes.append(f"{p} no site")
    if n:
        partes.append(f"{n} para revisar")
    if not partes:
        partes.append(f"{pendentes_total} aguardando revisão" if pendentes_total else "sem novidades")
    return f"{'[teste] ' if teste else ''}Na mídia · {', '.join(partes)} · {hoje}"


def enviar(msgs, host, porta, usuario, senha):
    ctx = ssl.create_default_context()
    if porta == 465:
        servidor = smtplib.SMTP_SSL(host, porta, context=ctx, timeout=60)
    else:
        servidor = smtplib.SMTP(host, porta, timeout=60)
        servidor.starttls(context=ctx)
    with servidor:
        servidor.login(usuario, senha)
        for m in msgs:
            servidor.send_message(m)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--novidades", required=True)
    ap.add_argument("--teste", action="store_true")
    ap.add_argument("--prever", metavar="ARQ.html")
    args = ap.parse_args()

    try:
        rodada = json.loads(Path(args.novidades).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        rodada = {"falhas": ["a busca não gerou o resumo da rodada"]}
    doc = ler_midia()
    itens = doc.get("itens", [])
    a_avisar = [i for i in itens if i.get("aviso_pendente") and i.get("status") in ("publicado", "pendente")]
    nov = {
        "publicados": [i for i in a_avisar if i["status"] == "publicado"],
        "pendentes_novos": [i for i in a_avisar if i["status"] == "pendente"],
        "falhas": rodada.get("falhas", []),
    }
    pendentes = [i for i in itens if i.get("status") == "pendente"]
    ultimos = [i for i in itens if i.get("status") == "publicado"][:5]
    repo = os.environ.get("GITHUB_REPOSITORY", "EduardoAraujoOx/site-eduardo")
    corpo_html, corpo_txt = montar(nov, pendentes, ultimos, ACAO.format(repo=repo), args.teste)

    if args.prever:
        Path(args.prever).write_text(corpo_html, encoding="utf-8")
        print(f"HTML gravado em {args.prever}")
        return

    novidade = nov.get("publicados") or nov.get("pendentes_novos")
    if not (novidade or args.teste):
        print("sem menções novas nesta rodada: nada a enviar")
        return

    usuario, senha = os.environ.get("SMTP_USUARIO", "").strip(), os.environ.get("SMTP_SENHA", "")
    remetente = os.environ.get("SMTP_REMETENTE", "").strip() or usuario
    lista = destinatarios(os.environ.get("MIDIA_DESTINATARIOS", "")) or destinatarios(remetente)
    if not (usuario and senha and lista):
        print("envio desativado: faltam SMTP_USUARIO, SMTP_SENHA ou destinatários (nada foi enviado)")
        return

    host = os.environ.get("SMTP_HOST", "").strip() or "smtp.gmail.com"
    try:
        porta = int(os.environ.get("SMTP_PORTA", "").strip() or 587)
    except ValueError:
        porta = 587
    nome = os.environ.get("SMTP_NOME", "").strip()[:80] or "Site Eduardo Reis Araújo · Na mídia"
    msgs = []
    for dest in lista:
        m = EmailMessage()
        m["Subject"] = assunto(nov, len(pendentes), args.teste)
        m["From"] = formataddr((nome, remetente))
        m["To"] = dest
        m["Date"] = formatdate(localtime=False)
        m["Message-ID"] = make_msgid(domain=remetente.split("@")[-1])
        m.set_content(corpo_txt)
        m.add_alternative(corpo_html, subtype="html")
        msgs.append(m)
    enviar(msgs, host, porta, usuario, senha)
    print(f"e-mail enviado para {len(msgs)} destinatário(s)")
    if a_avisar:
        for i in a_avisar:
            i.pop("aviso_pendente", None)
        gravar_midia(doc)


if __name__ == "__main__":
    main()
