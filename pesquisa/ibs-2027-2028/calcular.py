"""Reprodução do cenário preliminar v5 e sensibilidade do IPM-IBS.
Python 3, apenas biblioteca padrão. Executar neste diretório.
Não substitui os cálculos oficiais; não altera data/painel-municipios.
"""
import csv, json, math
from pathlib import Path
from collections import defaultdict
D = Path(__file__).resolve().parent
p = json.loads((D/'parametros.json').read_text())
def load(name):
    with (D/name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))
def save(name, rows):
    with (D/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
u=load('insumos_ufs.csv')
m=load('insumos_municipios.csv')
pop={r['codigo']:int(r['populacao']) for r in load('populacao_es_2026.csv')}
assert len(pop)==78 and sum(pop.values())==4150692
assert len(u)==27 and len(m)==5569
assert len({r['codigo'] for r in m})==len(m)
g=defaultdict(list)
for r in m:
    g[r['uf']].append(r)
def norm(key):
    return sum(float(r[key]) for r in u)
F,E,M=p['consumo_familias'],p['compras_estaduais'],p['compras_municipais']
r=1-p['redutor_compras_hipotese']
be,bm=.5*F+r*E,.5*F+r*M
ae,am=be/(be+bm),bm/(be+bm)
te,tm=r*E/be,r*M/bm
# Indicadores opcionais: manter campos vazios até obter as fontes.
ind=load('indicadores_ipm_es.csv')
assert len(ind)==78 and {x['codigo'] for x in ind}==set(pop)
def componente(keys, fonte, teto=None):
    if not all(x.get(fonte) and all(x.get(k,'')!='' for k in keys) for x in ind): return None
    vals={x['codigo']:[float(x[k]) for k in keys] for x in ind}
    assert all(math.isfinite(v) and v>=0 and (teto is None or v<=teto) for a in vals.values() for v in a)
    a={k:sum(v)/len(v) for k,v in vals.items()}; s=sum(a.values()); assert s>0
    return {k:v/s for k,v in a.items()}
Q=componente(['iqe'],'fonte_iqe')
A=componente(['ods6','ods7','ods11','ods12','ods13','ods14','ods15'],'fonte_ods',100)
final_ipm={k:.8*pop[k]/sum(pop.values())+.05/78+.1*(Q[k] if Q else 1/78)+.05*(A[k] if A else 1/78) for k in pop}
assert math.isclose(sum(final_ipm.values()),1,abs_tol=1e-12)
out=[]; cap=[]
for row in u:
    uf=row['uf']; h=float(row['consumo'])
    e=float(row['compras_e'])/norm('compras_e')
    b=float(row['compras_m'])/norm('compras_m')
    pe=(1-te)*h+te*e; pm=(1-tm)*h+tm*b
    Euf,Muf=ae*pe,am*pm
    out.append(dict(codigo=uf,tipo='estado_df',uf=uf,coef_nacional=Euf+Muf if uf=='DF' else .75*Euf))
    if uf=='DF': continue
    t=tm*b/pm
    subtotal=0
    for i in g[uf]:
        dest=(1-t)*float(i['consumo'])+t*float(i['compras'])
        ipm=final_ipm[i['codigo']] if uf=='ES' else float(i['ipm_proxy'])
        final=Muf*dest+.25*Euf*ipm
        subtotal+=final
        out.append(dict(codigo=i['codigo'],tipo='municipio',uf=uf,coef_nacional=final))
        if uf=='ES':
            P=pop[i['codigo']]/sum(pop.values())
            partial=.80*P+.05/78
            rec=dict(codigo=i['codigo'],municipio=i['nome'],destino_intra_es=dest,populacao=pop[i['codigo']],ipm_proxy=float(i['ipm_proxy']),ipm_cenario_adotado=ipm,ipm_parcial=partial,iqe=Q[i['codigo']] if Q else '',ipa=A[i['codigo']] if A else '',ipm_uniforme=partial+.15/78,ipm_populacional=partial+.15*P,status='cenario_nao_oficial')
            for y in (2027,2028):
                for s in ('uniforme','populacional','cenario_adotado'):
                    val=p[f'arrecadacao_{y}_reais']*(Muf*dest+.25*Euf*rec['ipm_'+s])
                    rec[f'ibs_{y}_{s}']=val
                    rec[f'cgibs_{y}_{s}']=val*p['retencao']
                    rec[f'saldo_{y}_{s}']=val*(1-p['retencao'])
            cap.append(rec)
    assert math.isclose(subtotal,Muf+.25*Euf,abs_tol=1e-12),uf
assert math.isclose(sum(x['coef_nacional'] for x in out),1,abs_tol=1e-12)
for k in ('destino_intra_es','ipm_proxy','ipm_uniforme','ipm_populacional','ipm_cenario_adotado'):
    assert math.isclose(sum(x[k] for x in cap),1,abs_tol=1e-12),k
save('coeficientes_nacionais_preliminares.csv',out)
save('cenarios_ipm_es.csv',cap)
print('Fechamento nacional:',sum(x['coef_nacional'] for x in out),'registros:',len(out))
