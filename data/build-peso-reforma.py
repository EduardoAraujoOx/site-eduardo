#!/usr/bin/env python3
"""Peso da base da reforma na receita de cada município (ISS + cota-parte do ICMS / receita corrente).

Responde a uma pergunta de dimensão: quanto da receita corrente da prefeitura está
exposta à transição do ISS e do ICMS para o IBS. É um dado observado de 2025 (DCA),
sem hipótese do modelo. Não altera nenhum resultado de 2029-2033.

Numerador  : ISS + cota-parte do ICMS de 2025, brutos de deduções do Fundeb (mesma base
             da receita de referência do art. 115 da LC 227/2026), de painel-municipios/<UF>.json
             (historico_por_ano["2025"]).
Denominador: receita corrente bruta de 2025 da DCA, Anexo I-C, conta 1.0.0.0.00.0.0
             (data/rcl-municipios.json, campo receita_corrente_dca). Na falta da DCA,
             usa a receita corrente do RREO Anexo 03 (6º bimestre, 12 meses) e marca a fonte.
Qualidade  : "ok" (sem ressalva), "ressalva" (alerta de dados, série curta ou valor aproximado
             ou suspeito) e ausente quando o peso passa de 100% (indício de erro de lançamento)
             ou falta algum dos dois valores.
Saída      : data/peso-reforma.json  (lido pelo portal)
"""
import glob, json, os, statistics

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
def abrir(p): return json.load(open(os.path.join(RAIZ, p), encoding='utf-8'))

rcl = abrir('data/rcl-municipios.json')['municipios']
alertas = abrir('data/alertas-dados.json')['municipios']

PORTES = [('ate10', 'com até 10 mil habitantes', 0, 10_000), ('10a50', 'de 10 mil a 50 mil habitantes', 10_000, 50_000),
          ('50a200', 'de 50 mil a 200 mil habitantes', 50_000, 200_000), ('mais200', 'com mais de 200 mil habitantes', 200_000, float('inf'))]
def porte(pop):
    for k, _, lo, hi in PORTES:
        if lo <= pop < hi: return k
    return None

mun, grupos = {}, {}
for f in sorted(glob.glob(os.path.join(RAIZ, 'data/painel-municipios/[A-Z][A-Z].json'))):
    uf = os.path.basename(f)[:2]
    for cod, m in json.load(open(f, encoding='utf-8'))['municipios'].items():
        h = (m.get('historico_por_ano') or {}).get('2025') or {}
        iss, cota = h.get('iss_reais_2025'), h.get('cota_parte_reais_2025')
        r = rcl.get(cod) or {}
        if r.get('receita_corrente_dca'): rc, fonte = r['receita_corrente_dca'], 'dca'
        elif r.get('receitas_correntes'): rc, fonte = r['receitas_correntes'], 'rreo'
        else: rc, fonte = None, None
        if iss is None or cota is None or not rc or rc <= 0: continue
        peso = (iss + cota) / rc
        if peso > 1: continue                      # mais que 100% da receita corrente: indício de erro de lançamento
        ressalva = bool(alertas.get(cod)) or m.get('neutro_aproximado') or m.get('neutro_suspeito') or (m.get('cobertura_anos') or 0) < 5
        mun[cod] = {'s': round(peso, 5), 'i': round(iss / rc, 5), 'c': round(cota / rc, 5),
                    'rc': round(rc), 'f': fonte, 'q': 'ressalva' if ressalva else 'ok', 'uf': uf}
        if not ressalva:
            pk = porte(m.get('pop_media') or 0)
            for g in ('BR', uf, 'porte:' + str(pk), uf + ':' + str(pk)):
                grupos.setdefault(g, []).append(peso)

def resumo(v):
    v = sorted(v); n = len(v); q = lambda p: v[min(n - 1, int(p * (n - 1) + .5))]
    return {'n': n, 'p10': round(q(.10), 4), 'p25': round(q(.25), 4), 'mediana': round(statistics.median(v), 4), 'p75': round(q(.75), 4), 'p90': round(q(.90), 4)}

meta = {
    'descricao': 'Peso do ISS e da cota-parte do ICMS na receita corrente municipal, 2025. Dado observado (DCA/Siconfi); não depende das hipóteses do modelo.',
    'formula': 'peso = (ISS + cota-parte do ICMS) de 2025 / receita corrente bruta de 2025',
    'numerador': 'ISS (descontadas as outras deduções da receita) e cota-parte do ICMS de 2025, base da receita de referência do art. 115 da LC 227/2026 (painel-municipios, historico_por_ano 2025)',
    'denominador': 'Receitas correntes da DCA 2025, Anexo I-C, conta 1.0.0.0.00.0.0, receitas brutas realizadas; na falta, RREO Anexo 03 (12 meses até o 6º bimestre) com f="rreo"',
    'regras': 'Fica de fora quem não tem ISS, cota-parte ou receita corrente, e quem passa de 100% (erro provável de lançamento). q="ressalva" quando há alerta de dados, valor aproximado ou suspeito, ou menos de 5 anos de série; as ressalvas não entram nas medianas.',
    'portes': {k: n for k, n, _, _ in PORTES},
    'municipios_com_indicador': len(mun),
    'medianas': {g: resumo(v) for g, v in sorted(grupos.items()) if len(v) >= 5},
}
saida = os.path.join(RAIZ, 'data/peso-reforma.json')
json.dump({'_meta': meta, 'municipios': mun}, open(saida, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('municípios com indicador:', len(mun), '| BR:', meta['medianas']['BR'])
