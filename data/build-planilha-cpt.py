#!/usr/bin/env python3
"""
Gera a pasta de trabalho em Excel com a base de dados e a memória de cálculo do coeficiente de participação de transição (CPT)
no IBS (LC 227/2026), por UF e por município, com fórmulas vivas. Lê data/reforma-tributaria.json, data/coeficientes-uf.json,
data/coeficientes-municipios.json e data/sensibilidade-nowcast-2026.json, e repete o que build-coeficientes-uf.py e
build-coeficientes-municipios.py calculam (cpt2026.py para 2026).

Uso (a partir da raiz do repositório):
  python3 data/build-planilha-cpt.py
O arquivo gerado não traz os resultados guardados em cache: o Excel recalcula ao abrir. Para guardá-los (visualizadores e celular),
recalcule uma vez no LibreOffice: soffice --headless --calc --convert-to xlsx --outdir <pasta> <arquivo>.
Dependência: openpyxl. Roteiro completo de atualização em data/entrega-cpt/README.md.
"""
import json, sys
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L

HERE = Path(__file__).resolve().parent
REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent          # raiz do repositório (pasta data/ dentro dela)
OUT = sys.argv[2] if len(sys.argv) > 2 else str(HERE / "entrega-cpt" / "CPT_IBS_base_e_memoria_de_calculo_sem_cache.xlsx")
raw = json.load(open(REPO/'data/reforma-tributaria.json', encoding='utf-8'))
pubuf = json.load(open(REPO/'data/coeficientes-uf.json', encoding='utf-8'))
pubmu = json.load(open(REPO/'data/coeficientes-municipios.json', encoding='utf-8'))
mu_uf = json.load(open(REPO/'data/sensibilidade-nowcast-2026.json', encoding='utf-8'))['mu_uf']
ANOS = [2019,2020,2021,2022,2023,2024,2025]
UFS = sorted(raw['dca_icms_por_uf']['2025'].keys())
aj = raw.get('ajuste_fundos_art115b', {})

# ---------- estilos ----------
AZUL = Font(name='Calibri', size=10, color='1F4E9E')          # entrada (dado)
PRETO = Font(name='Calibri', size=10, color='000000')          # fórmula
NEG = Font(name='Calibri', size=10, bold=True)
HDR_FONT = Font(name='Calibri', size=10, bold=True, color='FFFFFF')
HDR_FILL = PatternFill('solid', fgColor='1F3A5F')
SUB_FILL = PatternFill('solid', fgColor='DCE6F1')
IN_FILL = PatternFill('solid', fgColor='F4F8FD')
KEY_FILL = PatternFill('solid', fgColor='FFF2CC')
TITLE = Font(name='Calibri', size=14, bold=True, color='1F3A5F')
NOTE = Font(name='Calibri', size=9, italic=True, color='595959')
thin = Side(style='thin', color='BFBFBF')
WRAP = Alignment(wrap_text=True, vertical='top')
CENTER = Alignment(horizontal='center', vertical='center', wrap_text=True)
F_RS = '#,##0;[Red]-#,##0'
F_PCT = '0.0000%'
F_PCT6 = '0.000000%'
F_DEF = '0.000000'

wb = Workbook()

def header(ws, row, labels, widths=None, height=42):
    for i, t in enumerate(labels, 1):
        c = ws.cell(row=row, column=i, value=t)
        c.font = HDR_FONT; c.fill = HDR_FILL; c.alignment = CENTER
        c.border = Border(bottom=thin)
    ws.row_dimensions[row].height = height
    if widths:
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[L(i)].width = w

def put(ws, ref, v, font=PRETO, fmt=None, fill=None, al=None):
    c = ws[ref]; c.value = v; c.font = font
    if fmt: c.number_format = fmt
    if fill: c.fill = fill
    if al: c.alignment = al
    return c

