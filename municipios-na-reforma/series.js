/* Cores com significado fixo em todo o portal. Azul e vermelho só indicam ganho e perda; o
   histórico é marinho, e os cenários com e sem reforma usam o verde e o ouro da marca. */
const CORES_PORTAL = {ganho: '#1c5cab', perda: '#a02525', marinho: '#062254', com: '#147257', sem: '#996400', seguro: '#1f7f5a', seguroClaro: '#8cc7ac', estimativa: '#9aa3b5', cota: '#996400', tinta: '#151c33', apoio: '#4f566b'};
/* Ficha municipal. A série temporal usa o IPCA. O ajuste do art. 115 só entra no
   coeficiente histórico e precisa ser desfeito antes de comparar anos. */
/* Observação de um gráfico ou número: fica atrás de um botão ao lado do título, para o dado abrir a leitura. */
const observacao = (id, sobre, corpo) => `<button type="button" class="obs-btn" popovertarget="${id}" aria-label="Observações sobre ${sobre}">i</button>
    <div class="obs" popover id="${id}">${corpo}<button type="button" class="obs-fechar" popovertarget="${id}" popovertargetaction="hide">Fechar</button></div>`;

function criarSeriesMunicipais({ANOS, ANOS_HIST, $, seloAno, origemAnosTxt, fmtMoneyFino, rotularTabela}) {
    const intervalo = ['2026', '2027', '2028'];
    const numero = new Intl.NumberFormat('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2});
    const valor = v => Number.isFinite(v) ? numero.format(v) : '—';
    const percentual = v => v == null ? '—' : valor(100 * v) + '%';
    const assinado = v => (v > 0 ? '+' : '') + valor(v);

    function preparar(m, nacional, ref) {
        const historico = ANOS_HIST.map(ano => {
            const h = m.historico_por_ano[ano];
            const fator = ref.fatores_ajuste[ano];
            // Na prévia local sem o build, só a série conciliada está disponível.
            const enriquecido = 'ipca' in h;
            const agregado = nacional.historico.find(p => String(p.ano) === ano);
            const ipca = enriquecido ? h.ipca : agregado.bolo_real_2025 / agregado.bolo_nominal;
            const iss = enriquecido ? h.iss_nominal : h.iss_reais_2025 / fator;
            const cota = enriquecido ? h.cota_nominal : h.cota_parte_reais_2025 / fator;
            const ajustada = cota == null ? null : h.cota_parte_reais_2025 / fator;
            const total = iss == null || ajustada == null ? null : (iss + ajustada) * ipca;
            return {ano, iss, cota, ajustada, total, ipca, enriquecido, selo: seloAno(h)};
        });
        const pib = Object.fromEntries(nacional.macro_path.map(p => [p.ano, p.pib_real]));
        const base = nacional.projecao.find(p => Number(p.ano) === 2029).bolo_projetado;
        // A estimativa de 2026 já está normalizada pelo total nacional de 2025.
        // Em 2027 e 2028 vale a mesma participação do cenário sem reforma.
        const estimativas = intervalo.map(ano => {
            const referencia = ano === '2026' ? m.estimativa_2026?.total_reais_2025 : m.pre_2025;
            const total = !m.neutro_aproximado && !m.neutro_suspeito && referencia > 0
                ? base * (pib[ano] / pib[2029]) * (referencia / ref.total_br_2025) : null;
            return {ano, total};
        });
        const projecoes = ANOS.map(ano => {
            const com = m.pos_por_ano[ano], sem = m.contrafactual_por_ano[ano];
            const bruto = m.repasse_seguro_receita_por_ano[ano], liquido = m.componentes_por_ano[ano].seguro;
            const efeito = com - sem;
            return {ano, com, sem, bruto, liquido, efeito, semRepasse: efeito - liquido, parcela: com ? liquido / com : null};
        });
        return {historico, estimativas, projecoes};
    }

    function opcoes(id, rotulo, itens) {
        return `<div class="toggle modos-serie" id="${id}" role="group" aria-label="${rotulo}">${itens.map(([v, nome], i) =>
            `<button type="button" value="${v}" aria-pressed="${!i}" class="${i ? '' : 'active'}">${nome}</button>`).join('')}</div>`;
    }

    function painel() {
        return `<div class="serie-cabeca"><div class="tit-obs"><h4 id="tituloSerie">Histórico e projeções</h4>${observacao('obsSerie', 'o gráfico', `
                <p id="notaSerie"></p>
                <div id="notaCenarios"><p>Sem a reforma, o município manteria a participação de 2025 na arrecadação nacional de ISS e ICMS. Com ela, receberia IBS e, até 2032, o que restar do ISS e da cota-parte do ICMS.</p>
                <p>A distância entre as linhas em um mesmo ano mede o impacto da reforma. O percurso de cada linha mostra a evolução da receita naquele cenário.</p></div>
                <p><a href="#" data-tab="metodologia" data-depois="met-5">Ver a metodologia</a></p>`)}</div>
            <div class="legenda-serie" id="legendaSerie"></div></div>
            <div class="canvas-box canvas-serie"><canvas id="gSerie" role="img" aria-labelledby="tituloSerie" aria-describedby="notaSerie"></canvas></div>
            <dl class="cenarios" id="cenariosAno"></dl>
            <div class="controles-serie">
            ${opcoes('modoSerie', 'Período e receitas', [['tudo', '2019–2033'], ['historico', 'ISS e ICMS'], ['reforma', '2029–2033']])}
            <div id="faixaSerie"><label><input type="checkbox" checked id="incluirEst"> Incluir estimativas de 2026 a 2028</label></div>
            ${opcoes('precosSerie', 'Unidade monetária', [['real', 'Preços de 2025'], ['nominal', 'Valores nominais']])}
            </div>
            <p id="variacaoHistorica" aria-live="polite" hidden></p>
            <p class="nota-serie" id="fonteSerie"></p>
            <details class="conferir"><summary>Conferir valores por ano</summary><div id="dadosSerie"></div></details>`;
    }

    function seguro(m) {
        const recebe = ANOS.some(a => m.repasse_seguro_receita_por_ano[a] > 0);
        return `<section class="panel" id="painelSeguro">
            <div class="tit-obs"><h3>Seguro-Receita</h3>${observacao('obsSeguro', 'o Seguro-Receita', `
                ${recebe ? '<p id="notaSeguro"></p>' : ''}
                <p>Recebem primeiro os entes com a menor razão entre o IBS pelo critério de destino e a receita média de referência ajustada. Para os municípios, essa referência por habitante fica limitada a três vezes a média nacional dos municípios.</p>
                <p>O fundo dispõe de 5% do IBS que resta após a retenção pelo critério histórico. Os repasses elevam as menores razões até que os recursos se esgotem. Por isso, a perda em relação ao cenário sem reforma não garante, por si só, a compensação.</p>`)}</div>
            ${recebe ? `<div class="ano-sel" role="group" aria-label="Ano do Seguro-Receita" id="anoSeguro">${ANOS.map(a => `<button type="button" value="${a}">${a}</button>`).join('')}</div>
            <div id="resultadoSeguro" aria-live="polite"></div>
            ${opcoes('modoSeguro', 'Comparação do Seguro-Receita', [['efeito', 'Ganho ou perda'], ['repasse', 'Bruto e líquido']])}
            <div class="legenda-serie" id="legendaSeguro"></div>
            <div class="canvas-box"><canvas id="gSeguro" role="img" aria-label="Seguro-Receita de 2029 a 2033" aria-describedby="notaSeguro"></canvas></div>
            <details class="conferir"><summary>Conferir valores por ano</summary><div id="dadosSeguro"></div></details>`
            : '<p class="panel-sub">A simulação não prevê repasse para o município em nenhum ano de 2029 a 2033.</p>'}
            <button type="button" class="btn btn-ghost btn-sm" id="memoriaSeguro">Ver cálculo do Seguro-Receita</button>
        </section>`;
    }

    function tabela(titulo, colunas, linhas) {
        return `<div class="table-wrap"><table class="dados"><caption>${titulo}</caption>
            <thead><tr>${colunas.map(c => `<th scope="col">${c}</th>`).join('')}</tr></thead>
            <tbody>${linhas.map(l => `<tr>${l.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
    }

    const azul = CORES_PORTAL.marinho;
    function linha(label, cor, data, traco = []) {
        return {label, data, borderColor: cor, backgroundColor: cor, borderDash: traco, borderWidth: 2.6,
            pointRadius: 3, pointHoverRadius: 5, pointHitRadius: 8, tension: 0};
    }

    // Barras de ganho ou perda: a cor vem do sinal; o tom (cheio ou claro) separa as duas séries.
    function porSinal(serie, alfa) {
        serie.backgroundColor = serie.data.map(v => (v < 0 ? CORES_PORTAL.perda : CORES_PORTAL.ganho) + alfa);
        return serie;
    }

    // Uma unidade por eixo. Ajustar as casas decimais à distância entre marcas
    // evita rótulos iguais em projeções com variações pequenas.
    function eixoMonetario(v, i, marcas) {
        const max = Math.max(Math.abs(this.min), Math.abs(this.max));
        const [div, un] = max >= 1e9 ? [1e9, ' bi'] : max >= 1e6 ? [1e6, ' mi'] : max >= 1e3 ? [1e3, ' mil'] : [1, ''];
        const passo = Math.abs(marcas[1]?.value - marcas[0]?.value) || div;
        const casas = Math.max(0, Math.min(5, Math.ceil(Math.log10(div / passo)) + 1));
        return (v < 0 ? '−' : '') + 'R$ ' + (Math.abs(v) / div).toLocaleString('pt-BR', {maximumFractionDigits: casas}) + (v ? un : '');
    }

    function desenhar(id, labels, datasets, ano, escolher, barras = false) {
        $('legenda' + id).innerHTML = datasets.map(d =>
            `<span><i style="border-color:${d.borderColor};border-top-style:${d.borderDash.length ? 'dashed' : 'solid'}"></i>${d.label}</span>`).join('');
        const canvas = $('g' + id);
        if (typeof Chart === 'undefined' || !canvas) return null;
        // No celular, preservar os dois extremos e o início da transição.
        const marcas = labels.length === 15 ? ['2019', '2022', '2025', '2029', '2033'] :
            labels.length === 7 ? ['2019', '2021', '2023', '2025'] : labels;
        const tipo = barras ? 'bar' : 'line';
        if (barras) datasets.forEach(d => { d.borderWidth = 0; d.borderRadius = 2; });
        const grafico = new Chart(canvas, {
            type: tipo, data: {labels, datasets},
            plugins: [{id: 'anoEmFoco', beforeDatasetsDraw(g) {
                const i = labels.indexOf(g.anoSel);
                if (i < 0) return;
                const {ctx, chartArea, scales} = g, x = scales.x.getPixelForValue(i);
                ctx.save();
                ctx.fillStyle = 'rgba(6,34,84,.08)';
                const largura = barras ? chartArea.width / labels.length : 16;
                ctx.beginPath(); ctx.rect(chartArea.left, chartArea.top, chartArea.width, chartArea.height); ctx.clip();
                ctx.fillRect(x - largura / 2, chartArea.top, largura, chartArea.height);
                ctx.restore();
            }}],
            options: {responsive: true, maintainAspectRatio: false, animation: false,
                interaction: {mode: 'index', intersect: false},
                onClick: (_, pontos) => {
                    const a = labels[pontos[0]?.index];
                    if (ANOS.includes(a)) escolher(a);
                },
                plugins: {legend: {display: false}, tooltip: {
                    filter: item => item.dataset.ponte ? intervalo.includes(labels[item.dataIndex]) : !intervalo.includes(labels[item.dataIndex]),
                    backgroundColor: azul, padding: 11, boxPadding: 4, bodySpacing: 5, cornerRadius: 5,
                    callbacks: {
                        label: c => ' ' + c.dataset.label + '  ' + fmtMoneyFino(c.parsed.y),
                        footer: itens => {
                            if (barras || !ANOS.includes(itens[0]?.label)) return '';
                            const [com, sem] = itens.map(c => c.parsed.y);
                            if (com == null || sem == null) return '';
                            return 'Diferença  ' + (com > sem ? '+' : '') + fmtMoneyFino(com - sem);
                        }
                    }
                }},
                scales: {
                    x: {grid: {display: false}, ticks: {maxRotation: 0, autoSkip: false, color: azul, font: {size: 11},
                        callback(i) {
                            const visiveis = this.chart.width < 265 && labels.length === 15
                                ? ['2019','2025','2029','2033'] : this.chart.width < 42 * labels.length + 70 ? marcas : labels;
                            return visiveis.includes(labels[i]) ? labels[i] : '';
                        }}},
                    y: {beginAtZero: barras, grid: {color: c => c.tick.value === 0 ? '#8b92a3' : '#e9ebef'},
                        ticks: {maxTicksLimit: 6, color: '#536176', font: {size: 11}, callback: eixoMonetario}}
                }
            }
        });
        grafico.anoSel = ano;
        grafico.draw();
        return grafico;
    }

    function iniciar(m, anoInicial, escolher, NAC, REF_NAC) {
        const {historico, estimativas, projecoes} = preparar(m, NAC, REF_NAC);
        let ano = anoInicial, modo = 'tudo', nominal = false, repasse = false;
        let principal, compensacao;
        const temEst = estimativas.some(e => e.total != null);
        const fontes = origemAnosTxt(m.historico_por_ano);
        function atualizarSerie() {
            const individual = modo === 'historico', completa = modo === 'tudo';
            const incluir = completa && temEst && $('incluirEst').checked;
            $('faixaSerie').hidden = !completa || !temEst;
            $('precosSerie').hidden = !individual;
            $('variacaoHistorica').hidden = true;
            $('notaCenarios').hidden = individual;
            let anos, series, nota, dados;
            const unidade = individual && nominal ? 'R$ correntes' : 'R$ de 2025';
            if (individual) {
                $('tituloSerie').textContent = 'ISS e cota-parte do ICMS · 2019–2025';
                const preco = (h, k) => h[k] == null ? null : h[k] * (nominal ? 1 : h.ipca);
                const original = historico.every(h => h.enriquecido);
                const variacao = k => {
                    const inicio = preco(historico[0], k), fim = preco(historico.at(-1), k);
                    if (!(inicio > 0) || fim == null) return null;
                    const taxa = fim / inicio - 1;
                    if (Math.abs(taxa) < .00005) return 'ficou estável';
                    return (taxa < 0 ? 'caiu ' : 'cresceu ') + percentual(Math.abs(taxa));
                };
                const iss = variacao('iss'), cota = variacao('cota');
                if (iss && cota && original && !m.neutro_suspeito) {
                    $('variacaoHistorica').textContent = `De 2019 a 2025, o ISS ${iss} e a cota-parte do ICMS ${cota}, ${nominal ? 'em valores nominais' : 'descontada a inflação'}.`;
                    $('variacaoHistorica').hidden = false;
                }
                anos = ANOS_HIST;
                series = [linha('ISS', azul, historico.map(h => preco(h, 'iss'))),
                    linha('Cota-parte do ICMS', CORES_PORTAL.cota, historico.map(h => preco(h, 'cota')), [6, 3])];
                nota = (nominal ? 'Valores do próprio ano.' : 'Valores a preços de 2025, corrigidos pelo IPCA.') +
                    ' O gráfico mostra a cota-parte antes do ajuste aos repasses do estado. A tabela mostra também a cota ajustada usada na simulação.';
                if (!original) nota = 'Nesta prévia, a cota-parte do ICMS já inclui o ajuste aos repasses estaduais.';
                dados = tabela('Receitas municipais em ' + unidade, ['Ano', 'ISS', 'Cota-parte do ICMS', 'Cota ajustada'],
                    historico.map(h => [h.ano + h.selo, ...['iss', 'cota', 'ajustada'].map(k => valor(preco(h, k)))]));
            } else {
                $('tituloSerie').textContent = completa ? 'Histórico e projeções' : 'Receita com e sem reforma';
                anos = completa ? [...ANOS_HIST, ...intervalo, ...ANOS] : ANOS;
                series = [];
                dados = '';
                nota = 'Valores a preços de 2025. ';
                if (completa) {
                    const totais = historico.map(h => h.total);
                    series.push(linha('ISS + cota do ICMS', azul, totais));
                    dados = tabela('ISS e cota-parte ajustada do ICMS em R$ de 2025', ['Ano', 'ISS', 'Cota ajustada', 'Total'],
                        historico.map(h => [h.ano + h.selo, valor(h.iss == null ? null : h.iss * h.ipca),
                            valor(h.ajustada == null ? null : h.ajustada * h.ipca), valor(h.total)]));
                    nota += 'Até 2025, somam-se o ISS e a cota-parte do ICMS ajustada aos repasses estaduais. ';
                    if (incluir) {
                        const ponte = linha('Estimativas', CORES_PORTAL.estimativa, [...ANOS_HIST.slice(1).map(() => null), totais.at(-1),
                            ...estimativas.map(e => e.total), projecoes[0].sem], [2, 4]);
                        ponte.ponte = true;
                        series.push(ponte);
                        nota += 'A estimativa de 2026 é provisória. Para 2027 e 2028, mantém-se a participação de 2025. ';
                        dados += tabela('Estimativas em R$ de 2025', ['Ano', 'Base de cálculo', 'Total'],
                            estimativas.map(e => [e.ano, e.ano === '2026'
                                ? (m.estimativa_2026.origem === 'rreo' ? 'RREO parcial' : 'Participação estadual de 2025') : 'Participação nacional de 2025', valor(e.total)]));
                    } else nota += temEst ? 'Estimativas de 2026 a 2028 ocultas. ' : 'Sem estimativas de 2026 a 2028 por falta de uma base confiável em 2025. ';

                } else nota += 'A distância entre as linhas indica o ganho ou a perda com a reforma em cada ano.';
                const trajetoria = k => anos.map(a => projecoes.find(p => p.ano === a)?.[k] ?? null);
                const com = trajetoria('com');
                if (incluir) com[anos.indexOf('2028')] = estimativas.at(-1).total;
                const reformada = linha('Com reforma', CORES_PORTAL.com, com);
                if (incluir) reformada.segment = {borderDash: c => anos[c.p0DataIndex] === '2028' ? [2, 4] : undefined};
                series.push(reformada, linha('Sem reforma', CORES_PORTAL.sem, trajetoria('sem'), [7, 4]));
                dados += tabela('Projeções em R$ de 2025', ['Ano', 'Com reforma', 'Sem reforma', 'Ganho ou perda'],
                    projecoes.map(p => [p.ano, valor(p.com), valor(p.sem), assinado(p.efeito)]));
            }
            if (modo !== 'reforma') {
                if (historico.some(h => h.total == null)) nota += ' O traço na tabela indica dado indisponível.';
                nota += ' Fonte histórica: Siconfi/STN.' + fontes;
            }
            $('notaSerie').textContent = nota;
            $('fonteSerie').textContent = (individual && nominal ? 'Valores nominais.' : 'Preços de 2025.') + (modo === 'reforma' ? ' Projeções do modelo.' : ' Fonte: Siconfi/STN' + (completa ? ` até 2025; ${incluir ? 'estimativas e ' : ''}projeções do modelo.` : '.'));
            $('dadosSerie').innerHTML = dados;
            $('dadosSerie').querySelectorAll('table').forEach(rotularTabela);
            principal?.destroy();
            principal = desenhar('Serie', anos, series, ano, escolher);
        }

        function atualizarSeguro() {
            if (!$('modoSeguro')) return;
            const series = repasse
                ? [linha('Repasse bruto', CORES_PORTAL.seguroClaro, projecoes.map(p => p.bruto)), linha('Repasse líquido', CORES_PORTAL.seguro, projecoes.map(p => p.liquido))]
                : [porSinal(linha('Com repasse', CORES_PORTAL.apoio, projecoes.map(p => p.efeito)), ''), porSinal(linha('Sem repasse', '#b9bec9', projecoes.map(p => p.semRepasse)), '66')];
            $('notaSeguro').textContent = (repasse
                ? 'A contribuição ao Comitê Gestor do IBS é deduzida do repasse bruto. O valor líquido integra a receita com reforma.'
                : 'As barras azuis mostram ganho e as vermelhas, perda, em relação ao cenário sem reforma no mesmo ano. O tom cheio inclui o repasse líquido, e o tom claro o exclui, mantidas as demais regras de repartição.') + ' Valores a preços de 2025.';
            compensacao?.destroy();
            compensacao = desenhar('Seguro', ANOS, series, ano, escolher, true);
        }

        function selecionar(a) {
            ano = a;
            for (const g of [principal, compensacao]) if (g) { g.anoSel = ano; g.draw(); }
            if (!$('anoSeguro')) return;
            $('anoSeguro').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.value === ano));
            const p = projecoes.find(p => p.ano === ano);
            const resultado = v => Math.abs(v) < .005 ? 'R$ 0' : (v > 0 ? '+' : '') + fmtMoneyFino(v);
            const receitas = ano === '2033' ? 'de IBS' : 'de ISS, cota-parte do ICMS e IBS';
            $('resultadoSeguro').innerHTML = p.liquido > 0
                ? `<dl class="cenarios tres"><div><dt>Repasse líquido em ${ano}</dt><dd>${fmtMoneyFino(p.liquido)}</dd><dd class="cen-sub">${percentual(p.parcela)} da receita ${receitas}</dd></div>
                    <div><dt>Ganho ou perda com o repasse</dt><dd>${resultado(p.efeito)}</dd></div>
                    <div><dt>Ganho ou perda sem o repasse</dt><dd>${resultado(p.semRepasse)}</dd></div></dl>`
                : `Em ${ano}, a simulação não prevê repasse para o município. Os dois resultados coincidem.`;
        }

        function controle(id, mudar) {
            const grupo = $(id);
            grupo.querySelectorAll('button').forEach(b => b.addEventListener('click', () => {
                grupo.querySelectorAll('button').forEach(x => {
                    x.setAttribute('aria-pressed', x === b);
                    x.classList.toggle('active', x === b);
                });
                mudar(b.value);
            }));
        }
        controle('modoSerie', v => { modo = v; atualizarSerie(); });
        controle('precosSerie', v => { nominal = v === 'nominal'; atualizarSerie(); });
        $('incluirEst').addEventListener('change', atualizarSerie);
        if ($('anoSeguro')) {
            $('anoSeguro').querySelectorAll('button').forEach(b => b.addEventListener('click', () => escolher(b.value)));
            controle('modoSeguro', v => { repasse = v === 'repasse'; atualizarSeguro(); });
            $('dadosSeguro').innerHTML = tabela('Repasses em R$ de 2025 e participação do valor líquido na receita com reforma',
                ['Ano', 'Bruto', 'Contribuição ao CGIBS', 'Líquido', 'Participação'],
                projecoes.map(p => [p.ano, valor(p.bruto), valor(p.bruto - p.liquido), valor(p.liquido), percentual(p.parcela)]))
                + tabela('Diferença em relação ao cenário sem reforma em R$ de 2025', ['Ano', 'Com repasse', 'Sem repasse'],
                    projecoes.map(p => [p.ano, assinado(p.efeito), assinado(p.semRepasse)]));
            $('dadosSeguro').querySelectorAll('table').forEach(rotularTabela);
        }
        return {selecionar, graficos() { atualizarSerie(); atualizarSeguro(); },
            destruir() { principal?.destroy(); compensacao?.destroy(); }};
    }
    return {painel, seguro, iniciar, preparar};
}
