"""Revisão manual da clipagem: publica, retira ou descarta itens de data/midia.json pelo id.

Os ids aparecem no e-mail diário. Separe vários por vírgula ou espaço. Para corrigir o tipo ao
publicar, use id:tipo (artigo, entrevista, citacao ou institucional).

Uso:
  python3 -I scripts/midia/revisar.py --publicar "a1b2c3d4e5f6 0f9e8d7c6b5a:entrevista"
  python3 -I scripts/midia/revisar.py --retirar a1b2c3d4e5f6      # sai do site e não volta na busca
  python3 -I scripts/midia/revisar.py --descartar a1b2c3d4e5f6    # pendente que não é sobre o autor
  python3 -I scripts/midia/revisar.py --listar                    # mostra os pendentes
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import TIPOS, gravar_midia, ler_midia  # noqa: E402


def ids(bruto):
    return [x for x in re.split(r"[,;\s]+", bruto or "") if x]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--publicar", default="")
    ap.add_argument("--retirar", default="")
    ap.add_argument("--descartar", default="")
    ap.add_argument("--listar", action="store_true")
    args = ap.parse_args()

    doc = ler_midia()
    por_id = {i["id"]: i for i in doc.get("itens", [])}

    if args.listar:
        for i in doc.get("itens", []):
            if i.get("status") == "pendente":
                print(f'{i["id"]}  {i["data"]}  {i["veiculo"]}  {i["titulo"]}')
        return

    mudou, erros = False, []
    for acao, status in (("publicar", "publicado"), ("retirar", "descartado"), ("descartar", "descartado")):
        for token in ids(getattr(args, acao)):
            ident, _, tipo = token.partition(":")
            item = por_id.get(ident.strip().lower())
            if not item:
                erros.append(f"id não encontrado: {ident}")
                continue
            if tipo:
                if tipo not in TIPOS:
                    erros.append(f"tipo inválido em {token} (use {', '.join(TIPOS)})")
                    continue
                item["tipo"] = tipo
            item["status"] = status
            if status == "descartado":
                item.pop("aviso_pendente", None)
            mudou = True
            print(f"{acao}: {item['id']}  {item['titulo']}")

    if mudou:
        gravar_midia(doc)
    for e in erros:
        print("erro:", e, file=sys.stderr)
    if erros:
        sys.exit(1)


if __name__ == "__main__":
    main()