# =====================================================================
# 1. LEIA-ME
# =====================================================================
ws = wb.active; ws.title = 'Leia-me'
ws.sheet_view.showGridLines = False
ws.column_dimensions['A'].width = 3; ws.column_dimensions['B'].width = 120
txt = [
 ('T', 'Coeficiente de Participação de Transição (CPT) no IBS: base de dados e memória de cálculo'),
 ('N', 'Estados e municípios do Brasil, LC 227/2026 (arts. 114, 115 e 129). Planilha de transferência de conhecimento: reproduz, com fórmulas visíveis, o cálculo publicado no repositório EduardoAraujoOx/site-eduardo (pasta data/).'),
 ('H', 'O que o coeficiente mede'),
 ('P', 'O CPT de cada ente é a sua receita média de referência, deflacionada para valores de 2025 e medida de 2019 a 2026, dividida pela receita nacional de referência de 2025. A receita de referência do Estado é o ICMS líquido de outras deduções e da cota-parte municipal, somado ao FECOP e aos fundos estaduais do art. 115, I, "b". A do conjunto dos municípios de cada Estado é o ISS mais a cota-parte do ICMS. O Distrito Federal é ente único: entram ICMS, FECOP e ISS integrais, sem dedução de cota-parte. Os coeficientes de todos os entes somam 100%.'),
 ('H', 'Cálculo, passo a passo'),
 ('P', '1) Agregado nacional (aba Nacional): TotalBR(t) = ICMS Brasil − outras deduções do ICMS + ISS Brasil + FECOP (incluído o ajuste dos fundos do art. 115, I, "b"). Deflator(t) = TotalBR(2025) / TotalBR(t). Ou seja, o deflator é a variação nominal do próprio agregado ICMS + ISS, e não um índice de preços.'),
 ('P', '2) Cota-parte municipal do ICMS (aba UF_Ano): usa-se o valor que o Estado declara ter repassado. A declaração é descartada, e vale 25% do ICMS bruto, quando a razão entre o declarado e a soma que os próprios municípios informam estiver fora do intervalo de 0,5 a 1,5, o que indica erro de lançamento (exemplo: AM em 2023). Quando o Estado não declara, também valem os 25%.'),
 ('P', '3) Receita do Estado e dos municípios por UF e ano (aba UF_Ano): Estado = ICMS − outras deduções − cota-parte + FECOP. Municípios = ISS + cota-parte. Cada valor é multiplicado pelo deflator do ano.'),
 ('P', '4) Estimativa de 2026 (aba Estimativa_2026): o DCA de 2026 só fecha em 2027, mas a lei pede a média de 2019 a 2026. Em 2026, o ICMS de cada UF (do Estado e a cota-parte) é igual ao de 2025 multiplicado por exp(mu), em que mu é o nowcast do RREO de janeiro a agosto. O ISS de 2026 repete o de 2025. Em seguida, um fator único r renormaliza tudo para que a soma nacional continue igual à de 2025. A coluna de mu é um dado de entrada. Toda a mecânica depois dela é fórmula.'),
 ('P', '5) Resultado por UF (aba Resultado_UF): média = (soma de 2019 a 2025 + estimativa de 2026) / 8. Coeficiente = média / TotalBR(2025). Há também o coeficiente com a média só dos sete anos observados.'),
 ('P', '6) Resultado por município (aba Municipios): a cota-parte de cada município é a sua cota informada no DCA, reescalada para que a soma da UF feche no valor-alvo do passo 2. A receita média usa o mesmo deflator e divide sempre por 8, e ano sem declaração conta como zero. O termo de 2026 de cada município é um dado de entrada: ele vem do RREO municipal (Anexo 03), que redistribui o total estimado da UF entre os seus municípios. Município sem o Anexo 03 mantém sua posição relativa de 2025.'),
 ('H', 'Como ler as abas'),
 ('P', 'Nacional: agregado e deflator. UF_Ano: dados brutos do DCA por UF e ano (27 UFs × 7 anos) e os passos 2 e 3. Estimativa_2026: passo 4. Resultado_UF: passo 5. Municipios: passo 6, com uma linha por município (5.569, sem o DF). Conferencia: comparação com os números publicados no repositório e a checagem de que a soma fecha em 100%.'),
 ('P', 'Convenção de cores: texto azul com fundo claro é dado de entrada (vindo do repositório). Texto preto é fórmula. Para atualizar, substitua os dados azuis e as fórmulas recalculam.'),
 ('H', 'Fontes'),
 ('P', 'DCA, Anexo I-C (Tesouro Nacional, SICONFI), 2019 a 2025, para ICMS, ISS, cota-parte, FECOP e outras deduções. RREO, Anexo 03, jan-ago/2026, para o nowcast de 2026. A origem exata de cada série e os scripts de coleta estão em data/ no repositório (collect-dca-*.py, collect-rreo-*.py, build-coeficientes-uf.py, build-coeficientes-municipios.py, cpt2026.py).'),
 ('H', 'Cuidados na interpretação'),
 ('P', '2026 é estimativa, não dado observado. O coeficiente final depende do DCA de 2026, disponível apenas em 2027. A coluna "média 2019-2025" mostra o resultado sem o ano estimado. Mato Grosso segue com divergência conhecida entre DCA e RREO, ainda não investigada (data/reconciliacao-dca-rreo.json). Cobertura municipal no DCA é de cerca de 93% a 99% dos municípios por ano. Valores em R$ nominais, convertidos para R$ de 2025 pelo deflator.'),
 ('H', 'Atualização'),
 ('P', 'Quando sair o DCA de 2026: acrescente as linhas de 2026 em UF_Ano e na aba Nacional, substitua a estimativa de 2026 pelo dado observado e passe a dividir por 8 sem o termo estimado. Para repetir a extração automática, rode os scripts da pasta data/ do repositório e regenere esta pasta de trabalho.'),
]
r = 2
for kind, t in txt:
    c = ws.cell(row=r, column=2, value=t)
    if kind == 'T': c.font = TITLE; ws.row_dimensions[r].height = 24
    elif kind == 'N': c.font = NOTE; c.alignment = WRAP; ws.row_dimensions[r].height = 30
    elif kind == 'H':
        c.font = Font(name='Calibri', size=11, bold=True, color='1F3A5F'); r += 0
        ws.row_dimensions[r].height = 22
    else:
        c.font = Font(name='Calibri', size=10); c.alignment = WRAP
        ws.row_dimensions[r].height = max(30, 15 * (len(t) // 135 + 1))
    r += 1

# =====================================================================
# 2. PARAMETROS
# =====================================================================
wp = wb.create_sheet('Parametros')
put(wp, 'A1', 'Parâmetros do cálculo', TITLE)
header(wp, 3, ['Parâmetro', 'Valor', 'Observação'], [44, 22, 90], 24)
params = [
 ('Ano-base (R$ constantes de)', 2025, AZUL, None, 'Ano de referência do deflator e do denominador nacional.'),
 ('Anos observados no DCA', 7, AZUL, None, '2019 a 2025.'),
 ('Anos da média (com 2026)', '=B5+1', PRETO, None, 'A lei pede a média de 2019 a 2026.'),
 ('Razão mínima declarado/soma municipal', 0.5, AZUL, '0.00', 'Abaixo disso, a transferência declarada pelo Estado é descartada.'),
 ('Razão máxima declarado/soma municipal', 1.5, AZUL, '0.00', 'Acima disso, a transferência declarada pelo Estado é descartada.'),
 ('Cota-parte teórica (% do ICMS bruto)', 0.25, AZUL, '0%', 'Usada quando não há declaração válida (CF, art. 158, IV, a).'),
 ('Fator r (renormalização de 2026)', '=Estimativa_2026!B34', PRETO, '0.000000', 'Calculado na aba Estimativa_2026.'),
 ('TotalBR do ano-base (R$)', '=Nacional!G11', PRETO, F_RS, 'Denominador de todos os coeficientes.'),
 ('Tratamento adotado para 2026', 'rreo', AZUL, None, 'Valores possíveis no repositório: omitir, repetir, nowcast, rreo.'),
]
for i, (a, b, f, fmt, o) in enumerate(params, 4):
    put(wp, f'A{i}', a); put(wp, f'B{i}', b, f, fmt, IN_FILL if f is AZUL else None); put(wp, f'C{i}', o, NOTE)
N_ANOS = 'Parametros!$B$6'; RMIN = 'Parametros!$B$7'; RMAX = 'Parametros!$B$8'; ALIQ = 'Parametros!$B$9'
TOTAL25 = 'Parametros!$B$11'

# =====================================================================
# 3. NACIONAL
# =====================================================================
wn = wb.create_sheet('Nacional')
put(wn, 'A1', 'Agregado nacional de referência e deflator', TITLE)
put(wn, 'A2', 'TotalBR(t) = ICMS − outras deduções + ISS + FECOP (com ajuste art. 115, I, "b"). Deflator(t) = TotalBR(2025) / TotalBR(t). R$ nominais.', NOTE)
header(wn, 4, ['Ano', 'ICMS Brasil (DCA)', 'Outras deduções do ICMS (Σ UFs)', 'ISS Brasil (DCA)', 'FECOP Brasil (DCA)',
               'Ajuste fundos art. 115, I, "b"', 'TotalBR', 'Deflator (2025 = 1)'], [10, 22, 22, 22, 22, 22, 22, 16])
for i, a in enumerate(ANOS):
    r = 5 + i
    put(wn, f'A{r}', a, NEG)
    put(wn, f'B{r}', raw['dca_icms_br'].get(str(a)), AZUL, F_RS, IN_FILL)
    put(wn, f'C{r}', f'=SUMIFS(UF_Ano!$D$5:$D$193,UF_Ano!$B$5:$B$193,A{r})', PRETO, F_RS)
    put(wn, f'D{r}', raw['dca_iss_br'].get(str(a)), AZUL, F_RS, IN_FILL)
    put(wn, f'E{r}', raw['dca_fecop_br'].get(str(a)), AZUL, F_RS, IN_FILL)
    put(wn, f'F{r}', (aj.get('fecop_br') or {}).get(str(a), 0), AZUL, F_RS, IN_FILL)
    put(wn, f'G{r}', f'=B{r}-C{r}+D{r}+E{r}+F{r}', PRETO, F_RS)
    put(wn, f'H{r}', f'=$G$11/G{r}', PRETO, F_DEF)
wn.freeze_panes = 'B5'

# =====================================================================
# 4. UF_ANO
# =====================================================================
wu = wb.create_sheet('UF_Ano')
put(wu, 'A1', 'Dados do DCA por UF e ano, e cálculo da receita de referência (R$ nominais, depois deflacionados)', TITLE)
put(wu, 'A2', 'Colunas C a I: dados de entrada (azul). Colunas J a V: fórmulas. Estado = ICMS − outras deduções − cota-parte + FECOP; Municípios = ISS + cota-parte; no DF, tudo é do ente único.', NOTE)
cols = ['UF', 'Ano', 'ICMS bruto (DCA)', 'Outras deduções do ICMS', 'FECOP (DCA)', 'Ajuste fundos art. 115, I, "b"', 'ISS dos municípios da UF',
        'Transferência declarada pelo Estado (cota-parte)', 'Cota-parte declarada pelos municípios (soma)', 'Razão declarado / soma municipal',
        'Situação da declaração', 'Cota-parte alvo', 'Fator de ajuste da cota-parte (alvo / soma municipal)', 'ICMS líquido de outras deduções',
        'Estado (nominal)', 'Municípios (nominal; no DF, ISS)', 'Total (nominal)', 'Deflator', 'Estado deflacionado', 'Municípios deflacionado', 'Total deflacionado', 'Chave']
header(wu, 4, cols, [6, 7, 18, 16, 16, 16, 18, 20, 20, 12, 22, 18, 16, 18, 18, 18, 18, 11, 18, 18, 18, 10], 66)
r = 5
for uf in UFS:
    for a in ANOS:
        s = str(a)
        g = lambda k: (raw.get(k, {}).get(s) or {}).get(uf)
        put(wu, f'A{r}', uf, NEG); put(wu, f'B{r}', a, NEG)
        vals = [g('dca_icms_por_uf'), g('dca_icms_outras_deducoes_por_uf'), g('dca_fecop_por_uf'),
                ((aj.get('fecop_por_uf') or {}).get(s) or {}).get(uf), g('dca_iss_por_uf'), g('dca_transf_munis_por_uf'), g('dca_cota_icms_por_uf')]
        for j, v in enumerate(vals):
            c = wu.cell(row=r, column=3 + j, value=v); c.font = AZUL; c.number_format = F_RS; c.fill = IN_FILL
        put(wu, f'J{r}', f'=IF(AND(ISNUMBER(H{r}),I{r}>0),H{r}/I{r},"")', PRETO, '0.000')
        put(wu, f'K{r}', f'=IF(A{r}="DF","DF: ente único",IF(NOT(ISNUMBER(H{r})),"sem declaração: 25%",IF(I{r}<=0,"aceita",IF(AND(J{r}>={RMIN},J{r}<={RMAX}),"aceita","descartada: 25%"))))')
        put(wu, f'L{r}', f'=IF(A{r}="DF",0,IF(K{r}="aceita",H{r},C{r}*{ALIQ}))', PRETO, F_RS)
        put(wu, f'M{r}', f'=IF(I{r}>0,L{r}/I{r},1)', PRETO, '0.0000')
        put(wu, f'N{r}', f'=C{r}-D{r}', PRETO, F_RS)
        put(wu, f'O{r}', f'=IF(A{r}="DF",N{r}+E{r}+F{r},N{r}-L{r}+E{r}+F{r})', PRETO, F_RS)
        put(wu, f'P{r}', f'=IF(A{r}="DF",G{r},G{r}+L{r})', PRETO, F_RS)
        put(wu, f'Q{r}', f'=O{r}+P{r}', PRETO, F_RS)
        put(wu, f'R{r}', f'=INDEX(Nacional!$H$5:$H$11,MATCH(B{r},Nacional!$A$5:$A$11,0))', PRETO, F_DEF)
        put(wu, f'S{r}', f'=O{r}*R{r}', PRETO, F_RS)
        put(wu, f'T{r}', f'=P{r}*R{r}', PRETO, F_RS)
        put(wu, f'U{r}', f'=Q{r}*R{r}', PRETO, F_RS)
        put(wu, f'V{r}', f'=A{r}&"|"&B{r}')
        r += 1
assert r - 1 == 193, r
wu.freeze_panes = 'C5'; wu.auto_filter.ref = 'A4:V193'

# =====================================================================
# 5. ESTIMATIVA_2026
# =====================================================================
we = wb.create_sheet('Estimativa_2026')
put(we, 'A1', 'Estimativa de 2026 por UF (R$ de 2025)', TITLE)
put(we, 'A2', 'ICMS de 2026 = ICMS de 2025 × exp(mu) × r; ISS de 2026 = ISS de 2025 × r. O mu vem do nowcast do RREO (jan-ago/2026 contra jan-ago/2025), arquivo sensibilidade-nowcast-2026.json. O fator r devolve a soma nacional ao nível de 2025.', NOTE)
header(we, 4, ['UF', 'mu (nowcast do ICMS)', 'ICMS-componente 2025 (líquido de outras deduções + FECOP)', 'ISS 2025', 'exp(mu)',
               'Total 2026 antes de renormalizar', 'Total 2025', 'Fator do ICMS (exp(mu) × r)', 'Fator do ISS (r)'], [8, 14, 26, 20, 11, 22, 22, 16, 14], 66)
for i, uf in enumerate(UFS):
    r = 5 + i
    put(we, f'A{r}', uf, NEG)
    put(we, f'B{r}', mu_uf.get(uf, 0.0), AZUL, '0.00000', IN_FILL)
    put(we, f'C{r}', f'=SUMIFS(UF_Ano!$N$5:$N$193,UF_Ano!$V$5:$V$193,A{r}&"|2025")+SUMIFS(UF_Ano!$E$5:$E$193,UF_Ano!$V$5:$V$193,A{r}&"|2025")+SUMIFS(UF_Ano!$F$5:$F$193,UF_Ano!$V$5:$V$193,A{r}&"|2025")', PRETO, F_RS)
    put(we, f'D{r}', f'=SUMIFS(UF_Ano!$G$5:$G$193,UF_Ano!$V$5:$V$193,A{r}&"|2025")', PRETO, F_RS)
    put(we, f'E{r}', f'=EXP(B{r})', PRETO, '0.00000')
    put(we, f'F{r}', f'=C{r}*E{r}+D{r}', PRETO, F_RS)
    put(we, f'G{r}', f'=C{r}+D{r}', PRETO, F_RS)
    put(we, f'H{r}', f'=E{r}*$B$34', PRETO, '0.000000')
    put(we, f'I{r}', '=$B$34', PRETO, '0.000000')
put(we, 'A33', 'Total', NEG); put(we, 'F33', '=SUM(F5:F31)', NEG, F_RS); put(we, 'G33', '=SUM(G5:G31)', NEG, F_RS)
put(we, 'A34', 'r', NEG); put(we, 'B34', '=G33/F33', NEG, '0.000000', KEY_FILL)
put(we, 'C34', 'r = Σ total 2025 / Σ total 2026 antes de renormalizar', NOTE)
we.freeze_panes = 'B5'

# =====================================================================
# 6. RESULTADO_UF
# =====================================================================
wr = wb.create_sheet('Resultado_UF')
put(wr, 'A1', 'Coeficiente de Participação de Transição por UF', TITLE)
put(wr, 'A2', 'Média 2019-2026 em R$ de 2025, dividida pelo TotalBR de 2025. Estado e conjunto dos municípios da UF. DF é ente único (coluna dos municípios não se aplica).', NOTE)
header(wr, 4, ['UF', 'Σ Estado 2019-2025 (defl.)', 'Σ Municípios 2019-2025 (defl.)', 'Estado 2026 (estimativa)', 'Municípios 2026 (estimativa)',
               'Receita média Estado', 'Receita média Municípios', 'Receita média total', 'Coeficiente Estado', 'Coeficiente Municípios',
               'Coeficiente total (média 2019-2026)', 'Coeficiente total (média 2019-2025)'], [8, 22, 22, 22, 22, 22, 22, 22, 14, 14, 18, 18], 54)
for i, uf in enumerate(UFS):
    r = 5 + i
    put(wr, f'A{r}', uf, NEG)
    put(wr, f'B{r}', f'=SUMIFS(UF_Ano!$S$5:$S$193,UF_Ano!$A$5:$A$193,A{r})', PRETO, F_RS)
    put(wr, f'C{r}', f'=SUMIFS(UF_Ano!$T$5:$T$193,UF_Ano!$A$5:$A$193,A{r})', PRETO, F_RS)
    ix = f'INDEX(Estimativa_2026!$H$5:$H$31,MATCH(A{r},Estimativa_2026!$A$5:$A$31,0))'
    ir = f'INDEX(Estimativa_2026!$I$5:$I$31,MATCH(A{r},Estimativa_2026!$A$5:$A$31,0))'
    cc = f'INDEX(Estimativa_2026!$C$5:$C$31,MATCH(A{r},Estimativa_2026!$A$5:$A$31,0))'
    iss = f'INDEX(Estimativa_2026!$D$5:$D$31,MATCH(A{r},Estimativa_2026!$A$5:$A$31,0))'
    cota25 = f'SUMIFS(UF_Ano!$L$5:$L$193,UF_Ano!$V$5:$V$193,A{r}&"|2025")'
    put(wr, f'D{r}', f'={ix}*({cc}-{cota25})', PRETO, F_RS)
    put(wr, f'E{r}', f'={ir}*{iss}+{ix}*{cota25}', PRETO, F_RS)
    put(wr, f'F{r}', f'=(B{r}+D{r})/{N_ANOS}', PRETO, F_RS)
    put(wr, f'G{r}', f'=(C{r}+E{r})/{N_ANOS}', PRETO, F_RS)
    put(wr, f'H{r}', f'=F{r}+G{r}', PRETO, F_RS)
    put(wr, f'I{r}', f'=F{r}/{TOTAL25}', PRETO, F_PCT)
    put(wr, f'J{r}', f'=IF(A{r}="DF","n/a",G{r}/{TOTAL25})', PRETO, F_PCT)
    put(wr, f'K{r}', f'=H{r}/{TOTAL25}', NEG, F_PCT, KEY_FILL)
    put(wr, f'L{r}', f'=(B{r}+C{r})/Parametros!$B$5/{TOTAL25}', PRETO, F_PCT)
put(wr, 'A32', 'Total', NEG)
for col in 'BCDEFGH': put(wr, f'{col}32', f'=SUM({col}5:{col}31)', NEG, F_RS)
for col in 'IJKL': put(wr, f'{col}32', f'=SUM({col}5:{col}31)', NEG, F_PCT)
wr.freeze_panes = 'B5'

# =====================================================================
# 7. MUNICIPIOS
# =====================================================================
dets = raw['dca_detalhes']
mun = {}
for a in ANOS:
    for cod, v in (dets.get(str(a)) or {}).items():
        if v.get('uf') in (None, '', 'DF'): continue
        m = mun.setdefault(cod, {'nome': v.get('ente'), 'uf': v['uf'], 'd': {}})
        m['d'][a] = (v.get('valor') or 0, v.get('cota_parte_icms') or 0)
cods = sorted(mun, key=lambda c: (mun[c]['uf'], mun[c]['nome'] or ''))
assert len(cods) == pubmu['n_municipios'], (len(cods), pubmu['n_municipios'])
wm = wb.create_sheet('Municipios')
put(wm, 'A1', 'Coeficiente de participação por município (5.569, sem o DF)', TITLE)
put(wm, 'A2', 'ISS e cota-parte do DCA (azul) → cota ajustada ao valor-alvo da UF → receita deflacionada → média de 8 anos (com 2026) → coeficiente. Célula vazia = município sem declaração naquele ano (vale zero).', NOTE)
put(wm, 'C3', 'Deflator →', NEG)
for j, a in enumerate(ANOS):
    put(wm, f'{L(4+j)}3', f'=INDEX(Nacional!$H$5:$H$11,MATCH({a},Nacional!$A$5:$A$11,0))', PRETO, F_DEF)
    put(wm, f'{L(4+j)}4', f'ISS {a}', NEG, None, SUB_FILL, CENTER)
    put(wm, f'{L(11+j)}4', f'Cota DCA {a}', NEG, None, SUB_FILL, CENTER)
    put(wm, f'{L(18+j)}4', f'Cota ajustada {a}', NEG, None, SUB_FILL, CENTER)
labels = ['IBGE', 'Município', 'UF'] + [f'ISS {a}' for a in ANOS] + [f'Cota-parte ICMS (DCA) {a}' for a in ANOS] + [f'Cota-parte ajustada {a}' for a in ANOS] + \
         ['Σ receita deflacionada 2019-2025', 'Anos com declaração', 'ISS 2026 (estimativa, R$ de 2025)', 'Cota-parte 2026 (estimativa, R$ de 2025)', 'Origem da estimativa de 2026',
          'Receita média de referência', 'Coeficiente (média 2019-2026)', 'Coeficiente (média 2019-2025)', 'Publicado no repositório (média 2019-2026)', 'Diferença (p.p.)']
header(wm, 5, labels, [9, 30, 5] + [13]*21 + [18, 9, 16, 16, 12, 18, 14, 14, 14, 11], 66)
for i, cod in enumerate(cods):
    r = 6 + i; m = mun[cod]
    put(wm, f'A{r}', int(cod), AZUL); put(wm, f'B{r}', m['nome'], AZUL); put(wm, f'C{r}', m['uf'], AZUL)
    for j, a in enumerate(ANOS):
        if a in m['d']:
            iss, cota = m['d'][a]
            c = wm.cell(row=r, column=4+j, value=iss); c.font = AZUL; c.number_format = F_RS
            c = wm.cell(row=r, column=11+j, value=cota); c.font = AZUL; c.number_format = F_RS
        wm.cell(row=r, column=18+j, value=f'={L(11+j)}{r}*INDEX(UF_Ano!$M$5:$M$193,MATCH($C{r}&"|{a}",UF_Ano!$V$5:$V$193,0))').number_format = F_RS
    put(wm, f'Y{r}', f'=SUMPRODUCT(D{r}:J{r}+R{r}:X{r},$D$3:$J$3)', PRETO, F_RS)
    put(wm, f'Z{r}', f'=COUNT(D{r}:J{r})', PRETO, '0')
    est = (pubmu['municipios'][cod].get('estimativa_2026') or {})
    put(wm, f'AA{r}', est.get('iss_reais_2025', 0), AZUL, F_RS)
    put(wm, f'AB{r}', est.get('cota_parte_reais_2025', 0), AZUL, F_RS)
    put(wm, f'AC{r}', est.get('origem', ''), AZUL)
    put(wm, f'AD{r}', f'=(Y{r}+AA{r}+AB{r})/{N_ANOS}', PRETO, F_RS)
    put(wm, f'AE{r}', f'=AD{r}/{TOTAL25}', NEG, F_PCT6)
    put(wm, f'AF{r}', f'=Y{r}/Parametros!$B$5/{TOTAL25}', PRETO, F_PCT6)
    put(wm, f'AG{r}', pubmu['municipios'][cod]['coeficiente_pct'] / 100, AZUL, F_PCT6)
    put(wm, f'AH{r}', f'=(AE{r}-AG{r})*100', PRETO, '0.0000000')
LAST = 5 + len(cods)
wm.freeze_panes = 'D6'; wm.auto_filter.ref = f'A5:AH{LAST}'

# =====================================================================
# 8. CONFERENCIA
# =====================================================================
wc = wb.create_sheet('Conferencia')
put(wc, 'A1', 'Conferência com os números publicados no repositório e fechamento em 100%', TITLE)
put(wc, 'A2', 'Valores publicados: data/coeficientes-uf.json e data/coeficientes-municipios.json (azul). Diferenças em pontos percentuais; devem ser praticamente zero.', NOTE)
header(wc, 4, ['UF', 'Estado: planilha', 'Estado: publicado', 'Dif. (p.p.)', 'Municípios: planilha (agregado da UF)', 'Municípios: publicado', 'Dif. (p.p.)',
               'Total: planilha', 'Total: publicado', 'Dif. (p.p.)', 'Σ coeficientes dos municípios individuais (aba Municipios)', 'Dif. vs. agregado da UF (p.p.)'],
       [8, 14, 14, 11, 18, 14, 11, 14, 14, 11, 22, 16], 66)
for i, uf in enumerate(UFS):
    r = 5 + i; p = pubuf['por_uf'][uf]
    put(wc, f'A{r}', uf, NEG)
    put(wc, f'B{r}', f'=Resultado_UF!I{r}', PRETO, F_PCT)
    put(wc, f'C{r}', p['coeficiente_estado_pct']/100, AZUL, F_PCT)
    put(wc, f'D{r}', f'=(B{r}-C{r})*100', PRETO, '0.0000000')
    if p['coeficiente_municipios_pct'] is None:
        put(wc, f'E{r}', 'n/a'); put(wc, f'F{r}', 'n/a'); put(wc, f'G{r}', 'n/a'); put(wc, f'K{r}', 'n/a'); put(wc, f'L{r}', 'n/a')
    else:
        put(wc, f'E{r}', f'=Resultado_UF!J{r}', PRETO, F_PCT)
        put(wc, f'F{r}', p['coeficiente_municipios_pct']/100, AZUL, F_PCT)
        put(wc, f'G{r}', f'=(E{r}-F{r})*100', PRETO, '0.0000000')
        put(wc, f'K{r}', f'=SUMIFS(Municipios!$AE$6:$AE${LAST},Municipios!$C$6:$C${LAST},A{r})', PRETO, F_PCT)
        put(wc, f'L{r}', f'=(K{r}-E{r})*100', PRETO, '0.0000000')
    put(wc, f'H{r}', f'=Resultado_UF!K{r}', NEG, F_PCT)
    put(wc, f'I{r}', p['coeficiente_total_pct']/100, AZUL, F_PCT)
    put(wc, f'J{r}', f'=(H{r}-I{r})*100', PRETO, '0.0000000')
put(wc, 'A33', 'Soma', NEG)
for col in 'BCEFHIK': put(wc, f'{col}33', f'=SUM({col}5:{col}31)', NEG, F_PCT)
put(wc, 'A35', 'Diferença absoluta máxima, UFs (p.p.)', NEG); put(wc, 'D35', '=MAX(MAX(D5:D31),-MIN(D5:D31),MAX(J5:J31),-MIN(J5:J31))', PRETO, '0.0000000')
put(wc, 'A36', 'Diferença absoluta máxima, municípios (p.p.)', NEG); put(wc, 'D36', f'=MAX(MAX(Municipios!AH6:AH{LAST}),-MIN(Municipios!AH6:AH{LAST}))', PRETO, '0.0000000')
put(wc, 'A37', 'Soma de todos os coeficientes totais das UFs (deve ser 100%)', NEG); put(wc, 'D37', '=H33', NEG, F_PCT)
wc.freeze_panes = 'B5'

wb.move_sheet('Resultado_UF', offset=-4)  # leva o resultado para perto do início
wb.save(OUT)
print('ok', OUT, len(cods))
