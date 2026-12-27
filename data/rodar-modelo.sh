#!/usr/bin/env bash
# Reexecuta, na ordem de dependência, a cadeia que gera os JSON do painel e dos
# estudos a partir de data/reforma-tributaria.json. Rodar sempre depois de uma
# coleta DCA ou de qualquer mudança de método (inclusive o ajuste dos fundos do
# art. 115, I, "b": data/fundos-art115-b.json).
#
# Uso (a partir de qualquer pasta):  bash data/rodar-modelo.sh [etapa]
#   etapa = modelo (padrao) | planilhas | artigo-pr | tudo
set -euo pipefail
cd "$(dirname "$0")/.."
run() { echo "→ $*"; python3 "data/$1" "${@:2}" > /dev/null; }

etapa="${1:-modelo}"

# Entradas que NÃO rodam aqui (dependem de dados externos ao repositório; rodar à parte quando mudarem):
#   data/collect-renda-uf-censo-pnadc.py  -> data/renda-uf-censo-pnadc.json (SIDRA)
#   data/pof2425/estima-phi-destino-robusto-pof2425.py -> data/phi-dest-robusto.json (φ de destino robusto, POF 2024-25, base monetária; precisa dos microdados
#                                  da POF em POF_WORK, ver data/pof2425/README.md; a versão com a POF 2017-18 está em data/phi-dest-robusto-pof1718.json)
#   data/pof2425/checagem-significancia-pof2425.py -> data/pof2425-checagem-significancia.json (erro amostral e z por UF; rodar depois da cadeia)
#   data/build-populacao-sidra.py         -> data/populacao-{municipios,uf}-media-2019-2026.json (população de 2019 a 2026, API SIDRA; teto do Seguro-Receita)
#   data/sensibilidade-nowcast-2026.py    -> data/sensibilidade-nowcast-2026.json (nowcast de 2026 do histórico; precisa de data/rreo-icms-mensal.json)
# O tratamento de 2026 no coeficiente histórico está em data/parametros-cpt-2026.json (variável CPT_2026 sobrepõe).
modelo() {
  run aplica-correcoes-dca.py          # correções documentadas (correcoes-dca.json) e trava contra município que distorce a UF
  run build-fundos-art115-b.py
  run build-coeficientes-uf.py
  run build-coeficientes-municipios.py
  run build-phi-dest-pof-censo.py
  run build-ibs-projecao-nacional.py
  run build-aliquota-base-referencia.py
  run build-ibs-projecao-longo-prazo.py
  run build-aliquota-referencia-esferas.py
  run build-rateio-destino-municipios.py
  run build-seguro-receita-repasses.py
  run build-seguro-receita-repasses-longo-prazo.py
  run build-resultados-consolidados.py
  run build-painel-estados.py
  run build-faixa-phi-dest.py          # confere contra painel-estados e resultados-consolidados
  run build-painel-municipios.py
  run build-alertas-dados.py            # alertas de dados da DCA exibidos na ficha (não altera o cálculo); antes do longo prazo, que os lê na classe de qualidade
  run build-painel-municipios-longo-prazo.py   # trajetória 2029-2097 por município; confere contra painel-municipios e contra o agregado por UF
  run build-resumo-fichas.py            # abertura da ficha do portal: trajetória condensada, qualidade da base e municípios semelhantes (não altera o cálculo)
  run build-peso-reforma.py             # peso do ISS + cota-parte na receita corrente (dado observado de 2025; depende de rcl-municipios.json e alertas-dados.json)
  run build-painel-seguro-receita.py   # aba Seguro-Receita do painel
  run build-sensibilidade-painel.py     # aba Sensibilidade do painel
  run build-memoria-calculo.py
  run build-carga-implicita-uf.py
  run build-simulacao-aliquota-es.py
  run build-simulacao-aliquota-es-longo-prazo.py
}

planilhas() {
  run build-ibs-projecao-nacional-xlsx.py
  run build-seguro-receita-planilha.py
  run build-nota-tecnica-pdf.py
}

artigo_pr() {
  run reproject-pr-audited.py
  run build-pr-final-audited.py
  run build-pr-full-audit-sensitivity.py
  run build-tabela-cenarios-pr.py
  run build-tabelas-artigo-pr.py
  run build-tabela-unica-pr.py
  run build-tabela-uf.py
  # build-tabela-validacao-externa-pr.py depende de documento externo nao publico e foi retirado do fluxo publico.
}

case "$etapa" in
  modelo) modelo ;;
  planilhas) planilhas ;;
  artigo-pr) artigo_pr ;;
  tudo) modelo; planilhas; artigo_pr ;;
  *) echo "etapa invalida: $etapa"; exit 1 ;;
esac
