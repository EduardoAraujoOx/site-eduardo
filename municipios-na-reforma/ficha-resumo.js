/* Textos e blocos da ficha municipal: a conclusão em uma frase, o efeito até 2097 (com 2033 e 2078
   em destaque), a qualidade da base, os municípios semelhantes e as providências.
   Os números vêm de data/resumo-fichas/<UF>.json (data/build-resumo-fichas.py) e da própria ficha. */
function criarFichaResumo({fmtPct, fmtMoney, fmtMoneyFino, fmtInt, clsSinal, esc, $}) {
    const ANO0 = 2029, FIM = 2097;
    const LIMIAR = 0.5;                       // décimos de p.p.: o mesmo 0,05% da comparação anual
    const em = (r, ano) => r.t[ano - ANO0] / 1000;
    const sinal = v => Math.abs(v) <= LIMIAR / 1000 ? 0 : v > 0 ? 1 : -1;
    const pct = v => fmtPct(Math.abs(v)).replace('+', '');
    const baseFragil = m => m.neutro_suspeito || m.neutro_aproximado;

    /* Uma frase: o resultado de 2033 e o que acontece com ele até 2078. */
    function conclusao(m, r) {
        const nome = m.nome, v33 = m.variacao_por_ano['2033'], s33 = sinal(v33);
        if (m.neutro_suspeito) return `O dado de 2025 de ${nome} destoa da série e pode mudar o resultado, inclusive o sinal.`;
        if (m.neutro_aproximado) return `Falta o registro de 2025 de ${nome}, e o resultado abaixo é uma aproximação.`;
        const inicio = s33
            ? `Em 2033, ${nome} receberia ${pct(v33)} a ${s33 > 0 ? 'mais' : 'menos'} com a reforma`
            : `Em 2033, a receita de ${nome} seria praticamente a mesma com ou sem a reforma`;
        if (!r) return inicio + '.';
        const v78 = em(r, 2078), s78 = sinal(v78);
        if (!s33) return inicio + (s78 ? `; em 2078, seria ${pct(v78)} ${s78 > 0 ? 'maior' : 'menor'}.` : ', e assim permaneceria em 2078.');
        if (r.vir) return `${inicio}, mas ${s33 > 0 ? 'passaria a perder' : 'passaria a ganhar'} a partir de ${r.vir}.`;
        if (!s78) return `${inicio}, diferença que praticamente desapareceria até 2078.`;
        const p33 = Math.round(Math.abs(v33) * 1000), p78 = Math.abs(r.t[2078 - ANO0]), que = s33 > 0 ? 'o ganho' : 'a perda';
        if (Math.abs(p78 - p33) <= 5) return `${inicio}, e ${que} seria parecid${s33 > 0 ? 'o' : 'a'} em 2078.`;
        return `${inicio}, e ${que} ${p78 > p33 ? 'chegaria a' : 'recuaria para'} ${pct(v78)} em 2078.`;
    }

    const tempo = (ano, v, dif) => `<div class="tempo ${clsSinal(v)}"><h4>${ano}</h4>
        <p class="tempo-pct">${fmtPct(v)}</p><p class="tempo-rs">${dif > 0 ? '+' : ''}${fmtMoneyFino(dif)}</p></div>`;

    function doisTempos(m, r) {
        return `<div class="dois-tempos">${tempo(2033, m.variacao_por_ano['2033'], m.pos_por_ano['2033'] - m.contrafactual_por_ano['2033'])}${
            tempo(2078, em(r, 2078), r.r78[0] - r.r78[1])}</div>`;
    }

    /* Depois de 2078 só muda o resultado de quem ainda recebe o Seguro-Receita. */
    function depoisDe2078(m, r) {
        if (!r || r.s78 < 10 || baseFragil(m)) return '';
        const v97 = em(r, FIM), s = sinal(v97);
        return ` O Seguro-Receita termina em 2097, e, sem ele, ${!s ? 'a diferença seria praticamente nula' : `haveria ${s > 0 ? 'ganho' : 'perda'} de ${pct(v97)}`}.`;
    }

    /* Segunda seção da ficha: o percentual de ganho ou perda depois de 2033. */
    function longoPrazoHtml(m, r) {
        if (!r) return '';
        const nota = `<p class="nota">Diferença em relação ao mesmo ano sem a reforma, a preços de 2025.${depoisDe2078(m, r)}</p>`;
        return `<section class="panel abertura" id="cap-longo"><h3>O efeito da reforma até 2097</h3>
            <div class="abertura-corpo">${trajetoriaHtml(m)}${doisTempos(m, r)}</div>${nota}${detalhesHtml(m, r)}</section>`;
    }

    const trajetoriaHtml = m => `<div class="canvas-box canvas-trajetoria"><canvas id="gTrajetoria" role="img" aria-label="Variação percentual da receita de ${esc(m.nome)} com a reforma, de 2029 a 2097. Os valores estão nos detalhes a seguir."></canvas></div>`;

    function detalhesHtml(m, r) {
        const marcos = [2029, 2033, 2040, 2050, 2060, 2070, 2078, 2085, 2090, FIM];
        const parcela = (r.s78 / 10).toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1});
        return `<details class="conferir"><summary>Entender o gráfico e conferir os valores</summary>
                <p>Em 2033, o IBS já substitui o ISS e o ICMS, e 90% dele ainda é dividido pela receita passada. O município teria ${fmtMoneyFino(m.pos_por_ano['2033'])} com a reforma e ${fmtMoneyFino(m.contrafactual_por_ano['2033'])} sem ela. Em 2078, a divisão passa a seguir o destino do consumo, e os valores seriam ${fmtMoneyFino(r.r78[0])} e ${fmtMoneyFino(r.r78[1])}.${r.s78 >= 10 ? ` Nesse ano, o Seguro-Receita ainda responderia por ${parcela}% da receita projetada.` : ''}</p>
                <div class="table-wrap"><table class="dados tab-trajetoria"><thead><tr><th scope="col">Ano</th><th scope="col">Variação</th></tr></thead>
                <tbody>${marcos.map(a => `<tr><td>${a}</td><td class="${clsSinal(em(r, a))}">${fmtPct(em(r, a))}</td></tr>`).join('')}</tbody></table></div>
                <p>A projeção até 2097 é um cenário. Ela supõe crescimento real do PIB de 2,2% ao ano depois de 2033 e mantém fixas a receita de referência e a participação do município no consumo. Quanto mais distante o ano, maior a incerteza. <a href="#" data-tab="metodologia" data-depois="met-longo">Consultar a metodologia</a></p>
            </details>`;
    }

    function desenharTrajetoria(m, r) {
        const cv = $('gTrajetoria');
        if (!r || !cv || typeof Chart === 'undefined') return null;
        const anos = r.t.map((_, i) => ANO0 + i), valores = r.t.map(v => v / 10);
        const marcos = [2033, r.vir, 2078, FIM].filter(Boolean);
        const estreito = cv.parentElement.clientWidth < 520, corpo = estreito ? 12 : 15;
        const rotulos = {id: 'marcosTrajetoria', afterDatasetsDraw(g) {
            const c = g.ctx, a = g.chartArea, pts = g.getDatasetMeta(0).data;
            c.save(); c.font = `700 ${corpo}px 'Inter', system-ui, sans-serif`; c.textBaseline = 'middle';
            [2033, 2078, FIM].forEach(ano => {
                const p = pts[ano - ANO0], v = em(r, ano), t = fmtPct(v), w = c.measureText(t).width;
                const x = Math.max(a.left + w / 2 + 2, Math.min(a.right - w / 2, p.x));
                const acima = p.y - 18 > a.top + 6 && (v >= 0 || p.y + 18 > a.bottom - 6);
                const y = p.y + (acima ? -18 : 18);
                c.lineWidth = 4; c.strokeStyle = '#fff'; c.textAlign = 'center'; c.strokeText(t, x, y);
                c.fillStyle = v < 0 ? CORES_PORTAL.perda : v > 0 ? CORES_PORTAL.ganho : CORES_PORTAL.tinta; c.fillText(t, x, y);
            });
            c.restore();
        }};
        return new Chart(cv, {
            type: 'line', plugins: [rotulos],
            data: {labels: anos, datasets: [{data: valores, borderColor: CORES_PORTAL.marinho, borderWidth: 2.4, tension: 0,
                fill: {target: 'origin', above: CORES_PORTAL.ganho + '59', below: CORES_PORTAL.perda + '59'},
                pointRadius: x => marcos.includes(anos[x.dataIndex]) ? 4 : 0, pointHoverRadius: 5, pointHitRadius: 8,
                pointBackgroundColor: x => anos[x.dataIndex] === r.vir ? '#fff' : CORES_PORTAL.marinho, pointBorderColor: CORES_PORTAL.marinho, pointBorderWidth: 2}]},
            options: {responsive: true, maintainAspectRatio: false, animation: false, interaction: {mode: 'index', intersect: false},
                layout: {padding: {top: 14, right: 6}},
                plugins: {legend: {display: false}, tooltip: {displayColors: false, backgroundColor: CORES_PORTAL.marinho, padding: 10,
                    callbacks: {label: c => fmtPct(c.parsed.y / 100) + ' em relação ao cenário sem reforma'}}},
                scales: {
                    x: {grid: {display: false}, border: {color: '#c8d0d6'}, ticks: {autoSkip: false, maxRotation: 0, color: CORES_PORTAL.marinho, font: {size: 11},
                        callback: i => {
                            const a = anos[i];
                            if ([2033, 2078, FIM].includes(a)) return a;
                            return a === r.vir && a - 2033 > (estreito ? 12 : 5) && 2078 - a > (estreito ? 12 : 5) ? a : null;
                        }}},
                    y: {grace: '8%', border: {display: false}, grid: {color: c => c.tick.value === 0 ? '#7f889b' : '#e9ebef'},
                        ticks: {maxTicksLimit: 6, color: CORES_PORTAL.apoio, font: {size: 11}, callback: v => (v < 0 ? '−' : '') + Math.abs(v).toLocaleString('pt-BR') + '%'}}
                }}
        });
    }

    /* Qualidade da base: o selo resume, e o texto diz de onde vieram os 14 valores. */
    const SELOS = {robusta: 'Dados completos', satisfatoria: 'Dados quase completos', com_ressalvas: 'Dados com ressalvas', insuficiente: 'Dados insuficientes'};
    function seloHtml(m, r, avisos) {
        const lista = avisos.filter(Boolean);
        if (!r) return lista.map(a => `<div class="aviso" role="note">${a}</div>`).join('');
        const [classe, dca, rreo, est] = r.q;
        const parte = (n, um, varios) => n ? [n === 1 ? '1 ' + um : fmtInt(n) + ' ' + varios] : [];
        const fontes = [...parte(rreo, 'vem do relatório bimestral (RREO)', 'vêm do relatório bimestral (RREO)'),
            ...parte(est, 'foi estimado pela série do próprio município', 'foram estimados pela série do próprio município')];
        const origem = fontes.length
            ? [...parte(dca, 'vem da Declaração das Contas Anuais (DCA)', 'vêm da Declaração das Contas Anuais (DCA)'), ...fontes].join(', ').replace(/, ([^,]*)$/, ' e $1') + '.'
            : 'Todos vêm da Declaração das Contas Anuais (DCA).';
        const rotulo = SELOS[classe] + (classe === 'com_ressalvas' || classe === 'insuficiente' ? ': ver o motivo' : lista.length ? ', com observação' : '');
        return `<details class="selo-dados ${classe}"${baseFragil(m) ? ' open' : ''}>
            <summary><i aria-hidden="true"></i>${rotulo}</summary>
            <div class="selo-corpo"><p>O cálculo parte de 14 valores: o ISS e a cota-parte do ICMS de cada ano, de 2019 a 2025. ${origem}</p>
            ${lista.map(a => `<p>${a}</p>`).join('')}
            <p><a href="#" data-tab="metodologia" data-depois="met-qualidade">Como os dados são classificados</a></p></div></details>`;
    }

    function semelhantesHtml(cod, m, r, POR_COD) {
        const lista = r ? r.sem.filter(([c]) => POR_COD[c]) : [];
        if (!lista.length) return '<p class="nota">Sem base completa em 2025, não é possível indicar municípios semelhantes.</p>';
        const linha = (nome, uf, pop, v33, v78, c) => `<tr${c ? '' : ' class="atual"'}>
            <td class="nome">${c ? `<button type="button" class="abrir-linha" data-semelhante="${c}">${esc(nome)}</button>` : esc(nome)}<small>${uf}</small></td>
            <td>${fmtInt(pop)}</td><td class="${clsSinal(v33)}">${fmtPct(v33)}</td><td class="${clsSinal(v78)}">${fmtPct(v78)}</td></tr>`;
        return `<div class="table-wrap"><table class="dados tab-semelhantes"><thead><tr><th class="nome">Município</th><th>População</th><th>2033</th><th>2078</th></tr></thead><tbody>
            ${linha(m.nome, m.uf, m.pop_media, m.variacao_por_ano['2033'], em(r, 2078))}
            ${lista.map(([c, pop, v78]) => linha(POR_COD[c].nome, POR_COD[c].uf, pop, POR_COD[c].v, v78 / 1000, c)).join('')}</tbody></table></div>
            <p class="nota">${r.dist > 120 ? 'O perfil deste município é raro no país, e mesmo os mais próximos diferem bastante dele. ' : ''}A escolha considera a população, o ISS e a cota-parte por habitante, o peso do ISS e a renda. O resultado da reforma não entra no critério.</p>`;
    }

    /* Providências: texto geral, com o trecho do município escolhido pelos resultados da ficha. */
    function providenciasHtml(m, r, seguro) {
        const v33 = m.variacao_por_ano['2033'], s33 = sinal(v33), d33 = m.pos_por_ano['2033'] - m.contrafactual_por_ano['2033'];
        const fragil = baseFragil(m), conferir = r && (r.q[0] !== 'robusta');
        let orcamento;
        if (fragil) orcamento = 'Antes de usar o resultado no orçamento, convém confirmar o valor de 2025. Ele define a receita do cenário sem reforma.';
        else if (!s33) orcamento = 'Em 2033, a simulação indica receita próxima à do cenário sem reforma. Mesmo assim, a composição muda por inteiro, com o fim do ISS e da cota-parte do ICMS.';
        else if (s33 < 0) orcamento = `A simulação indica ${fmtMoney(Math.abs(d33))} a menos em 2033. Convém considerar essa diferença antes de assumir despesas permanentes.`;
        else if (seguro > d33) orcamento = `O ganho de 2033 depende do Seguro-Receita. Sem o repasse, haveria perda de ${fmtMoney(seguro - d33)}. Convém não vincular esse dinheiro a despesas permanentes.`;
        else orcamento = `A simulação indica ${fmtMoney(d33)} a mais em 2033. O valor é uma estimativa e só se confirma com os coeficientes oficiais.`;
        if (!fragil && r && r.vir && s33 > 0) orcamento += ` No cenário de longo prazo, a vantagem termina em ${r.vir}.`;
        const bloco = (titulo, texto) => `<div><h4>${titulo}</h4>${texto}</div>`;
        return `<div class="providencias">
            ${bloco('Conferir as contas de 2019 a 2026', `<p>O coeficiente histórico sai do ISS e da cota-parte informados ao Siconfi. ${conferir ? 'Neste município, o selo de qualidade no alto da ficha aponta por onde começar. ' : ''}O Comitê Gestor do IBS publica os coeficientes até 31 de agosto de 2027. A prefeitura tem 30 dias para contestar, em rodada única (LC nº 227/2026, art. 116).</p>`)}
            ${bloco('Levar o resultado ao orçamento', `<p>${orcamento} O orçamento de 2029, primeiro ano da transição, será elaborado em 2028.</p>`)}
            ${bloco('Cuidar do que pesa no destino', '<p>A partir de 2034, a parcela distribuída pelo destino cresce todo ano. Contam a população, a renda das famílias e as compras da própria prefeitura. Indicadores de educação e meio ambiente definirão 15% da cota-parte do IBS estadual (LC nº 227/2026, art. 128).</p>')}
        </div><p class="nota">Orientações gerais, com base nos resultados desta ficha. O município também poderá fixar alíquota própria do IBS, decisão que a simulação não considera. <a href="#" data-tab="agenda">Ver todos os prazos</a></p>`;
    }

    return {conclusao, longoPrazoHtml, desenharTrajetoria, seloHtml, semelhantesHtml, providenciasHtml};
}
