// Após o build do portal, executar com node scripts/testar-series-portal.mjs.
import {readFileSync, readdirSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import assert from 'node:assert/strict';

const ler = arquivo => readFileSync(new URL('../municipios-na-reforma/' + arquivo, import.meta.url), 'utf8');
const dados = arquivo => JSON.parse(ler('data/' + arquivo + '.json'));
const nac = dados('ibs-projecao-nacional');
const indice = dados('painel-municipios/index');
const ref = indice.referencia_nacional;
const ANOS = nac.projecao.map(p => String(p.ano));
const ANOS_HIST = Object.keys(ref.fatores_ajuste);
const criar = runInNewContext(ler('series.js') + '\ncriarSeriesMunicipais');
const {preparar} = criar({ANOS, ANOS_HIST, seloAno: () => ''});
const pib = ano => nac.macro_path.find(p => p.ano === ano).pib_real;
function conferir(a, b, cod) {
    assert.ok(Math.abs(a - b) < 0.01, cod + ' | ' + a + ' ≠ ' + b);
}

// Isola as funções de apresentação da ficha sem precisar da interface do navegador.
const app = ler('app.js');
const trecho = (inicio, fim) => app.slice(app.indexOf(inicio), app.indexOf(fim, app.indexOf(inicio)));
const analisar = runInNewContext([
    trecho('const fmtPct =', 'const fmtInt ='),
    trecho('const seguroEfetivo =', 'function decompHtml'),
    trecho('function diagnosticoMunicipal(', '/* Marcador do município'),
    'diagnosticoMunicipal'
].join('\n'), {NAC: nac});
let casos = 0, reversoes = 0;
const vistos = new Set();
let antes = 0, ultimo = 0, semBase = 0;
for (const nome of readdirSync(new URL('../municipios-na-reforma/data/painel-municipios/', import.meta.url))) {
    if (!/^[A-Z]{2}\.json$/.test(nome)) continue;
    const uf = dados('painel-municipios/' + nome.slice(0, 2));
    for (const [cod, m] of Object.entries(uf.municipios)) {
        assert.ok(!vistos.has(cod) && indice.municipios[cod]);
        vistos.add(cod);
        const {historico, estimativas, projecoes} = preparar(m, nac, ref);
        for (const h of historico) {
            const raw = m.historico_por_ano[h.ano];
            assert.ok(h.enriquecido && h.ipca > 0, cod);
            if (h.iss == null || h.cota == null) assert.equal(h.total, null);
            else conferir(h.total, raw.total_reais_2025 * h.ipca / ref.fatores_ajuste[h.ano], cod + '/' + h.ano);
        }
        if (m.neutro_aproximado || m.neutro_suspeito) {
            semBase++;
            assert.ok(estimativas.every(e => e.total === null));
        } else {
            if (historico.at(-1).total != null) conferir(historico.at(-1).total, m.pre_2025, cod);
            for (const e of estimativas) {
                const proporcao = e.ano === '2026' ? m.estimativa_2026.total_reais_2025 / m.pre_2025 : 1;
                if (!proporcao) assert.equal(e.total, null);
                else conferir(e.total, projecoes[0].sem * pib(Number(e.ano)) / pib(2029) * proporcao, cod + '/' + e.ano);
            }
        }
        for (const p of projecoes) {
            const d = analisar(m, p.ano);
            casos++;
            assert.ok(d.titulo && d.texto && !/NaN|undefined|Infinity/.test(d.resumo + d.texto));
            assert.equal(d.partes.length, 4, cod + '/' + p.ano);
            conferir(d.partes.reduce((s, x) => s + x.v, 0), p.efeito, cod);
            conferir(d.semRepasse, p.semRepasse, cod);
            assert.equal(d.inverte, p.efeito > 0 && p.semRepasse < 0);
            if (d.inverte) reversoes++;
            if (m.neutro_aproximado || m.neutro_suspeito) assert.ok(d.ressalvas.length);
            const c = m.componentes_por_ano[p.ano];
            assert.ok(p.liquido >= 0 && p.bruto >= p.liquido);
            conferir(p.com, c.origem + c.cpt + c.destino + c.seguro, cod);
            conferir(p.efeito, p.com - p.sem, cod);
            conferir(p.semRepasse, c.origem + c.cpt + c.destino - p.sem, cod);
            conferir(p.parcela * p.com, c.seguro, cod);
        }
        if (projecoes.at(-1).bruto > 0) ultimo++;
        else if (projecoes.some(p => p.bruto > 0)) antes++;
    }
}
assert.equal(vistos.size, Object.keys(indice.municipios).length);
console.log({municipios: vistos.size, casos, reversoes, semBase, recebemEm2033: ultimo, recebemSomenteAntes: antes});

// Abertura da ficha: a frase de conclusão, os dois anos e a lista de semelhantes em todos os municípios.
const formatos = runInNewContext(trecho('const fmtPct =', 'const fmtInt =') + '\n({fmtPct})');
const {conclusao} = runInNewContext(ler('ficha-resumo.js') + '\ncriarFichaResumo')({fmtPct: formatos.fmtPct});
const sinal = v => Math.abs(v) <= 0.0005 ? 0 : Math.sign(v);
let viradas = 0, comSemelhantes = 0;
for (const uf of new Set(Object.values(indice.municipios).map(x => x.uf))) {
    const ficha = dados('painel-municipios/' + uf).municipios, resumo = dados('resumo-fichas/' + uf).municipios;
    assert.deepEqual(Object.keys(resumo).sort(), Object.keys(ficha).sort());
    for (const [cod, r] of Object.entries(resumo)) {
        const m = ficha[cod], frase = conclusao(m, r), v33 = m.variacao_por_ano['2033'], v78 = r.r78[0] / r.r78[1] - 1;
        assert.ok(frase.endsWith('.') && !/NaN|undefined|null/.test(frase), cod + ' | ' + frase);
        assert.equal(r.t.length, 69);
        assert.ok(Math.abs(r.t[4] / 1000 - v33) <= 0.00061 && Math.abs(r.t[49] / 1000 - v78) <= 0.00061, cod);
        if (r.vir) {
            viradas++;
            assert.equal(sinal(v78), -sinal(v33), cod);
            if (!m.neutro_aproximado && !m.neutro_suspeito) assert.ok(frase.includes(String(r.vir)), cod);
        }
        assert.ok(r.sem.length === 0 || r.sem.length === 5, cod);
        assert.ok(r.sem.every(([c]) => c !== cod && indice.municipios[c]), cod);
        if (r.sem.length) comSemelhantes++;
    }
}
console.log({viradas, comSemelhantes});
