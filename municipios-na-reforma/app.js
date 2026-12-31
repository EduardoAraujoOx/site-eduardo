/* Municípios na Reforma.
   Lê os mesmos JSONs do painel da reforma tributária (/data/), de modo que qualquer
   melhoria metodológica regenerada em data/ aparece aqui no mesmo deploy. Nenhum
   número de resultado é escrito à mão neste arquivo. */
(function () {
'use strict';

/* ── CONFIGURAÇÃO COMERCIAL: preencher antes da campanha ─────────────────── */
const CONFIG = {
    whatsapp: '5527988361923',   // somente dígitos com DDI e DDD, ex.: '5527999999999'
    email: 'fale@municipiosnareforma.com.br',
    gaId: 'G-JYFYHLBRP9', // ID público do GA4. A coleta só começa na produção, após consentimento.
    razaoSocial: '59.747.635 EDUARDO REIS ARAUJO', // controlador dos dados, exibido na política de privacidade
    cnpj: '59.747.635/0001-08',
    sensibilidade: false   // painel "Quanto este resultado depende das hipóteses?" na ficha; adiado, mude para true para reativar
};

const ANOS = ['2029', '2030', '2031', '2032', '2033'];
const ANOS_HIST = ['2019', '2020', '2021', '2022', '2023', '2024', '2025'];
const NOMES_UF = {AC:'Acre',AL:'Alagoas',AM:'Amazonas',AP:'Amapá',BA:'Bahia',CE:'Ceará',DF:'Distrito Federal',ES:'Espírito Santo',GO:'Goiás',MA:'Maranhão',MG:'Minas Gerais',MS:'Mato Grosso do Sul',MT:'Mato Grosso',PA:'Pará',PB:'Paraíba',PE:'Pernambuco',PI:'Piauí',PR:'Paraná',RJ:'Rio de Janeiro',RN:'Rio Grande do Norte',RO:'Rondônia',RR:'Roraima',RS:'Rio Grande do Sul',SC:'Santa Catarina',SE:'Sergipe',SP:'São Paulo',TO:'Tocantins'};
const UF_POR_PREFIXO = {'11':'RO','12':'AC','13':'AM','14':'RR','15':'PA','16':'AP','17':'TO','21':'MA','22':'PI','23':'CE','24':'RN','25':'PB','26':'PE','27':'AL','28':'SE','29':'BA','31':'MG','32':'ES','33':'RJ','35':'SP','41':'PR','42':'SC','43':'RS','50':'MS','51':'MT','52':'GO','53':'DF'};

/* Municípios: sete faixas fixas, as mesmas do painel. A variação vai de −74% a +265%, e num
   degradê contínuo a cauda achataria a cor de quase todos perto do meio. */
const CLASSES = [
    {ate: -30, cor: '#9c2222', rotulo: 'Abaixo de −30%'},
    {ate: -15, cor: '#c9524f', rotulo: '−30% a −15%'},
    {ate: -5, cor: '#e08a88', rotulo: '−15% a −5%'},
    {ate: 5, cor: '#f0efec', rotulo: '−5% a +5%'},
    {ate: 15, cor: '#7cafec', rotulo: '+5% a +15%'},
    {ate: 30, cor: '#4a8ce0', rotulo: '+15% a +30%'},
    {ate: Infinity, cor: '#1c5cab', rotulo: '+30% ou mais'}
];
const COR_RESSALVA = '#b9bec2', COR_SEM_ESFERA = '#e8ecef', ROTULO_RESSALVA = 'Base de 2025 com ressalva';
/* Estados: escala contínua divergente, vermelho ↔ cinza ↔ azul, centrada em zero. */
const COR_NEG = CORES_PORTAL.perda, COR_MEIO = '#f0efec', COR_POS = CORES_PORTAL.ganho;

/* ── formatação (mesmas regras do painel) ── */
const fmtPct = v => {
    if (v == null || !isFinite(v)) return '—';
    const p = Math.round(v * 1000) / 10;                  // o sinal sai do valor já arredondado
    return (p > 0 ? '+' : p < 0 ? '−' : '') + Math.abs(p).toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1}) + '%';
};
const fmtPctSimples = v => Math.round(v * 100).toLocaleString('pt-BR') + '%';
const fmtPctPlain = (v, dec) => v == null ? '—' : v.toLocaleString('pt-BR', {maximumFractionDigits: dec == null ? 4 : dec}) + '%';
const clsSinal = v => v == null ? '' : v < -0.0005 ? 'neg' : v > 0.0005 ? 'pos' : '';
function fmtMoney(v) {
    if (v == null || !isFinite(v)) return '—';
    const a = Math.abs(v), s = v < 0 ? '−' : '';
    if (a >= 1e9) return s + 'R$ ' + (a / 1e9).toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1}) + ' bi';
    if (a >= 1e6) return s + 'R$ ' + (a / 1e6).toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1}) + ' mi';
    if (a >= 1e3) return s + 'R$ ' + Math.round(a / 1e3).toLocaleString('pt-BR') + ' mil';
    return s + 'R$ ' + Math.round(a).toLocaleString('pt-BR');
}
/* Valores lado a lado (2025, 2033 sem e com a reforma): duas casas em bilhões, para que 1,96 e 2,04 não virem "2,0" e "2,0". */
function fmtMoneyFino(v) {
    if (v != null && isFinite(v) && Math.abs(v) >= 1e9) return (v < 0 ? '−' : '') + 'R$ ' + (Math.abs(v) / 1e9).toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2}) + ' bi';
    return fmtMoney(v);
}
const fmtInt = v => Math.round(v).toLocaleString('pt-BR');
const norm = s => (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const getJSON = url => fetch(url).then(r => { if (!r.ok) throw new Error(url + ' ' + r.status); return r.json(); });

function classeDe(m) {
    if (!m) return null;
    if (m.r) return {cor: COR_RESSALVA, rotulo: ROTULO_RESSALVA};
    const p = m.v * 100;
    return CLASSES.find(c => p < c.ate) || CLASSES[CLASSES.length - 1];
}

/* ── medição da campanha (GA4 opcional) ── */
function track(evento, params) {
    if (window.MnrMedicao) window.MnrMedicao.registrar(evento, params);
}
if (window.MnrMedicao) window.MnrMedicao.iniciar(CONFIG.gaId);

/* ── estado ── */
let LISTA = [], POR_COD = {}, RESULT = null, NAC = null, AGG = {};
const SeriesMunicipais = criarSeriesMunicipais({ANOS, ANOS_HIST, $, seloAno, origemAnosTxt, fmtMoneyFino, rotularTabela});
const FichaResumo = criarFichaResumo({fmtPct, fmtMoney, fmtMoneyFino, fmtInt, clsSinal, esc, $});
let seriesFicha = null, GTRAJ = null;
let ESCOPO = 'BR', NIVEL = 'uf', ATUAL = null, MAPA = null, MINI = null, graficos = [];
const MEMO = {cod: null, secao: 'historico'};
const RANK = {}, DADOS_UF = {};
let LOCAL = null, MAPA_DESTAQUE = null;
let UF_VISITANTE = null, RANK_UF = null, RANK_ORDEM = 'pct', RANK_PEQ = false;
const RANK_MAIS = {perdas: false, ganhos: false};
const CACHE_UF = new Map(), CACHE_MEMO = new Map();
let MEMO_NAC = null;
let REF_NAC = null;   // total nacional de 2025 e fator de ajuste de cada ano (índice da base)
const GEO = {muni: null, uf: null, promessa: null, promessaUF: null};

/* Cada troca de tela gera uma entrada. Ajustes na mesma consulta atualizam a entrada atual. */
let restaurando = false;
let anoFicha = '2033', origemFicha = null;
function rotaFicha(cod, ano) {
    return '?m=' + cod + (ano === '2033' ? '' : '&ano=' + ano);
}
function registrarTela(v, substituir = false) {
    if (restaurando) return;
    const url = new URL(location.href);
    const q = url.searchParams;
    url.hash = '';
    for (const chave of ['m', 'ano', 'aba', 'uf', 'ordem', 'peq', 'secao']) q.delete(chave);
    if (v === 'municipio' && ATUAL) {
        q.set('m', ATUAL);
        if (anoFicha !== '2033') q.set('ano', anoFicha);
    } else if (v !== 'visao-geral') {
        q.set('aba', v);
        if (v === 'rankings') {
            const uf = ufDoRanking();
            if (uf != null) q.set('uf', uf);
            if (RANK_ORDEM === 'rs') q.set('ordem', 'rs');
            if (RANK_PEQ) q.set('peq', '1');
        }
        if (v === 'memoria' && MEMO.cod) {
            q.set('m', MEMO.cod);
            q.set('secao', MEMO.secao);
        }
    }
    if (url.href !== location.href) {
        if (substituir) history.replaceState(null, '', url);
        else history.pushState(null, '', url);
    }
}

function restaurarTela() {
    const q = new URLSearchParams(location.search);
    const cod = q.get('m');
    const aba = q.get('aba');
    restaurando = true;
    try {
        if (cod && Object.hasOwn(POR_COD, cod) && aba !== 'memoria') {
            abrirMunicipio(cod, {ano: q.get('ano')});
            return;
        }
        if (aba === 'rankings') {
            const uf = q.get('uf');
            RANK_UF = uf === '' || Object.hasOwn(NOMES_UF, uf) ? uf : null;
            RANK_ORDEM = q.get('ordem') === 'rs' ? 'rs' : 'pct';
            RANK_PEQ = q.get('peq') === '1';
            $('rankPeq').checked = RANK_PEQ;
            document.querySelectorAll('#rankOrdem button').forEach(b => b.classList.toggle('active', b.dataset.ordem === RANK_ORDEM));
        }
        if (aba === 'memoria' && cod && Object.hasOwn(POR_COD, cod)) {
            const secao = Array.from($('memoAbas').querySelectorAll('button')).find(b => b.dataset.secao === q.get('secao'));
            abrirMemoria(cod, secao ? secao.dataset.secao : 'historico');
            return;
        }
        const botao = Array.from(document.querySelectorAll('.tab-btn')).find(b => b.dataset.view === aba);
        if (botao) botao.click();
        else mostrarVisao(aba === 'privacidade' ? aba : 'visao-geral');
    } finally { restaurando = false; }
}

/* ── abas ── */
function mostrarVisao(v, substituir) {
    registrarTela(v, substituir);
    document.querySelectorAll('.view').forEach(s => s.classList.toggle('active', s.id === 'view-' + v));
    document.querySelectorAll('.tab-btn').forEach(b => {
        const on = b.dataset.view === v;
        b.classList.toggle('active', on);
        if (on) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current');
    });
    const dentro = !!document.querySelector('.tab-mais-lista .tab-btn.active');         // aba aberta está no menu "Mais"
    $('tabMais').classList.toggle('active', dentro);
    fecharMais();
    const ativa = document.querySelector('.tab-btn.active');
    if ($('navAtual')) $('navAtual').textContent = ativa ? ativa.textContent : 'Privacidade';
    fecharMenu();
    window.scrollTo({top: 0});
}
function fecharMenu() { const n = $('tabnav'); if (n) n.classList.remove('aberto'); const t = $('navToggle'); if (t) t.setAttribute('aria-expanded', 'false'); }
if ($('navToggle')) $('navToggle').addEventListener('click', e => {
    e.stopPropagation();
    const aberto = $('tabnav').classList.toggle('aberto');
    $('navToggle').setAttribute('aria-expanded', aberto ? 'true' : 'false');
});
document.addEventListener('click', e => { if ($('tabnav') && !$('tabnav').contains(e.target)) fecharMenu(); });
function fecharMais() { $('tabMaisBox').classList.remove('aberto'); $('tabMais').setAttribute('aria-expanded', 'false'); }
$('tabMais').addEventListener('click', e => {
    e.stopPropagation();
    const aberto = $('tabMaisBox').classList.toggle('aberto');
    $('tabMais').setAttribute('aria-expanded', aberto ? 'true' : 'false');
});
document.addEventListener('click', e => { if (!$('tabMaisBox').contains(e.target)) fecharMais(); });
document.addEventListener('keydown', e => { if (e.key === 'Escape') fecharMais(); });
document.querySelectorAll('.tab-btn').forEach(b => b.addEventListener('click', () => {
    mostrarVisao(b.dataset.view); if (!restaurando) track('aba', {aba: b.dataset.view});
    if (b.dataset.view === 'municipio') municipioInicial();
    if (b.dataset.view === 'memoria') { memoriaInicial(); renderMemoria(); }
    if (b.dataset.view === 'rankings') renderRankUF();
}));
document.querySelectorAll('[data-ir]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); mostrarVisao(a.dataset.ir); }));
function rolarAte(id) {   // abre o bloco recolhido que contém o destino antes de rolar
    const el = $(id); if (!el) return;
    for (let d = el.closest('details'); d; d = d.parentElement.closest('details')) d.open = true;
    el.scrollIntoView({behavior: 'smooth', block: 'start'});
}
document.querySelectorAll('[data-ancora]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); rolarAte(a.dataset.ancora); }));
/* Observações: abrem junto do botão; no celular, o CSS as prende ao pé da tela. */
document.addEventListener('toggle', e => {
    const o = e.target; if (!o.matches?.('.obs') || e.newState !== 'open') return;
    const b = document.querySelector('.obs-btn[popovertarget="' + o.id + '"]').getBoundingClientRect();
    o.style.left = Math.max(12, Math.min(b.left - 16, document.documentElement.clientWidth - o.offsetWidth - 12)) + scrollX + 'px';
    const abaixo = b.bottom + 8, acima = b.top - 8 - o.offsetHeight, sobra = innerHeight - o.offsetHeight - 12;
    o.style.top = (abaixo <= sobra ? abaixo : acima >= 12 ? acima : Math.max(12, sobra)) + scrollY + 'px';
}, true);
document.addEventListener('click', e => { if (e.target.closest('.obs a')) e.target.closest('.obs').hidePopover?.(); });
window.addEventListener('beforeprint', () => document.querySelectorAll('.view.active .metodo-lista').forEach(d => { if (d.id !== 'listaCorrecoes') d.open = true; }));
document.addEventListener('click', e => {   // link que abre um item recolhido da ficha e rola até ele
    const a = e.target.closest('[data-abrir]'); if (!a) return;
    e.preventDefault();
    const d = $(a.dataset.abrir); if (!d) return;
    d.open = true;
    d.scrollIntoView({behavior: 'smooth', block: 'start'});
});
document.addEventListener('click', e => {   // link de texto que age como a aba (e, se pedido, rola até a seção)
    const a = e.target.closest('[data-tab]'); if (!a) return;
    e.preventDefault();
    const b = document.querySelector('.tab-btn[data-view="' + a.dataset.tab + '"]'); if (b) b.click();
    if (a.dataset.depois) setTimeout(() => rolarAte(a.dataset.depois), 80);
});

/* O link também abre o MP4 diretamente em navegadores sem diálogo nativo. */
const verVideo = $('verVideo'), janelaVideo = $('janelaVideo');
if (verVideo && janelaVideo?.showModal) {
    const video = janelaVideo.querySelector('video');
    verVideo.setAttribute('aria-haspopup', 'dialog');
    verVideo.addEventListener('click', e => {
        if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
        e.preventDefault();
        $('erroVideo').hidden = true;
        janelaVideo.showModal();
        video.src = verVideo.href;
        video.play().catch(() => { /* Os controles permitem iniciar a reprodução manualmente. */ });
    });
    video.addEventListener('error', () => { $('erroVideo').hidden = false; });
    janelaVideo.querySelector('button').addEventListener('click', () => janelaVideo.close());
    janelaVideo.addEventListener('click', e => {
        if (e.target === janelaVideo) janelaVideo.close();
    });
    janelaVideo.addEventListener('close', () => {
        video.pause();
        video.removeAttribute('src');
        video.load();
        janelaVideo.querySelector('details').open = false;
        verVideo.focus({preventScroll: true});
    });
}

/* ── carga ── */
Promise.all([
    getJSON('/data/painel-municipios/index.json'),
    getJSON('/data/resultados-consolidados-ibs.json').catch(() => null),
    getJSON('/data/ibs-projecao-nacional.json').catch(() => null)
]).then(([idx, res, nac]) => iniciar(idx, res, nac))
  .catch(e => { console.error(e); $('dicaBusca').textContent = 'Não foi possível carregar a base de municípios. Atualize a página em instantes.'; });

function iniciar(idx, res, nac) {
    LISTA = Object.entries(idx.municipios).map(([cod, m]) => ({cod, nome: m.nome, uf: m.uf, v: m.v, r: !!m.r, chave: norm(m.nome), alt: m.an ? norm(m.an) : ''}));
    LISTA.forEach(m => { POR_COD[m.cod] = m; });
    RESULT = res; NAC = nac; REF_NAC = idx.referencia_nacional || null;
    const razao = nac._meta?.receita_referencia?.razao_media_pct;
    if (Number.isFinite(razao)) $('razaoPIB').textContent = fmtPctPlain(razao, 2);
    calcularRanks();
    AGG = (res && res.variacao_municipal_por_uf_2033) || {};

    $('mapaUF').innerHTML = '<option value="BR">Brasil</option>' + Object.keys(NOMES_UF)
        .filter(u => LISTA.some(m => m.uf === u))
        .sort((a, b) => NOMES_UF[a].localeCompare(NOMES_UF[b], 'pt-BR'))
        .map(u => `<option value="${u}">${NOMES_UF[u]}</option>`).join('');
    $('mapaUF').addEventListener('change', e => { definirEscopo(e.target.value); track('mapa_uf', {uf: e.target.value}); });
    document.querySelectorAll('#toggleNivel button').forEach(b => b.addEventListener('click', () => definirEscopo('BR', b.dataset.nivel)));
    iniciarLista();
    botoesAtivos('toggleViz', b => b.dataset.viz === 'mapa');
    document.querySelectorAll('#toggleViz button').forEach(b => b.addEventListener('click', () => {
        const tabela = b.dataset.viz === 'tabela';
        botoesAtivos('toggleViz', x => x === b);
        $('mapaWrap').hidden = tabela; $('mapaLegenda').hidden = tabela; $('mapaTabela').hidden = !tabela;
        renderCabecalhoMapa();
        if (!tabela && filtroFaixa) { filtroFaixa = null; paginaLista = 0; renderTabelaMapa(); renderTrilho(); }
    }));

    ativarBusca($('busca'), $('sugestoes'), $('formBusca'), cod => abrirMunicipio(cod), codDoCampo);
    ativarBusca($('buscaMuni'), $('sugestoesMuni'), $('formBuscaMuni'), cod => abrirMunicipio(cod));
    ativarBusca($('buscaMemo'), $('sugestoesMemo'), $('formBuscaMemo'), cod => abrirMemoria(cod));
    $('dicaBusca').textContent = '';
    definirEscopo('BR', 'uf');
    montarRankings();
    document.querySelectorAll('#memoAbas button').forEach(b => b.addEventListener('click', () => { MEMO.secao = b.dataset.secao; renderMemoria(); }));

    const avisoMapa = (ligado, falhou) => {
        const el = $('mapaCarregando');
        el.hidden = !ligado && !falhou;
        el.textContent = falhou ? 'Não foi possível carregar os municípios agora. Tente de novo em instantes.' : 'Carregando os municípios…';
    };
    carregarMalhaUF().then(() => (ESCOPO !== 'BR' || NIVEL === 'muni' || !GEO.uf) ? carregarMalha() : null).then(() => {
        if (!GEO.uf && NIVEL === 'uf') { NIVEL = 'muni'; document.querySelector('#toggleNivel [data-nivel="uf"]').hidden = true; definirEscopo(ESCOPO, 'muni'); }
        MAPA = criarMapa($('mapaSvg'), $('mapaWrap'), $('mapaTip'), {camadaUF: true, todos: true, uf: ESCOPO, nivel: NIVEL, aoEsperar: avisoMapa, aoClicar: cod => abrirMunicipio(cod), aoClicarUF: uf => definirEscopo(uf, 'muni')});
        $('mapaCarregando').hidden = true; $('mapaSvg').removeAttribute('hidden');   // SVGElement não tem a propriedade hidden
        if (ATUAL || MAPA_DESTAQUE) MAPA.destacar(ATUAL || MAPA_DESTAQUE);
        if (UF_VISITANTE) MAPA.destacarUF(UF_VISITANTE);
        // com a primeira tela pronta, a malha municipal vem em segundo plano: a ficha e o nível Municípios já a encontram carregada
        const aquecer = () => { carregarMalha().catch(() => {}); carregarChart().catch(() => {}); };
        if ('requestIdleCallback' in window) requestIdleCallback(aquecer, {timeout: 5000}); else setTimeout(aquecer, 2000);
    }).catch(e => { console.error(e); $('mapaCarregando').textContent = 'O mapa não pôde ser carregado agora. Use a busca por município ou a lista ao lado.'; });

    window.addEventListener('popstate', restaurarTela);
    const consulta = new URLSearchParams(location.search);
    if (consulta.has('m') || consulta.has('aba')) restaurarTela();
    if (!ATUAL) iniciarLocalizacao();
    $('btnLocal').addEventListener('click', () => localizarGPS(false));
}

/* ── escopo e nível do mapa ── */
const nivelAtual = () => ESCOPO === 'BR' ? NIVEL : 'muni';
const noEscopo = () => LISTA.filter(m => ESCOPO === 'BR' || m.uf === ESCOPO);

function definirEscopo(uf, nivel) {
    paginaLista = 0; filtroFaixa = null;
    ESCOPO = uf;
    if (nivel) NIVEL = nivel;
    $('mapaUF').value = uf;
    $('toggleNivel').hidden = uf !== 'BR';
    botoesAtivos('toggleNivel', b => b.dataset.nivel === NIVEL);
    if (MAPA) MAPA.definir(ESCOPO, NIVEL);
    if (uf !== 'BR') municipiosDaUF(uf).catch(() => CACHE_UF.delete(uf));   // alimenta a dica do mapa com R$ e população
    renderCabecalhoMapa(); renderLegenda(); renderTabelaMapa(); renderTrilho(); renderContexto();
}

function renderCabecalhoMapa() {
    const tabela = !$('mapaTabela').hidden;
    const estados = nivelAtual() === 'uf';
    const agregado = AGG[ESCOPO];
    $('tituloMapa').textContent = estados ? 'Receita municipal por estado em 2033' : 'Ganhos e perdas por município em 2033';
    $('subMapa').textContent = estados
        ? 'Variação da receita de ISS e cota-parte do ICMS dos municípios de cada estado, em relação ao cenário sem reforma.'
        : (agregado != null ? 'A receita conjunta dos municípios ' + emUF(ESCOPO) + ' teria variação de ' + fmtPct(agregado) + ' em relação ao cenário sem reforma.' : '') +
          (agregado != null ? '' : 'Variação da receita de ISS e cota-parte do ICMS em relação ao cenário sem reforma.');
    $('mapaSvg').setAttribute('aria-label', $('tituloMapa').textContent + '. Consulte os valores na lista ou na tabela.');
}

function limiteEscala() { return Math.max(0.01, ...Object.values(AGG).filter(v => v != null).map(Math.abs)); }

function renderLegenda() {
    const alvo = $('mapaLegenda');
    if (nivelAtual() === 'uf') {
        const m = limiteEscala();
        alvo.innerHTML = `<div class="escala"><div class="escala-barra" aria-hidden="true"></div>
            <div class="escala-ticks" aria-hidden="true"><span>Perda de ${fmtPct(m).replace('+', '')}</span><span>0</span><span>Ganho de ${fmtPct(m).replace('+', '')}</span></div>
            <p class="sr-only">O vermelho indica perda e o azul, ganho. Quanto mais intensa a cor, maior a variação percentual.</p></div>`;
        return;
    }
    const escopo = noEscopo(), cont = {};
    escopo.forEach(x => { const c = classeDe(x); cont[c.rotulo] = (cont[c.rotulo] || 0) + 1; });
    const itens = CLASSES.map(c => [c.cor, c.rotulo]).concat([[COR_RESSALVA, ROTULO_RESSALVA]]);
    alvo.innerHTML = '<ul class="legenda">' + itens.map(([cor, rot]) => `<li><i style="background:${cor}"></i>${rot} <b>${fmtInt(cont[rot] || 0)}</b></li>`).join('') + '</ul>';
}

function linhasUF() {
    return Object.keys(NOMES_UF).filter(u => LISTA.some(m => m.uf === u)).map(u => {
        const c = contagemUF(u);
        return {uf: u, v: AGG[u] != null ? AGG[u] : null, perdem: c.perdem, n: c.n, total: c.total};
    }).sort((a, b) => (b.v != null && a.v != null) ? b.v - a.v : (b.perdem / b.n) - (a.perdem / a.n));
}

/* Contagens: o total é o de municípios do estado; as posições e a contagem de quem perde usam os que têm base de 2025 (ver a metodologia). */
const CONT_UF = {};      // por estado: quantos municípios, quantos têm base de 2025 e quantos perdem (a lista não muda depois de carregada)
function contagemUF(uf) {
    if (!CONT_UF[uf]) {
        const doEstado = LISTA.filter(m => m.uf === uf), ok = doEstado.filter(m => !m.r);
        CONT_UF[uf] = {total: doEstado.length, n: ok.length, perdem: ok.filter(m => m.v < 0).length};
    }
    return CONT_UF[uf];
}
const totalUF = uf => contagemUF(uf).total;
function txtPerdem(l) {
    return `${fmtInt(l.perdem)} de ${fmtInt(l.n)} municípios perdem`;
}

// Preserva os títulos das colunas quando cada registro passa a ocupar mais de uma linha.
function rotularTabela(tabela) {
    const titulos = Array.from(tabela.tHead.rows[0].cells, th => th.textContent);
    for (const linha of tabela.tBodies[0].rows) {
        if (linha.cells.length !== titulos.length) continue;
        const nome = linha.querySelector('td.nome');
        if (nome && linha.classList.contains('clicavel')) {
            const botao = document.createElement('button');
            botao.type = 'button';
            botao.className = 'abrir-linha';
            botao.textContent = nome.textContent;
            nome.replaceChildren(botao);
        }
        for (const celula of linha.cells) celula.dataset.rotulo = titulos[celula.cellIndex];
    }
    tabela.classList.add('adaptavel');
}

function renderTabelaMapa() {
    const alvo = $('mapaTabela');
    if (nivelAtual() === 'uf') {
        alvo.innerHTML = `<table class="dados"><thead><tr><th>Estado</th><th>Municípios</th><th>Perdem em 2033</th><th>Variação agregada</th></tr></thead><tbody>`
            + linhasUF().map(l => `<tr class="clicavel" data-uf="${l.uf}"><td class="nome">${NOMES_UF[l.uf]}</td><td>${fmtInt(l.total)}</td><td>${fmtInt(l.perdem)} de ${fmtInt(l.n)} (${fmtPctSimples(l.perdem / l.n)})</td><td class="${clsSinal(l.v)}">${fmtPct(l.v)}</td></tr>`).join('') + '</tbody></table>';
        rotularTabela(alvo.querySelector('table'));
        alvo.querySelectorAll('tr[data-uf]').forEach(tr => tr.addEventListener('click', () => definirEscopo(tr.dataset.uf, 'muni')));
        return;
    }
    const escopo = noEscopo(), cont = {};
    escopo.forEach(x => { const c = classeDe(x); cont[c.rotulo] = (cont[c.rotulo] || 0) + 1; });
    const itens = CLASSES.map(c => [c.cor, c.rotulo]).concat([[COR_RESSALVA, ROTULO_RESSALVA]]);
    alvo.innerHTML = `<table class="dados"><thead><tr><th>Faixa de variação em 2033</th><th>Municípios</th><th>Do total</th></tr></thead><tbody>`
        + itens.map(([cor, rot]) => `<tr><td class="nome"><i style="background:${cor};display:inline-block;width:.9rem;height:.7rem;border:1px solid rgba(0,0,0,.12);margin-right:.5rem"></i>${cont[rot] ? `<button type="button" class="link-btn" data-faixa="${rot}" aria-pressed="false">${rot}</button>` : rot}</td><td>${fmtInt(cont[rot] || 0)}</td><td>${fmtPctSimples((cont[rot] || 0) / escopo.length)}</td></tr>`).join('') + '</tbody></table>';
    rotularTabela(alvo.querySelector('table'));
    alvo.querySelectorAll('[data-faixa]').forEach(b => b.addEventListener('click', () => filtrarFaixa(filtroFaixa === b.dataset.faixa ? null : b.dataset.faixa)));
}

/* O mapa e a tabela usam o mesmo recorte. A faixa limita só a lista de municípios. */
let paginaLista = 0, filtroFaixa = null, perdasPrimeiro = false;
function botoesAtivos(id, ativo) {
    $(id).querySelectorAll('button').forEach(b => {
        const ligado = ativo(b);
        b.classList.toggle('active', ligado);
        b.setAttribute('aria-pressed', ligado);
    });
}
function iniciarLista() {
    $('ordemMapa').querySelectorAll('button').forEach(b => b.addEventListener('click', () => {
        perdasPrimeiro = b.value === 'perdas';
        botoesAtivos('ordemMapa', x => x === b);
        paginaLista = 0;
        renderTrilho();
    }));
    $('paginaAntes').addEventListener('click', () => { paginaLista--; renderTrilho(); });
    $('paginaDepois').addEventListener('click', () => { paginaLista++; renderTrilho(); });
    $('faixaAtiva').querySelector('button').addEventListener('click', () => filtrarFaixa(null));
}

function filtrarFaixa(rotulo) {
    filtroFaixa = rotulo;
    paginaLista = 0;
    renderTrilho();
    $('mapaTabela').querySelectorAll('[data-faixa]').forEach(b => b.setAttribute('aria-pressed', b.dataset.faixa === rotulo));
    const titulo = $('trilhoHead');
    titulo.focus({preventScroll: true});
    titulo.scrollIntoView({block: 'nearest'});
}

function renderTrilho() {
    const head = $('trilhoHead'), lista = $('trilhoLista');
    const estados = nivelAtual() === 'uf';
    const nacional = ESCOPO === 'BR';
    head.tabIndex = -1;
    head.innerHTML = (nacional ? '' : '<button type="button" id="voltaBR">← Brasil</button>') +
        (estados ? 'Estados' : nacional ? 'Municípios do Brasil' : 'Municípios ' + esc(DE_UF[ESCOPO]));
    if (!nacional) $('voltaBR').addEventListener('click', () => definirEscopo('BR', 'uf'));
    $('faixaAtiva').hidden = !filtroFaixa;
    $('faixaAtiva').querySelector('span').textContent = filtroFaixa || '';
    const itens = estados ? linhasUF() : noEscopo()
        .filter(m => filtroFaixa ? classeDe(m).rotulo === filtroFaixa : !m.r)
        .sort((a, b) => filtroFaixa === ROTULO_RESSALVA ? a.nome.localeCompare(b.nome, 'pt-BR') : b.v - a.v);
    const ressalva = filtroFaixa === ROTULO_RESSALVA;
    $('ordemMapa').hidden = ressalva;
    $('ordemMapa').querySelector('[value=ganhos]').textContent = filtroFaixa ? 'Maior variação' : 'Maiores ganhos';
    $('ordemMapa').querySelector('[value=perdas]').textContent = filtroFaixa ? 'Menor variação' : 'Maiores perdas';
    if (perdasPrimeiro && !ressalva) itens.reverse();
    const limite = 30;
    paginaLista = Math.max(0, Math.min(paginaLista, Math.ceil(itens.length / limite) - 1));
    const inicio = paginaLista * limite, fim = Math.min(inicio + limite, itens.length);
    const max = Math.max(...itens.map(m => Math.abs(m.v || 0)), .01);
    lista.innerHTML = itens.slice(inicio, fim).map((m, i) => {
        const nome = estados ? NOMES_UF[m.uf] : esc(m.nome) + (nacional ? ' · ' + m.uf : '');
        const atributo = estados ? 'data-uf="' + m.uf + '"' : 'data-cod="' + m.cod + '"';
        const classe = clsSinal(m.v);
        const numero = ressalva ? '' : fmtInt(inicio + i + 1);
        return `<button type="button" class="rail-row" ${atributo}>
            <span class="rk">${numero}</span><span class="nm">${nome}${estados ? '<small>' + txtPerdem(m) + '</small>' : ''}</span>
            <span class="vl ${ressalva ? '' : classe}">${ressalva ? 'Ver ficha' : fmtPct(m.v)}</span>
            ${ressalva || !m.v ? '' : `<i class="bar ${classe}" style="width:${Math.abs(m.v) / max * 62}%"></i>`}</button>`;
    }).join('');
    lista.scrollTop = 0;
    lista.querySelectorAll('[data-uf]').forEach(b => b.addEventListener('click', () => {
        definirEscopo(b.dataset.uf, 'muni');
        track('trilho_uf', {uf: b.dataset.uf});
    }));
    lista.querySelectorAll('[data-cod]').forEach(b => b.addEventListener('click', () => {
        track('trilho_municipio', {municipio_codigo: b.dataset.cod});
        abrirMunicipio(b.dataset.cod, {semEscopo: true, origem: b});
    }));
    $('trilhoPaginas').hidden = itens.length <= limite;
    $('trilhoContagem').textContent = `${fmtInt(inicio + 1)}–${fmtInt(fim)} de ${fmtInt(itens.length)}`;
    $('paginaAntes').disabled = inicio === 0;
    $('paginaDepois').disabled = fim === itens.length;
}

function balancoMunicipal(base, nota) {
    const variacoes = base.map(m => m.v).sort((a, b) => a - b);
    const n = variacoes.length;
    if (!n) return '<p>Nenhum município atende aos critérios selecionados.</p>';
    const meio = Math.floor(n / 2);
    const mediana = n % 2 ? variacoes[meio] : (variacoes[meio - 1] + variacoes[meio]) / 2;
    const perdas = variacoes.filter(v => v < 0).length;
    const ganhos = variacoes.filter(v => v > 0).length;
    const iguais = n - perdas - ganhos;
    const parcela = valor => `<small>${fmtPctSimples(valor / n)}</small>`;
    return `<dl><div><dt>Com perda</dt><dd class="neg">${fmtInt(perdas)} ${parcela(perdas)}</dd></div>
        <div><dt>Com ganho</dt><dd class="pos">${fmtInt(ganhos)} ${parcela(ganhos)}</dd></div>
        <div><dt><span class="sr-only">Variação </span>Mediana</dt><dd>${fmtPct(mediana)}</dd></div></dl>
        <div class="proporcao" aria-hidden="true"><i style="width:${perdas / n * 100}%"></i><i style="width:${ganhos / n * 100}%"></i></div>
        <p>${nota}${iguais ? ' Sem variação em ' + fmtInt(iguais) + (iguais === 1 ? ' município.' : ' municípios.') : ''}</p>`;
}

function renderContexto() {
    const escopo = noEscopo(), base = escopo.filter(m => !m.r);
    const total = fmtInt(escopo.length), n = fmtInt(base.length);
    const local = ESCOPO === 'BR' ? 'Brasil' : NOMES_UF[ESCOPO];
    const nota = base.length === escopo.length ? `${local} · ${total} municípios` :
        `${local} · ${n} de ${total} municípios com base válida em 2025`;
    $('contexto').innerHTML = balancoMunicipal(base, nota);
    $('referenciaPais').hidden = ESCOPO !== 'BR';
    if (ESCOPO !== 'BR') return;
    const h = NAC.historico.find(x => Number(x.ano) === 2025);
    const p = NAC.projecao.find(x => Number(x.ano) === 2033);
    $('baseNacional').innerHTML = `<div><dt>ICMS e ISS em 2025</dt><dd>${fmtMoney(h.bolo_nominal)}</dd></div>
        <div><dt>IBS em 2033, a preços de 2025</dt><dd>${fmtMoney(p.ibs_bruto)}</dd></div>
        <div><dt>IBS repartido pelo destino em 2033</dt><dd>${fmtPctPlain(p.ibs_destino_liquido / p.ibs_bruto * 100, 1)}</dd></div>
        <div id="pesoNacional" hidden><dt>Peso do ISS e do ICMS na receita corrente municipal (mediana)</dt><dd></dd></div>`;
    pesoReforma().then(j => {
        const v = j._meta.medianas?.BR?.mediana, alvo = $('pesoNacional');
        if (v && alvo) { alvo.querySelector('dd').textContent = (v * 100).toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1}) + '%'; alvo.hidden = false; }
    });
}

/* ── rankings: dentro do estado, abrindo no estado do visitante ── */
const ufDoRanking = () => RANK_UF ?? ((ATUAL && POR_COD[ATUAL] ? POR_COD[ATUAL].uf : null) || UF_VISITANTE || (ESCOPO !== 'BR' ? ESCOPO : null));

function montarRankings() {
    const ufs = Object.keys(NOMES_UF).filter(u => LISTA.some(m => m.uf === u)).sort((a, b) => NOMES_UF[a].localeCompare(NOMES_UF[b], 'pt-BR'));
    $('rankUF').innerHTML = '<option value="">Escolha um estado</option>' + ufs.map(u => `<option value="${u}">${NOMES_UF[u]}</option>`).join('');
    $('rankUF').addEventListener('change', e => selecionarRankUF(e.target.value));
    document.querySelectorAll('#rankOrdem button').forEach(b => b.addEventListener('click', () => {
        RANK_ORDEM = b.dataset.ordem;
        document.querySelectorAll('#rankOrdem button').forEach(x => x.classList.toggle('active', x === b));
        track('ranking_ordem', {ordem: RANK_ORDEM}); renderRankUF();
    }));
    $('rankPeq').addEventListener('change', e => { RANK_PEQ = e.target.checked; renderRankUF(); });
    $('maisPerdas').addEventListener('click', () => { RANK_MAIS.perdas = !RANK_MAIS.perdas; renderRankUF(); });
    $('maisGanhos').addEventListener('click', () => { RANK_MAIS.ganhos = !RANK_MAIS.ganhos; renderRankUF(); });

    $('tabUF').querySelector('tbody').innerHTML = linhasUF().map((l, i) => `<tr class="clicavel" data-uf="${l.uf}"><td>${i + 1}</td><td class="nome">${NOMES_UF[l.uf]}</td><td>${fmtInt(l.total)}</td><td>${fmtInt(l.perdem)} de ${fmtInt(l.n)} (${fmtPctSimples(l.perdem / l.n)})</td><td class="${clsSinal(l.v)}">${fmtPct(l.v)}</td></tr>`).join('');
    rotularTabela($('tabUF'));
    $('tabUF').querySelectorAll('tr[data-uf]').forEach(tr => tr.addEventListener('click', () => { selecionarRankUF(tr.dataset.uf); window.scrollTo({top: 0, behavior: 'smooth'}); }));
}

function selecionarRankUF(uf) {
    RANK_UF = uf;
    RANK_MAIS.perdas = RANK_MAIS.ganhos = false;
    if (uf) track('ranking_uf', {uf});
    renderRankUF();
}

async function renderRankUF() {
    const uf = ufDoRanking();
    if ($('view-rankings').classList.contains('active')) registrarTela('rankings', true);
    $('rankUF').value = uf || '';
    $('rankTitulo').textContent = uf ? 'Comparar municípios em 2033, ' + emUF(uf) : 'Comparar municípios em 2033';
    $('rankVazio').hidden = !!uf;
    if (!uf || !DADOS_UF[uf]) {
        $('rankBloco').hidden = true;
        $('rankResumo').hidden = true;
        $('rankVazio').textContent = uf ? 'Carregando municípios…' : 'Selecione um estado para consultar as maiores perdas e os maiores ganhos estimados.';
        $('rankVazio').hidden = false;
    }
    if (!uf) return;
    let munis;
    try { munis = await municipiosDaUF(uf); } catch (e) { CACHE_UF.delete(uf); if (ufDoRanking() !== uf) return; $('rankVazio').textContent = 'Não foi possível carregar os municípios deste estado. Tente novamente em instantes.'; $('rankVazio').hidden = false; $('rankBloco').hidden = true; return; }
    if (ufDoRanking() !== uf) return;                         // o usuário já trocou de estado

    $('rankVazio').hidden = true;
    $('rankBloco').hidden = false;
    $('rankResumo').hidden = false;
    const todos = Object.entries(munis).map(([cod, m]) => {
        const cf = m.contrafactual_por_ano['2033'], pos = m.pos_por_ano['2033'];
        return {cod, nome: m.nome, pop: m.pop_media, v: m.variacao_por_ano['2033'], dif: pos - cf, ok: !m.neutro_aproximado && !m.neutro_suspeito && m.cobertura_anos >= 5};
    });
    const base = todos.filter(x => x.ok && (RANK_PEQ || x.pop >= 10000));
    const chave = RANK_ORDEM === 'rs' ? 'dif' : 'v';
    const perdas = base.filter(x => x.dif < 0).sort((a, b) => a[chave] - b[chave]);
    const ganhos = base.filter(x => x.dif > 0).sort((a, b) => b[chave] - a[chave]);

    const tamanho = RANK_PEQ ? '' : ' e população média de 10 mil habitantes ou mais';
    const alcance = base.length === todos.length ? 'Todos os ' + fmtInt(todos.length) : fmtInt(base.length) + ' de ' + fmtInt(todos.length);
    const nota = `${alcance} municípios ${esc(emUF(uf))} entram na comparação. A seleção exige base válida em 2025, pelo menos cinco anos de dados${tamanho}.`;
    $('rankResumo').innerHTML = balancoMunicipal(base, nota);
    const criterio = RANK_ORDEM === 'rs' ? 'em reais por ano' : 'em percentual';
    $('rankCritPerdas').textContent = 'Da maior para a menor perda ' + criterio + '.';
    $('rankCritGanhos').textContent = 'Do maior para o menor ganho ' + criterio + '.';

    const N = 10;
    const linhas = (lista, tudo) => (tudo ? lista : lista.slice(0, N)).map((m, i) => `<tr class="clicavel" data-cod="${m.cod}"><td>${i + 1}</td><td class="nome">${esc(m.nome)}</td><td class="col-pop">${fmtInt(m.pop)}</td><td class="${clsSinal(m.dif)}">${m.dif > 0 ? '+' : ''}${fmtMoney(m.dif)}</td><td class="${clsSinal(m.dif)}">${fmtPct(m.v)}</td></tr>`).join('')
        || '<tr><td colspan="5" class="vazio-td">Nenhum município nesta situação com os critérios atuais.</td></tr>';
    const preenche = (idTab, idBotao, lista, chaveMais) => {
        $(idTab).querySelector('tbody').innerHTML = linhas(lista, RANK_MAIS[chaveMais]);
        rotularTabela($(idTab));
        $(idTab).querySelectorAll('tr[data-cod]').forEach(tr => tr.addEventListener('click', () => { track('ranking_municipio', {municipio_codigo: tr.dataset.cod}); abrirMunicipio(tr.dataset.cod, {origem: tr.querySelector('button'), semEscopo: true}); }));
        const b = $(idBotao);
        b.hidden = lista.length <= N;
        b.textContent = RANK_MAIS[chaveMais] ? 'Mostrar só os ' + N + ' primeiros' : 'Ver todos os ' + fmtInt(lista.length) + ' municípios';
    };
    preenche('tabPerdas', 'maisPerdas', perdas, 'perdas');
    preenche('tabGanhos', 'maisGanhos', ganhos, 'ganhos');
}

/* ── busca (padrão combobox), reaproveitada nas abas ── */
/* Município que o campo de busca da visão geral já traz escrito: o que está aberto na ficha ou o localizado. */
const emUF = uf => DE_UF[uf].replace(/^do /, 'no ').replace(/^da /, 'na ').replace(/^de /, 'em ');
const DE_UF = {AC:'do Acre',AL:'de Alagoas',AM:'do Amazonas',AP:'do Amapá',BA:'da Bahia',CE:'do Ceará',DF:'do Distrito Federal',ES:'do Espírito Santo',GO:'de Goiás',MA:'do Maranhão',MG:'de Minas Gerais',MS:'de Mato Grosso do Sul',MT:'de Mato Grosso',PA:'do Pará',PB:'da Paraíba',PE:'de Pernambuco',PI:'do Piauí',PR:'do Paraná',RJ:'do Rio de Janeiro',RN:'do Rio Grande do Norte',RO:'de Rondônia',RR:'de Roraima',RS:'do Rio Grande do Sul',SC:'de Santa Catarina',SE:'de Sergipe',SP:'de São Paulo',TO:'do Tocantins'};
const rotuloMuni = cod => POR_COD[cod].nome + ' (' + POR_COD[cod].uf + ')';
function codDoCampo(v) {
    const t = v.trim();
    if (ATUAL && t === rotuloMuni(ATUAL)) return ATUAL;
    if (LOCAL && (t === LOCAL.rotulo || t === rotuloMuni(LOCAL.cod) || !t)) return LOCAL.cod;
    return null;
}
function ativarBusca(inp, ul, form, aoEscolher, padrao) {
    inp.disabled = false;
    let sugestoes = [], ativo = -1, fechamento;
    const fechar = () => { ul.hidden = true; inp.setAttribute('aria-expanded', 'false'); inp.removeAttribute('aria-activedescendant'); ativo = -1; };
    const marcar = i => {
        ativo = i;
        [...ul.children].forEach((li, k) => li.setAttribute('aria-selected', k === i ? 'true' : 'false'));
        if (i >= 0) {
            inp.setAttribute('aria-activedescendant', ul.children[i].id);
            ul.children[i].scrollIntoView({block: 'nearest'});
        } else inp.removeAttribute('aria-activedescendant');
    };
    const buscar = () => {
        const mUF = /\(\s*([a-z]{2})\s*\)\s*$/i.exec(inp.value);                      // "Vitória (ES)": o estado entre parênteses filtra, não entra no nome
        const ufFiltro = mUF && NOMES_UF[mUF[1].toUpperCase()] ? mUF[1].toUpperCase() : null;
        const q = norm(ufFiltro ? inp.value.replace(mUF[0], '') : inp.value);
        if (q.length < 2) { sugestoes = []; fechar(); return; }
        const comp = q.split(/\s+/), ufPreferida = ufFiltro || (ESCOPO !== 'BR' ? ESCOPO : UF_VISITANTE);   // entre homônimos, o do estado de quem busca vem primeiro
        sugestoes = LISTA
            .filter(m => !ufFiltro || m.uf === ufFiltro)
            .map(m => {
                const alvo = m.chave + ' ' + m.uf.toLowerCase(), alvoAlt = m.alt ? m.alt + ' ' + m.uf.toLowerCase() : '';      // o nome anterior (SICONFI) também acha o município
                if (!comp.every(c => alvo.includes(c)) && !(alvoAlt && comp.every(c => alvoAlt.includes(c)))) return null;
                return {m, ordem: m.chave === q ? 0 : m.chave.startsWith(q) ? 1 : m.chave.split(' ').some(w => w.startsWith(comp[0])) ? 2 : m.alt && (m.alt === q || m.alt.startsWith(q)) ? 2 : 3};
            })
            .filter(Boolean)
            .sort((a, b) => a.ordem - b.ordem || (b.m.uf === ufPreferida) - (a.m.uf === ufPreferida) || a.m.nome.localeCompare(b.m.nome, 'pt-BR'))
            .slice(0, 8).map(x => x.m);
        ul.innerHTML = sugestoes.length
            ? sugestoes.map((m, i) => `<li role="option" id="${ul.id}-${i}" data-cod="${m.cod}" aria-selected="false">${esc(m.nome)}<small>${m.uf}</small></li>`).join('')
            : '<li class="vazio-li" role="option" aria-disabled="true">Nenhum município encontrado. Confira a grafia.</li>';
        ul.hidden = false; inp.setAttribute('aria-expanded', 'true'); ativo = -1;
    };
    const escolher = cod => {
        fechar();
        track('busca_municipio', {municipio_codigo: cod, uf: POR_COD[cod].uf});
        aoEscolher(cod);
    };
    inp.addEventListener('input', buscar);
    inp.addEventListener('keydown', e => {
        if (ul.hidden) return;
        if (e.key === 'ArrowDown') { e.preventDefault(); marcar(Math.min(ativo + 1, sugestoes.length - 1)); }
        else if (e.key === 'ArrowUp') { e.preventDefault(); marcar(Math.max(ativo - 1, 0)); }
        else if (e.key === 'Escape') { fechar(); }
    });
    ul.addEventListener('mousedown', e => {                // mousedown: o clique chega antes do blur do campo
        const li = e.target.closest('li[data-cod]');
        if (li) { e.preventDefault(); escolher(li.dataset.cod); }
    });
    // Um retorno rápido ao campo não deve fechar as novas sugestões.
    inp.addEventListener('focus', () => clearTimeout(fechamento));
    inp.addEventListener('blur', () => { fechamento = setTimeout(fechar, 120); });
    form.addEventListener('submit', e => {
        e.preventDefault();
        const cod = padrao && ativo < 0 && padrao(inp.value);       // campo ainda com o município localizado: é esse mesmo
        if (cod) { escolher(cod); return; }
        if (ativo < 0) buscar();
        const alvo = sugestoes[ativo >= 0 ? ativo : 0];
        if (alvo) escolher(alvo.cod);
    });
}

/* ── dica do município: mesmo molde da dica do estado (nome, número, contexto, posição, convite) ── */
const POS_BR = {};
let N_BR = 0;
function calcularRanks() {
    const porUF = {}, ok = LISTA.filter(m => !m.r);
    ok.forEach(m => (porUF[m.uf] = porUF[m.uf] || []).push(m));
    Object.values(porUF).forEach(arr => { arr.sort((a, b) => b.v - a.v); arr.forEach((m, i) => { RANK[m.cod] = {pos: i + 1, n: arr.length}; }); });
    ok.slice().sort((a, b) => b.v - a.v).forEach((m, i) => { POS_BR[m.cod] = i + 1; });
    N_BR = ok.length;
}

function tipMunicipio(m) {
    if (m.r) return `<b>${esc(m.nome)} · ${m.uf}</b><small>Sem estimativa: não há base de 2025 utilizável (ver a metodologia).</small><em>Clique para ver a ficha →</em>`;
    const d = DADOS_UF[m.uf] && DADOS_UF[m.uf][m.cod];
    const dif = d ? d.pos_por_ano['2033'] - d.contrafactual_por_ano['2033'] : null;
    const rk = RANK[m.cod];
    return `<b>${esc(m.nome)} · ${m.uf}</b><span class="v ${clsSinal(m.v)}">${fmtPct(m.v)}</span><small>em relação à receita de ISS e cota-parte do ICMS projetada para 2033 sem a reforma</small>`
        + (d ? `<small>${fmtMoney(Math.abs(dif))} por ano ${dif < 0 ? 'a menos' : 'a mais'} · ${fmtInt(d.pop_media)} habitantes</small>` : '')
        + (rk ? `<small>${fmtInt(rk.pos)}º entre ${fmtInt(rk.n)} municípios de ${m.uf} com base de 2025${totalUF(m.uf) > rk.n ? ' (de ' + fmtInt(totalUF(m.uf)) + ')' : ''}</small>` : '')
        + '<em>Clique para ver a ficha →</em>';
}

/* ── abertura no município de quem chega ──
   Três fontes, da mais à menos precisa: localização do navegador (já autorizada, ou pedida
   no botão), e estimativa pela conexão (/api/geo, só na Vercel). A localização do navegador
   é resolvida aqui mesmo, contra a malha municipal, sem enviar coordenadas a ninguém.
   A sugestão nunca abre a ficha sozinha: leva o mapa à UF, contorna o município e deixa o nome dele no campo de busca. */
function definirUFVisitante(uf) {
    UF_VISITANTE = uf;
    if (MAPA) MAPA.destacarUF(uf);
    if (!RANK_UF && $('view-rankings').classList.contains('active')) renderRankUF();
}

function iniciarLocalizacao() {
    const viaConexao = () => getJSON('/api/geo').then(g => {
        if (!g || g.country !== 'BR' || !g.city) return;
        const alvo = norm(g.city), achados = LISTA.filter(m => m.uf === g.uf && (m.chave === alvo || m.alt === alvo));
        if (NOMES_UF[g.uf]) definirUFVisitante(g.uf);
        if (achados.length === 1) sugerirLocal(achados[0].cod, 'conexao');
    }).catch(() => { /* fora da Vercel não há estimativa: tudo certo */ });
    try {
        if (navigator.permissions && navigator.geolocation) {
            navigator.permissions.query({name: 'geolocation'}).then(r => { if (r.state === 'granted') localizarGPS(true); else viaConexao(); }).catch(viaConexao);
        } else viaConexao();
    } catch (e) { viaConexao(); }
}

function localizarGPS(silencioso) {
    const msg = t => { if (!silencioso) $('localMsg').textContent = t; };
    if (!navigator.geolocation) { msg('Seu navegador não informa a localização. Busque pelo nome.'); return; }
    msg('Localizando…');
    navigator.geolocation.getCurrentPosition(pos => {
        carregarMalha().then(() => {
            const cod = municipioNaCoordenada(pos.coords.longitude, pos.coords.latitude);
            if (cod && POR_COD[cod]) { $('localMsg').textContent = ''; sugerirLocal(cod, 'gps'); }
            else msg('Não encontramos um município brasileiro nesse ponto. Busque pelo nome.');
        }).catch(() => msg('O mapa não pôde ser carregado agora. Busque pelo nome.'));
    }, () => msg('Não foi possível obter a localização. Busque pelo nome.'), {timeout: 10000, maximumAge: silencioso ? 600000 : 0});   // clique do usuário pede a posição atual
}

let CAIXAS = null;
function municipioNaCoordenada(lon, lat) {
    if (!CAIXAS) CAIXAS = GEO.muni.features.map(f => {                       // caixa envolvente de cada município, calculada uma vez
        let x0 = 181, x1 = -181, y0 = 91, y1 = -91;
        const varre = c => { if (typeof c[0] === 'number') { if (c[0] < x0) x0 = c[0]; if (c[0] > x1) x1 = c[0]; if (c[1] < y0) y0 = c[1]; if (c[1] > y1) y1 = c[1]; } else c.forEach(varre); };
        varre(f.geometry.coordinates);
        return [x0, y0, x1, y1];
    });
    const feats = GEO.muni.features;
    for (let i = 0; i < feats.length; i++) {
        const b = CAIXAS[i];
        if (lon < b[0] || lon > b[2] || lat < b[1] || lat > b[3]) continue;
        if (d3.geoContains(feats[i], [lon, lat])) return feats[i].properties.cod;
    }
    return null;
}

function sugerirLocal(cod, origem) {
    if (ATUAL || (LOCAL && LOCAL.origem === 'gps' && origem !== 'gps')) return;      // quem já escolheu um município, ou já tem posição precisa, não é atropelado
    const m = POR_COD[cod];
    definirUFVisitante(m.uf);
    const anterior = LOCAL && LOCAL.rotulo;                                        // a posição precisa do GPS substitui a estimativa pela conexão
    LOCAL = {cod, origem};
    MAPA_DESTAQUE = cod;
    if (MAPA) MAPA.destacar(cod);                                                  // o mapa continua no Brasil; o município fica marcado para quando o usuário abrir o estado
    track('local_sugerido', {origem, municipio_codigo: cod, uf: m.uf});
    LOCAL.rotulo = m.nome;                                                         // o campo de busca já abre com o município; quem mora em outro digita por cima
    const campo = $('busca');
    if (!campo.value || campo.value === anterior) campo.value = m.nome;
}

/* A aba Município nunca abre vazia: usa o município localizado; sem cidade, a capital do estado estimado. */
const CAPITAIS = {AC:'1200401',AL:'2704302',AM:'1302603',AP:'1600303',BA:'2927408',CE:'2304400',ES:'3205309',GO:'5208707',MA:'2111300',MG:'3106200',MS:'5002704',MT:'5103403',PA:'1501402',PB:'2507507',PE:'2611606',PI:'2211001',PR:'4106902',RJ:'3304557',RN:'2408102',RO:'1100205',RR:'1400100',RS:'4314902',SC:'4205407',SE:'2800308',SP:'3550308',TO:'1721000'};
function municipioInicial() {
    if (ATUAL) return;
    const cod = LOCAL ? LOCAL.cod : (UF_VISITANTE && CAPITAIS[UF_VISITANTE]);
    if (cod && POR_COD[cod]) abrirMunicipio(cod, {semEscopo: true, substituir: true});
}

$('busca').addEventListener('focus', e => { if (LOCAL && e.target.value === LOCAL.rotulo) e.target.select(); });

/* ── mapa ── */
/* A malha de estados é pequena (cerca de 45 KB) e basta para a primeira tela. A municipal (cerca de 600 KB, 5,6 mil polígonos)
   só é pedida quando alguma vista precisa dela: estado aberto, nível Municípios, localização ou minimapa da ficha. */
let CHART_PROMESSA = null;
function carregarChart() {
    if (typeof Chart !== 'undefined') return Promise.resolve();
    if (!CHART_PROMESSA) CHART_PROMESSA = new Promise((ok, falha) => {
        const sc = document.createElement('script');
        sc.src = 'vendor/chart-4.4.4.umd.min.js';
        sc.onload = ok;
        sc.onerror = () => { CHART_PROMESSA = null; falha(new Error('Chart.js indisponível')); };
        document.head.appendChild(sc);
    });
    return CHART_PROMESSA;
}
function carregarMalhaUF() {
    if (GEO.promessaUF) return GEO.promessaUF;
    if (typeof d3 === 'undefined') return Promise.reject(new Error('d3 indisponível'));
    GEO.promessaUF = getJSON('/data/malha-uf.json').catch(() => null).then(uf => { GEO.uf = uf; });
    GEO.promessaUF.catch(() => { GEO.promessaUF = null; });
    return GEO.promessaUF;
}
function carregarMalha() {
    if (GEO.promessa) return GEO.promessa;
    if (typeof d3 === 'undefined') return Promise.reject(new Error('d3 indisponível'));
    GEO.promessa = Promise.all([getJSON('/data/malha-municipios.json'), carregarMalhaUF()]).then(([muni]) => {
        muni.features.forEach(f => { f.properties.uf = UF_POR_PREFIXO[f.properties.cod.slice(0, 2)]; });
        GEO.muni = muni;
    });
    GEO.promessa.catch(() => { GEO.promessa = null; });
    return GEO.promessa;
}

function luminancia(hex) {
    const c = d3.color(hex); const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
}

/* Um mapa independente por instância: o principal (estados e municípios) e o minimapa da ficha (só a UF). */
function criarMapa(svgEl, wrapEl, tipEl, opt) {
    const W = 900;
    const ctl = {uf: null, nivel: null, cod: null};
    const svg = d3.select(svgEl); svg.selectAll('*').remove();
    let feats = null, gMuni = null, paths = null;
    const montarMuni = () => {      // a camada municipal fica por baixo da de estados; só é montada quando a malha já chegou
        if (gMuni) return true;
        if (!GEO.muni) return false;
        feats = opt.todos ? GEO.muni.features : GEO.muni.features.filter(f => f.properties.uf === opt.uf);
        gMuni = svg.insert('g', ':first-child');
        paths = gMuni.selectAll('path').data(feats).enter().append('path')
            .attr('data-cod', d => d.properties.cod)
            .attr('fill', d => { const c = classeDe(POR_COD[d.properties.cod]); return c ? c.cor : COR_SEM_ESFERA; });
        return true;
    };
    montarMuni();

    let gUF = null, pathsUF = null, rotulos = null, escalaUF = null;
    if (opt.camadaUF && GEO.uf) {
        const m = limiteEscala();
        escalaUF = d3.scaleLinear().domain([-m, 0, m]).range([COR_NEG, COR_MEIO, COR_POS]).interpolate(d3.interpolateRgb).clamp(true);
        const corUF = uf => AGG[uf] != null ? escalaUF(AGG[uf]) : COR_SEM_ESFERA;
        gUF = svg.append('g');
        pathsUF = gUF.selectAll('path').data(GEO.uf.features).enter().append('path').attr('class', 'uf')
            .attr('data-uf', d => d.properties.uf).attr('fill', d => corUF(d.properties.uf));
        rotulos = gUF.selectAll('text').data(GEO.uf.features).enter().append('text').attr('class', 'uf-rotulo')
            .text(d => d.properties.uf)
            .attr('fill', d => luminancia(corUF(d.properties.uf)) > 0.32 ? '#062254' : '#fff');
    }

    ctl.definir = (uf, nivel) => {
        const nv = uf === 'BR' ? (gUF ? nivel : 'muni') : 'muni';
        ctl.uf = uf; ctl.nivel = nv;
        if (nv === 'muni' && !montarMuni()) {      // vista municipal antes da malha: carrega e desenha de novo, se a vista não mudou nesse intervalo
            if (opt.aoEsperar) opt.aoEsperar(true);
            carregarMalha().then(() => { if (opt.aoEsperar) opt.aoEsperar(false); if (ctl.uf === uf && ctl.nivel === nv) ctl.definir(uf, nivel); })
                .catch(() => { if (opt.aoEsperar) opt.aoEsperar(false, true); });
            return;
        }
        const visivel = d => uf === 'BR' || d.properties.uf === uf;
        const H = Math.round(W * (nv === 'uf' || uf === 'BR' ? 0.92 : 0.8));
        const alvo = nv === 'uf' ? GEO.uf.features : feats.filter(visivel);
        const proj = d3.geoMercator().fitSize([W, H], {type: 'FeatureCollection', features: alvo});
        const gen = d3.geoPath().projection(proj);
        svg.attr('viewBox', '0 0 ' + W + ' ' + H);
        if (gMuni) gMuni.style('display', nv === 'muni' ? null : 'none');
        if (gUF) gUF.style('display', nv === 'uf' ? null : 'none');
        if (nv === 'muni') paths.style('display', d => visivel(d) ? null : 'none').attr('d', d => visivel(d) ? gen(d) : null);
        else {
            pathsUF.attr('d', gen);
            rotulos.attr('x', d => gen.centroid(d)[0]).attr('y', d => gen.centroid(d)[1]);
        }
        if (ctl.cod) ctl.destacar(ctl.cod);
    };
    ctl.destacarUF = uf => {   // contorna, no mapa do Brasil, o estado de quem chega, sem mudar o que o mapa mostra
        if (!pathsUF) return;
        pathsUF.classed('sua', d => d.properties.uf === uf).filter('.sua').raise();
        rotulos.raise();   // as siglas continuam por cima do contorno
    };
    ctl.destacar = cod => {
        ctl.cod = cod;
        if (!paths) return;      // a camada municipal ainda não existe; o destaque é aplicado quando ela for montada
        paths.classed('sel', false);
        if (cod) paths.filter(d => d.properties.cod === cod).classed('sel', true).raise();
    };

    const toque = window.matchMedia && matchMedia('(pointer: coarse)').matches;
    const alvoDe = el => el && el.tagName === 'path' ? el : null;
    if (!toque) {
        svgEl.addEventListener('mousemove', e => {
            const p = alvoDe(e.target);
            if (!p) { tipEl.classList.remove('on'); return; }
            const cod = p.getAttribute('data-cod'), uf = p.getAttribute('data-uf');
            if (uf) {
                const c = contagemUF(uf);
                tipEl.innerHTML = AGG[uf] == null
                    ? `<b>${esc(NOMES_UF[uf])}</b><small>Sem esfera municipal própria: o Distrito Federal não entra na projeção municipal.</small>`
                    : `<b>${esc(NOMES_UF[uf])}</b><span class="v ${clsSinal(AGG[uf])}">${fmtPct(AGG[uf])}</span><small>de variação na soma das receitas municipais em relação ao cenário sem reforma em 2033</small><small>${txtPerdem({perdem: c.perdem, n: c.n, total: totalUF(uf)})}</small><em>Clique para ver os municípios →</em>`;
            } else {
                const m = POR_COD[cod];
                tipEl.innerHTML = m ? tipMunicipio(m) : '<b>Sem esfera municipal própria</b><small>Este território não entra na projeção municipal.</small>';
            }
            const r = wrapEl.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
            const w = tipEl.offsetWidth, h = tipEl.offsetHeight;
            tipEl.style.left = Math.max(6, x + 16 + w > r.width ? x - w - 16 : x + 16) + 'px';
            tipEl.style.top = Math.min(Math.max(6, y - h / 2), r.height - h - 6) + 'px';
            tipEl.classList.add('on');
        });
        svgEl.addEventListener('mouseleave', () => tipEl.classList.remove('on'));
    }
    svgEl.addEventListener('click', e => {
        const p = alvoDe(e.target); if (!p) return;
        const cod = p.getAttribute('data-cod'), uf = p.getAttribute('data-uf');
        if (uf) { if (AGG[uf] != null && opt.aoClicarUF) { track('clique_mapa_uf', {uf}); opt.aoClicarUF(uf); } return; }
        if (!cod || !POR_COD[cod]) return;
        track('clique_mapa', {municipio_codigo: cod, uf: POR_COD[cod].uf});
        opt.aoClicar(cod);
    });
    ctl.definir(opt.uf, opt.nivel || 'muni');
    return ctl;
}

/* ── ficha do município ── */
async function abrirMunicipio(cod, opt) {
    opt = opt || {};
    const base = POR_COD[cod];
    origemFicha = opt.origem || null;
    const voltar = origemFicha?.closest('#view-rankings') ? 'Voltar à comparação' : origemFicha ? 'Voltar à lista' : 'Voltar ao mapa';
    $('btnVoltar').setAttribute('aria-label', voltar);
    $('btnVoltar').querySelector('.voltar-txt').textContent = ' ' + voltar;
    ATUAL = cod;
    anoFicha = ANOS.includes(opt.ano) ? opt.ano : '2033';
    mostrarVisao('municipio', opt.substituir);
    const rotulo = base.nome + ' (' + base.uf + ')';
    $('busca').value = rotulo; $('buscaMuni').value = rotulo;
    if (ESCOPO !== base.uf && !opt.semEscopo) definirEscopo(base.uf, 'muni');
    if (MAPA) MAPA.destacar(cod);
    const corpo = $('fichaCorpo');
    corpo.innerHTML = '<p class="nota" role="status">Carregando a ficha de ' + esc(base.nome) + '…</p>';
    let m;
    const pedidoResumo = resumoDaUF(base.uf);
    try { m = (await municipiosDaUF(base.uf))[cod]; } catch (e) { CACHE_UF.delete(base.uf); m = null; }
    if (ATUAL !== cod) return;                              // o usuário já escolheu outro município
    if (!m) { corpo.innerHTML = '<p class="aviso">Não foi possível carregar os dados deste município. Tente novamente em instantes.</p>'; return; }
    ALERTAS_DADOS = await alertasDados();
    PESO_REFORMA = await pesoReforma();
    const resumo = (await pedidoResumo)[cod] || null;
    if (ATUAL !== cod) return;
    renderFicha(cod, base, m, resumo);
}

/* Metodologia, seção 6: tabela das correções da DCA, montada quando o leitor abre a lista. */
document.getElementById('listaCorrecoes')?.addEventListener('toggle', async e => {
    if (!e.target.open || e.target.dataset.pronta) return;
    const alvo = document.getElementById('listaCorrecoesCorpo');
    await alertasDados();
    if (!CORRECOES_LISTA.length) { alvo.innerHTML = '<p class="nota">Não foi possível carregar a lista. Atualize a página em instantes.</p>'; return; }
    const mil = v => (v / 1e3).toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1});
    alvo.innerHTML = `<table class="dados"><thead><tr><th class="nome">Município</th><th>Ano</th><th>Receita</th><th>Na DCA (R$ mil)</th><th>Adotado (R$ mil)</th><th>Fonte</th></tr></thead><tbody>`
        + CORRECOES_LISTA.map(c => `<tr><td class="nome">${esc(c.nome)} (${esc(c.uf)})</td><td>${esc(c.ano)}</td><td>${esc(c.receita)}</td><td>${mil(c.declarado)}</td><td>${mil(c.adotado)}</td><td>${c.fonte === 'rreo' ? 'RREO' : 'Estimativa'}</td></tr>`).join('')
        + '</tbody></table>';
    e.target.dataset.pronta = '1';
});

/* Alertas de qualidade dos dados da DCA (data/build-alertas-dados.py): valor repetido em anos seguidos ou muito fora da série do município. */
let CACHE_ALERTAS = null, ALERTAS_DADOS = {}, CORRECOES_DADOS = {}, CORRECOES_LISTA = [];
function alertasDados() {
    if (!CACHE_ALERTAS) CACHE_ALERTAS = getJSON('/data/alertas-dados.json').then(j => { CORRECOES_DADOS = j.correcoes || {}; CORRECOES_LISTA = j.lista_correcoes || []; return j.municipios || {}; }).catch(() => ({}));
    return CACHE_ALERTAS;
}

/* Peso do ISS + cota-parte do ICMS na receita corrente de 2025 (data/build-peso-reforma.py): dado observado da DCA, dá a dimensão do que a transição afeta. */
let CACHE_PESO = null, PESO_REFORMA = {_meta: {}, municipios: {}};
function pesoReforma() {
    if (!CACHE_PESO) CACHE_PESO = getJSON('/data/peso-reforma.json').catch(() => ({_meta: {}, municipios: {}}));
    return CACHE_PESO;
}
const PORTE_POP = pop => pop < 10000 ? 'ate10' : pop < 50000 ? '10a50' : pop < 200000 ? '50a200' : 'mais200';

function pesoReformaHtml(cod, m, base) {
    const p = PESO_REFORMA.municipios[cod]; if (!p) return '';
    const meta = PESO_REFORMA._meta || {}, med = meta.medianas || {};
    const pk = PORTE_POP(m.pop_media || 0);
    const mBR = med.BR?.mediana, mUF = med[base.uf]?.mediana, mPorte = med['porte:' + pk]?.mediana;
    const pct = v => (v * 100).toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1}) + '%';
    const ressalva = p.q === 'ressalva';
    const var33 = m.variacao_por_ano ? m.variacao_por_ano['2033'] : null;
    // com ressalva nos dados de origem a variação do modelo é pouco confiável: o peso (dado de 2025) fica, o efeito não
    const efeito = ressalva || var33 == null ? null : p.s * var33;
    const barra = (rotulo, partes, total, cls = '') => `<li class="${cls}"><span class="pb-nome">${esc(rotulo)}</span>
        <span class="pb-trilho" aria-hidden="true">${partes.map(([k, v]) => `<i class="${k}" style="width:${(v * 100).toFixed(2)}%"></i>`).join('')}</span><b>${pct(total)}</b></li>`;
    const mediana = (rotulo, v) => v == null ? '' : barra(rotulo, [['ref', v]], v);
    const obs = `<p>O peso é um dado observado: a soma do ISS e da cota-parte do ICMS dividida pela receita corrente de 2025, que reúne impostos próprios, transferências e as demais receitas correntes. A fonte do denominador é ${p.f === 'rreo' ? 'o RREO (12 meses até o 6º bimestre), porque a DCA não foi localizada' : 'a DCA, em valores brutos'}.</p>
        <p>${efeito == null ? 'O efeito sobre a receita corrente não foi calculado, porque os dados de origem têm ressalva.' : `O efeito em 2033 é uma estimativa: multiplica o peso pela variação de ${fmtPct(var33)} no ISS e na cota-parte e supõe estáveis as demais receitas.`}</p>
        <p>As medianas excluem os municípios com ressalva nos dados. <a href="#" data-tab="metodologia" data-depois="met-peso">Ver a metodologia</a></p>`;
    return `<section class="panel" id="painelPeso"><div class="tit-obs"><h3>Peso do ISS e do ICMS na receita de ${esc(base.nome)}</h3>${observacao('obsPeso', 'o peso na receita', obs)}</div>
        <div class="peso">
            <dl class="peso-num">
                <div><dd>${pct(p.s)}</dd><dt>da receita corrente de 2025 (${fmtMoney(p.s * p.rc)} de ${fmtMoney(p.rc)})</dt></div>
                ${efeito == null ? '' : `<div><dd class="${clsSinal(efeito)}">${fmtPct(efeito)}</dd><dt>efeito da reforma sobre a receita corrente em 2033</dt></div>`}
            </dl>
            <div><div class="peso-legenda"><span><i class="iss"></i>ISS ${pct(p.i)}</span><span><i class="cota"></i>Cota-parte do ICMS ${pct(p.c)}</span><span><i class="ref"></i>Mediana dos municípios</span></div>
            <ul class="peso-barras" role="list">${barra(base.nome, [['iss', p.i], ['cota', p.c]], p.s, 'atual')}${mediana(meta.portes?.[pk] ? meta.portes[pk][0].toUpperCase() + meta.portes[pk].slice(1) : '', mPorte)}${mediana(NOMES_UF[base.uf], mUF)}${mediana('Brasil', mBR)}</ul></div>
        </div>
        <p class="nota-serie">Fonte: Siconfi/STN, 2025. A barra inteira representa toda a receita corrente.</p>
    </section>`;
}

function avisoDadosHtml(itens) {
    if (!itens || !itens.length) return '';
    const reais = v => v >= 1e9
        ? 'R$ ' + (v / 1e9).toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2}) + ' bilhões'
        : 'R$ ' + (v / 1e6).toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1}) + ' milhões';
    const anos = a => a.length === 1 ? a[0] : a.slice(0, -1).join(', ') + ' e ' + a[a.length - 1];
    const frases = itens.slice(0, 4).map(i => {
        const sujeito = (i.campo === 'ISS' ? 'O ' : 'A ') + i.campo;
        const med = i.mediana ? ' (mediana dos demais anos declarados: ' + reais(i.mediana) + ')' : '';
        return i.repetido
            ? sujeito + ' aparece com o mesmo valor, ' + reais(i.valor) + ', em ' + anos(i.anos) + med
            : sujeito + ' de ' + anos(i.anos) + ' (' + reais(i.valor) + ') destoa da série do município' + med;
    });
    const mais = itens.length > 4 ? '. Há outras ocorrências na série' : '';
    return '<strong>Ponto a conferir nos dados do Siconfi.</strong> ' + esc(frases.join('. ')) + mais + '. Um erro de lançamento altera o coeficiente histórico e a projeção. As retificações enviadas ao Siconfi entram na próxima coleta.';
}

function municipiosDaUF(uf) {
    if (!CACHE_UF.has(uf)) CACHE_UF.set(uf, getJSON('/data/painel-municipios/' + uf + '.json?v=2').then(j => { DADOS_UF[uf] = j.municipios; return j.municipios; }));
    return CACHE_UF.get(uf);
}

/* Resumo da abertura da ficha (data/build-resumo-fichas.py). Sem ele a ficha abre só com 2033. */
const CACHE_RESUMO = new Map();
function resumoDaUF(uf) {
    if (!CACHE_RESUMO.has(uf)) CACHE_RESUMO.set(uf, getJSON('/data/resumo-fichas/' + uf + '.json').then(j => j.municipios).catch(() => { CACHE_RESUMO.delete(uf); return {}; }));
    return CACHE_RESUMO.get(uf);
}

function coefTilesHtml(m) {
    return `<div class="coef-grid">
        <div class="coef"><span>Participação de referência, 2025</span><b>${fmtPctPlain(m.coef_neutro_pct)}</b><small>Parcela do município na arrecadação nacional de ICMS e ISS em 2025, mantida em todos os anos do cenário sem reforma.</small></div>
        <div class="coef"><span>Coeficiente histórico</span><b>${fmtPctPlain(m.coef_cpt_pct)}</b><small>Parcela do município na receita média de referência de todos os entes, de 2019 a 2026. Reparte 80% do IBS de 2029 a 2032 e 90% em 2033 (LC nº 227/2026, arts. 114 e 115). <a href="#" data-abrir="detHist">Ver a receita usada →</a></small></div>
        <div class="coef"><span>Coeficiente de destino</span><b>${fmtPctPlain(m.coef_pleno_pct)}</b><small>Parcela estimada pelo consumo das famílias, pelas compras da prefeitura e pela cota-parte do IBS estadual. Reparte 19% do IBS de 2029 a 2032 e 9,5% em 2033, após a reserva para o Seguro-Receita.</small></div>
    </div>`;
}

/* Anos preenchidos fora da DCA (RREO anual ou estimativa a partir do ano anterior): uma frase que diz de onde veio cada componente. */
function origemAnosTxt(historico) {
    const como = {rreo: 'pelo RREO do ano', estimativa_serie: 'por estimativa pela série do município (anos vizinhos, com o crescimento do estado)'};
    const frases = [];
    ANOS_HIST.forEach(a => {
        const o = historico && historico[a] && historico[a].origem; if (!o) return;
        const porFonte = {};
        [['ISS', o.iss, o.descartado && o.descartado.iss], ['cota-parte', o.cota, o.descartado && o.descartado.cota]].forEach(([nome, f, desc]) => {
            if (f && f !== 'dca') (porFonte[f] = porFonte[f] || []).push(nome + (desc ? '*' : ''));
        });
        const partes = Object.keys(porFonte).map(f => `${porFonte[f].join(' e ')} ${como[f]}`);
        if (partes.length) frases.push(`${a}: ${partes.join('; ')}`);
    });
    if (!frases.length) return '';
    const algumDesc = ANOS_HIST.some(a => historico[a] && historico[a].origem && historico[a].origem.descartado && (historico[a].origem.descartado.iss || historico[a].origem.descartado.cota));
    return ' Dados complementares à DCA: ' + frases.join('. ') + '.' + (algumDesc ? ' * O valor da fonte oficial destoava da série do próprio município e foi descartado.' : '');
}

/* Selo do ano preenchido fora da DCA do município. */
function seloAno(h) {
    const o = h && h.origem; if (!o) return '';
    const fontes = [o.iss, o.cota].filter(x => x && x !== 'dca');
    return fontes.length ? (fontes.every(x => x === 'rreo') ? ' (RREO)' : ' (est.)') + (o.descartado && (o.descartado.iss || o.descartado.cota) ? '*' : '') : '';
}

function historicoTableHtml(historico, est26) {
    // Mesma conta da lei (LC 227, art. 115, §2º), linha a linha: valor declarado, fator de ajuste do ano e valor em R$ de 2025; depois a média e a divisão pelo total nacional.
    // Sem o fator (base antiga), cai para a tabela só em R$ de 2025.
    const fat = REF_NAC && REF_NAC.fatores_ajuste;
    const todos = ANOS_HIST.map(a => historico && historico[a]).concat([est26]).filter(Boolean);
    const maior = Math.max(0, ...todos.map(h => h.total_reais_2025 || 0));
    const mi = maior >= 5e6, div = mi ? 1e6 : 1e3, dec = mi ? 1 : 0;
    const f = v => (v / div).toLocaleString('pt-BR', {minimumFractionDigits: dec, maximumFractionDigits: dec});
    const bi = v => (v / 1e9).toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2});
    let soma = {iss: 0, cota: 0}, faltou = false;
    const linha = (rot, h, a, cls) => {
        if (h) { soma.iss += h.iss_reais_2025 || 0; soma.cota += h.cota_parte_reais_2025 || 0; } else faltou = true;
        const fa = fat && a != null ? fat[a] : null;
        const nom = k => h ? f(fa ? h[k] / fa : h[k]) : '—';        // valor declarado: o ajustado dividido pelo fator
        const c = k => `<td class="num">${h ? f(h[k]) : '—'}</td>`;
        if (!fat) return `<tr${cls ? ' class="' + cls + '"' : ''}><td>${rot}</td>${c('iss_reais_2025')}${c('cota_parte_reais_2025')}${c('total_reais_2025')}</tr>`;
        return `<tr${cls ? ' class="' + cls + '"' : ''}><td>${rot}</td><td class="num">${nom('iss_reais_2025')}</td><td class="num">${nom('cota_parte_reais_2025')}</td><td class="num">${nom('total_reais_2025')}</td>`
            + `<td class="num">${a == null ? 'n.a.' : (fa ? fa.toLocaleString('pt-BR', {minimumFractionDigits: 3, maximumFractionDigits: 3}) : '—')}</td>${c('total_reais_2025')}</tr>`;
    };
    const rows = ANOS_HIST.map(a => linha(a + seloAno(historico && historico[a]), historico ? historico[a] : null, a)).join('')
        + linha(est26 && est26.origem === 'rreo' ? '2026 (RREO)' : '2026 (est.)', est26, null, 'est');
    const n = ANOS_HIST.length + 1, media = (soma.iss + soma.cota) / n;
    const cab = fat ? '<th>Ano</th><th class="num">ISS</th><th class="num">Cota-parte do ICMS</th><th class="num">Referência</th><th class="num">Fator</th><th class="num">R$ de 2025</th>'
                    : '<th>Ano</th><th class="num">ISS</th><th class="num">Cota-parte do ICMS</th><th class="num">Total</th>';
    const rodape = fat
        ? `<tr class="media"><td colspan="5">Média da referência ajustada, 2019–2026</td><td class="num">${f(media)}</td></tr>`
          + `<tr class="rodape"><td colspan="5">Arrecadação nacional de referência em 2025 (R$ bilhões)</td><td class="num">${bi(REF_NAC.total_br_2025)}</td></tr>`
          + `<tr class="media"><td colspan="5">Coeficiente histórico</td><td class="num">${fmtPctPlain(media / REF_NAC.total_br_2025 * 100, 5)}</td></tr>`
        : `<tr class="media"><td>Média 2019–2026</td><td class="num">${f(soma.iss / n)}</td><td class="num">${f(soma.cota / n)}</td><td class="num">${f(media)}</td></tr>`;
    return `<div class="table-wrap"><table class="dados tab-hist"><thead><tr>${cab}</tr></thead><tbody>${rows}${rodape}</tbody></table></div>
        <p class="nota">Valores em R$ ${mi ? 'milhões' : 'mil'}. A última coluna expressa a receita de referência em reais de 2025.${fat ? ' O fator de ajuste corrige cada ano pela variação nominal da arrecadação total de ICMS e ISS do país (LC 227, art. 115, §2º), e incide sobre a soma do ISS e da cota-parte já ajustada aos repasses do estado.' : ''}${origemAnosTxt(historico)}${est26 ? (est26.origem === 'rreo' ? ' Para 2026, a estimativa utiliza o ISS de setembro de 2025 a agosto de 2026 e ajusta a cota-parte de 2025 pelo crescimento de janeiro a agosto de 2026, conforme o RREO.' : ' Para 2026, sem dados suficientes do RREO, mantém-se a participação do município no estado em 2025.') : ''}</p>`;
}

/* ── participação histórica: a fatia do município na arrecadação nacional, ano a ano, contra a média que vira o coeficiente histórico ── */
function pctAdapt(v) {
    if (v == null || !isFinite(v)) return '—';
    const d = Math.abs(v) < 0.01 ? 5 : Math.abs(v) < 0.1 ? 4 : Math.abs(v) < 1 ? 3 : 2;
    return v.toLocaleString('pt-BR', {minimumFractionDigits: d, maximumFractionDigits: d}) + '%';
}

function partDados(m) {
    if (!REF_NAC || !REF_NAC.total_br_2025 || m.coef_cpt_pct == null) return null;
    const tb = REF_NAC.total_br_2025, h = m.historico_por_ano || {};
    const valores = ANOS_HIST.map(a => h[a] ? h[a].total_reais_2025 / tb * 100 : null);
    const est = m.estimativa_2026 ? m.estimativa_2026.total_reais_2025 / tb * 100 : null;
    if (m.neutro_aproximado) valores[valores.length - 1] = null;
    const s25 = valores[valores.length - 1];
    return {valores, est, coef: m.coef_cpt_pct, s25, rreo: !!(m.estimativa_2026 && m.estimativa_2026.origem === 'rreo')};
}

/* Texto que explica o porquê: compara a fatia de 2025 (a do cenário sem reforma) com a média de 2019 a 2026 (a do coeficiente histórico). */
function explicaParticipacao(nome, d) {
    if (d.s25 == null) return 'Sem o dado de 2025, o modelo estima a participação daquele ano pelo coeficiente histórico.';
    const base = `Em 2025, ${nome} respondeu por ${pctAdapt(d.s25)} da arrecadação nacional de ICMS e ISS, participação usada no cenário sem reforma. O coeficiente histórico é de ${pctAdapt(d.coef)}.`;
    if (d.coef === d.s25) return base + ' Os dois critérios atribuem ao município a mesma participação.';
    return base + ` Como ele ${d.coef > d.s25 ? 'supera essa participação' : 'fica abaixo dessa participação'}, o critério histórico, isoladamente, ${d.coef > d.s25 ? 'aumenta' : 'reduz'} a receita projetada.`;
}

function painelParticipacaoHtml(m, base) {
    const d = partDados(m); if (!d) return '';
    return `<div class="panel" id="painelPart"><div class="tit-obs"><h3>Participação na arrecadação nacional</h3>${observacao('obsPart', 'o coeficiente histórico', `<p>${esc(explicaParticipacao(base.nome, d))}</p>
            <p>A participação média de 2019 a 2026 é o coeficiente histórico. Ela define a parcela do município em 80% do IBS de 2029 a 2032 e em 90% em 2033.</p>`)}</div>
        <div class="canvas-box canvas-part"><canvas id="gPart" role="img" aria-label="Gráfico de linhas com a participação de ${esc(base.nome)} na arrecadação nacional de 2019 a 2025, a estimativa de 2026 e a média de 2019 a 2026, que é o coeficiente histórico. Os valores estão na tabela da receita de referência, em Detalhes do cálculo."></canvas></div>
        <dl class="cenarios"><div><dt>Participação em 2025, base do cenário sem reforma</dt><dd>${d.s25 == null ? 'Sem registro' : pctAdapt(d.s25)}</dd></div>
            <div><dt>Média de 2019 a 2026, coeficiente histórico</dt><dd>${pctAdapt(d.coef)}</dd></div></dl>
        <p class="nota nota-grafico"><a href="#" data-abrir="detHist">Conferir a receita de cada ano</a></p>
    </div>`;
}

function desenhaParticipacao(m) {
    const d = partDados(m), cv = $('gPart'); if (!d || !cv) return;
    const rotulos = ANOS_HIST.concat(['2026']);
    const estreito = cv.parentElement.clientWidth < 520;
    const todos = d.valores.concat([d.est, d.coef]).filter(v => v != null);
    const lo = Math.min(...todos), hi = Math.max(...todos), dig = Math.abs(hi) < 0.01 ? 5 : Math.abs(hi) < 0.1 ? 4 : Math.abs(hi) < 1 ? 3 : 2;
    const obs = d.valores.concat([null]);
    const est = ANOS_HIST.map((a, i) => i === ANOS_HIST.length - 1 ? d.s25 : null).concat([d.est]);
    const media = rotulos.map(() => d.coef);
    const rotuloEst = d.rreo ? '2026 (estimada pelo RREO até agosto)' : '2026 (estimada)';
    const linha = {borderWidth: 2.5, tension: 0.1, spanGaps: false, hitRadius: 14};
    // rótulos com o valor em cada ponto (no celular, alternando acima e abaixo para não se sobreporem)
    const valoresNosPontos = {id: 'valoresNosPontos', afterDatasetsDraw(chart) {
        if (chart.chartArea.width < 440) return; // No celular, os valores exatos aparecem ao tocar nos pontos.
        const c = chart.ctx; c.save(); c.font = (estreito ? '600 9px' : '600 11px') + " 'Inter', system-ui, sans-serif"; c.fillStyle = '#141414'; c.textAlign = 'center';
        [0, 1].forEach(di => chart.getDatasetMeta(di).data.forEach((pt, i) => {
            const v = chart.data.datasets[di].data[i]; if (v == null || (di === 1 && i < rotulos.length - 1)) return;
            const abaixo = estreito ? i % 2 === 1 : (di === 1);
            c.textBaseline = abaixo ? 'top' : 'bottom'; c.fillText(pctAdapt(v), pt.x, pt.y + (abaixo ? 9 : -9));
        })); c.restore();
    }};
    GPART = new Chart(cv, {
        type: 'line', plugins: [valoresNosPontos],
        data: {labels: rotulos, datasets: [
            Object.assign({label: 'Participação em cada ano', data: obs, borderColor: '#062254', backgroundColor: '#062254', pointBackgroundColor: '#062254', pointBorderColor: '#fff', pointBorderWidth: 2, pointRadius: 4.5, pointHoverRadius: 6}, linha),
            Object.assign({label: rotuloEst, data: est, borderColor: '#062254', borderDash: [5, 4], backgroundColor: '#fff', pointBackgroundColor: ctx => ctx.dataIndex === rotulos.length - 1 ? '#fff' : 'rgba(0,0,0,0)', pointBorderColor: ctx => ctx.dataIndex === rotulos.length - 1 ? '#062254' : 'rgba(0,0,0,0)', pointBorderWidth: 2, pointRadius: ctx => ctx.dataIndex === rotulos.length - 1 ? 5.5 : 0, pointHoverRadius: 6}, linha),
            {label: 'Coeficiente histórico: ' + pctAdapt(d.coef), data: media, borderColor: '#0f508e', borderWidth: 2, borderDash: [7, 5], pointRadius: 0, pointHitRadius: 0, fill: false}
        ]},
        options: {responsive: true, maintainAspectRatio: false, interaction: {mode: 'index', intersect: false}, layout: {padding: {top: 16, bottom: 12, right: 30}},
            plugins: {legend: {position: 'bottom', labels: {boxWidth: 26, boxHeight: 2, padding: 14, color: '#141414', font: {size: 11}}},
                tooltip: {callbacks: {label: c => c.parsed.y == null ? null : ' ' + c.dataset.label + ': ' + pctAdapt(c.parsed.y)}}},
            scales: {y: {grace: '12%', grid: {color: '#e9edf0', drawTicks: false}, border: {display: false}, ticks: {maxTicksLimit: 5, color: '#6b6b6b', font: {size: 11}, padding: 8,
                        callback: v => v.toLocaleString('pt-BR', {minimumFractionDigits: dig, maximumFractionDigits: dig}) + '%'}},
                x: {grid: {display: false}, border: {color: '#c8d0d6'}, ticks: {autoSkip: false, maxRotation: estreito ? 55 : 0, minRotation: estreito ? 55 : 0, font: {size: estreito ? 10 : 11}, color: '#6b6b6b', padding: 6}}}}
    });
}

/* Leitura em português do que o gráfico mostra, montada por regras a partir dos números do município. */
/* O repasse bruto do Seguro-Receita (o que o fundo paga) e o efetivo (o que entra na receita, depois da dedução do CGIBS) diferem em até 2%.
   As comparações com o cenário sem reforma usam o efetivo, que é o valor que está somado à receita com reforma. */
const seguroEfetivo = (m, ano) => { const c = m.componentes_por_ano && m.componentes_por_ano[ano]; return c && c.seguro != null ? c.seguro : ((m.repasse_seguro_receita_por_ano || {})[ano] || 0); };

/* Decomposição da diferença anual em quatro fontes, com a mesma base do modelo (build-resultados-consolidados): o cenário sem reforma é dividido
   nas mesmas parcelas da receita com reforma, e cada fonte é o que a receita com reforma tem a mais ou a menos que a sua parcela.
   histórico = IBS pelo critério histórico, antes do CGIBS, menos a parcela do cenário sem reforma (s·λ·C);
   destino = IBS por destino, antes do CGIBS, menos a parcela depois da retenção do Seguro-Receita (s·(1−λ)·(1−ρ)·C);
   Seguro-Receita = repasse recebido menos a retenção de 5% que todos sofrem (ρ·s·(1−λ)·C);
   CGIBS = dedução sobre os três blocos. A soma é igual a pos − cenário sem reforma. */
function decomposicaoEfeito(m, ano) {
    const p = NAC && NAC.projecao && NAC.projecao.find(r => String(r.ano) === String(ano));
    const c = m.componentes_por_ano && m.componentes_por_ano[ano];
    if (!p || !c || !p.ibs_bruto || p.alpha_a == null) return null;
    const C = m.contrafactual_por_ano[ano], s = p.sa, l = p.alpha_a, ca = p.ca, rho = p.ibs_seguro_receita / (p.ibs_bruto * (1 - l));
    const hist = c.cpt / (1 - ca) - s * l * C;
    const dest = c.destino / (1 - ca) - s * (1 - l) * (1 - rho) * C;
    const seg = c.seguro / (1 - ca) - rho * s * (1 - l) * C;
    const cg = -ca * (c.cpt + c.destino + c.seguro) / (1 - ca);
    const resto = m.pos_por_ano[ano] - C - (hist + dest + seg + cg);   // ICMS e ISS remanescentes: zero por construção; guarda contra mudança do modelo
    return {C, ca, partes: [
        {k: 'hist', nome: 'Critério histórico', ref: 'o critério histórico', dica: 'Diferença entre a participação histórica e a de 2025.', v: hist},
        {k: 'dest', nome: 'Critério de destino', ref: 'o critério de destino', dica: 'Diferença entre a participação pelo destino e a de 2025, após a reserva para o Seguro-Receita.', v: dest},
        {k: 'seg', nome: 'Seguro-Receita', ref: 'o Seguro-Receita', dica: 'Repasse bruto menos a parcela reservada ao fundo.', v: seg},
        {k: 'cg', nome: 'Financiamento do CGIBS', ref: 'o financiamento do CGIBS', dica: 'A dedução sobre o IBS do município, limitada a ' + (ca * 100).toLocaleString('pt-BR', {maximumFractionDigits: 2}) + '% em ' + ano + '.', v: cg}
    ], resto};
}
function decompHtml(d) {
    if (!d.partes.length) return '';
    const ano = d.ano;
    const total = d.partes.reduce((a, x) => a + x.v, 0), max = Math.max(...d.partes.map(x => Math.abs(x.v)), 1);
    const linha = x => {
        const w = Math.abs(x.v) / max * 50, cls = x.v < 0 ? 'neg' : 'pos';
        return `<li><div class="dc-nome"><b>${x.nome}</b></div>
            <div class="dc-barra" aria-hidden="true"><span class="${cls}" style="width:${w.toFixed(1)}%;${x.v < 0 ? 'right:50%' : 'left:50%'}"></span></div>
            <div class="dc-valor ${cls}">${x.v > 0 ? '+' : ''}${fmtMoney(x.v)}<small>${fmtPct(x.v / d.sem)}</small></div></li>`;
    };
    return `<ul class="decomp" role="list">${d.partes.map(linha).join('')}</ul>
        <div class="dc-total"><span>Diferença anual em ${ano}</span><b class="${total < 0 ? 'neg' : 'pos'}">${total > 0 ? '+' : ''}${fmtMoney(total)}</b></div>`;
}
const decompObs = d => d.partes.map(x => `<p><strong>${x.nome}.</strong> ${x.dica}</p>`).join('') +
    '<p>A contribuição ao Comitê Gestor do IBS (CGIBS) incide sobre todo o IBS do município, inclusive sobre o repasse do Seguro-Receita. Os percentuais têm como base a receita do mesmo ano sem a reforma.</p>';

// Mesmo diagnóstico na ficha e no relatório. Os componentes são anteriores ao
// desconto do CGIBS. A retirada isolada do repasse usa exclusivamente o líquido.
function diagnosticoMunicipal(m, ano, alertas) {
    const com = m.pos_por_ano[ano], sem = m.contrafactual_por_ano[ano];
    const diferenca = com - sem, taxa = m.variacao_por_ano[ano];
    const liquido = seguroEfetivo(m, ano), semRepasse = diferenca - liquido;
    const proximo = Math.abs(taxa) <= 0.0005;
    const inverte = liquido > 0 && diferenca > 0 && semRepasse < 0;
    const d = decomposicaoEfeito(m, ano);
    const partes = d && d.partes.every(x => Number.isFinite(x.v)) &&
        Math.abs(d.resto) <= Math.max(.01, Math.abs(sem) * 1e-8) ? d.partes : [];
    const valor = v => {
        const montante = Math.abs(v);
        if (montante < 1e6) return fmtMoneyFino(montante);
        const bi = montante >= 1e9;
        const numero = (montante / (bi ? 1e9 : 1e6)).toLocaleString('pt-BR', {maximumFractionDigits: bi ? 2 : 1});
        return 'R$ ' + numero + ' ' + (bi ? (numero === '1' ? 'bilhão' : 'bilhões') : (numero === '1' ? 'milhão' : 'milhões'));
    };
    const resultado = v => Math.abs(v) < .005 ? 'equilíbrio' : (v < 0 ? 'perda de ' : 'ganho de ') + valor(v);
    const variacao = fmtPct(Math.abs(taxa)).replace('+', '');
    const resumo = proximo
        ? `Em ${ano}, a diferença entre as receitas projetadas com e sem a reforma em ${m.nome} seria de ${valor(diferenca)}.`
        : `Em ${ano}, ${m.nome} receberia ${valor(diferenca)} ${diferenca > 0 ? 'a mais' : 'a menos'} com a reforma. A diferença equivale a ${variacao} da receita de ISS e cota-parte do ICMS estimada para o mesmo ano sem ela.`;
    const ressalvas = [];
    if (m.neutro_suspeito) ressalvas.push('O registro de 2025 destoa da série histórica e pode distorcer a comparação.');
    if (m.neutro_aproximado) ressalvas.push('Sem registro individualizado em 2025, a simulação usa o coeficiente histórico como aproximação.');
    if (m.cobertura_anos < 5) ressalvas.push('A série tem menos de cinco anos de dados.');
    if (alertas?.length) ressalvas.push('Há valores a conferir no Siconfi. Consulte os anos indicados na ficha municipal.');
    const principal = partes.filter(x => x.v * diferenca > 0).sort((a, b) => Math.abs(b.v) - Math.abs(a.v))[0];
    const compara = diferenca > 0 ? 'é superior' : 'é inferior';
    const efeito = diferenca > 0 ? 'aumenta' : 'reduz';
    let titulo = 'Como interpretar o resultado', texto = '', curto = '';     // curto: versão da tela; o relatório usa o texto completo
    if (m.neutro_suspeito || m.neutro_aproximado) {
        titulo = 'A base de comparação exige cautela';
        texto = 'A participação de 2025 define a receita do cenário sem reforma. Uma revisão dessa base pode alterar o valor e até o sinal do resultado.';
    } else if (inverte) {
        titulo = 'O Seguro-Receita reverte a perda estimada';
        curto = `Sem o repasse líquido de ${valor(liquido)}, o município teria ${resultado(semRepasse)} em ${ano}.`;
        texto = curto + ' O cálculo mantém a reserva do fundo e as demais regras de repartição.';
    } else if (proximo) {
        titulo = 'A diferença entre os cenários é pequena';
        texto = `Em ${ano}, a diferença equivale a no máximo 0,05% da receita estimada sem a reforma. Pequenas revisões dos dados podem mudar o sinal do resultado.`;
    } else if (principal) {
        const tipo = diferenca > 0 ? 'ganho' : 'perda';
        if (principal.k === 'hist' || principal.k === 'dest') {
            const hist = principal.k === 'hist';
            titulo = `O critério ${hist ? 'histórico' : 'de destino'} é o principal fator ${tipo === 'ganho' ? 'do ganho' : 'da perda'}`;
            const sujeito = hist ? 'A participação média do município de 2019 a 2026' : 'A participação estimada pelo destino';
            texto = `${sujeito} ${compara} à participação de 2025. Isoladamente, esse critério ${efeito} a receita de ${ano} em ${valor(principal.v)}, antes da contribuição ao CGIBS.`;
        } else if (principal.k === 'seg') {
            titulo = 'Como o Seguro-Receita afeta o resultado';
            texto = `A diferença entre o repasse bruto e a parcela reservada ao fundo ${efeito} a receita em ${valor(principal.v)}, antes da contribuição ao CGIBS.`;
        } else {
            titulo = 'A contribuição ao CGIBS é a principal dedução';
            texto = `A contribuição ao Comitê Gestor do IBS reduz a receita em ${valor(principal.v)} em ${ano}.`;
        }
        if (liquido > 0 && principal.k !== 'seg') texto += ` Sem o repasse líquido do Seguro-Receita, o município teria ${resultado(semRepasse)}.`;
    } else texto = resumo;
    return {ano, com, sem, diferenca, taxa, proximo, inverte, liquido, semRepasse, partes, resumo, titulo, texto, curto: curto || texto, ressalvas};
}


/* Marcador do município no mini-mapa: um ponto com o nome, sobre o contorno (que sozinho quase não se vê num estado inteiro). */
let PIN = null;
function marcarPin() {
    const wrap = $('miniWrap'), svg = $('miniSvg');
    if (!PIN || !wrap || !svg) return;
    const path = svg.querySelector('path[data-cod="' + PIN.cod + '"]');
    wrap.querySelectorAll('.pin-muni').forEach(n => n.remove());
    if (!path) return;
    const r = path.getBoundingClientRect(), w = wrap.getBoundingClientRect();
    const pin = document.createElement('div'); pin.className = 'pin-muni';
    pin.innerHTML = '<span class="pin-rotulo"></span><span class="pin-ponto"></span>';
    pin.firstChild.textContent = PIN.nome;
    pin.style.left = (r.left - w.left + r.width / 2) + 'px'; pin.style.top = (r.top - w.top + r.height / 2) + 'px';
    wrap.appendChild(pin);
}
window.addEventListener('resize', () => { if (PIN) marcarPin(); });

function renderFicha(cod, base, m, resumo) {
    graficos.forEach(g => g.destroy()); graficos = [];
    seriesFicha?.destruir(); seriesFicha = null;
    if (GSENS) { GSENS.destroy(); GSENS = null; }
    if (GPART) { GPART.destroy(); GPART = null; }
    if (GTRAJ) { GTRAJ.destroy(); GTRAJ = null; }
    const posBR = POS_BR[cod] || 0, rkUF = RANK[cod] || {pos: 0, n: 0}, posUF = rkUF.pos, nUF = rkUF.n;

    let aviso = '';
    if (m.neutro_suspeito) aviso = '<strong>Dado a conferir.</strong> O valor declarado ao Siconfi em 2025 destoa da série histórica, e um erro no registro mudaria o resultado. O município fica fora das classificações.';
    else if (m.neutro_aproximado) aviso = '<strong>Estimativa aproximada.</strong> Sem registro de ISS e cota-parte do ICMS em 2025, o modelo estima a participação daquele ano pelo coeficiente histórico. O município fica fora das classificações.';
    else if (m.cobertura_anos < 5) aviso = '<strong>Série curta.</strong> Há apenas ' + m.cobertura_anos + ' anos de dados, abaixo do mínimo recomendado de 5, e a estimativa é mais sensível às oscilações de cada um deles.';

    const nomeSeg = esc(base.nome);
    const linhas = ANOS.map(a => {
        const v = m.variacao_por_ano[a], d = m.pos_por_ano[a] - m.contrafactual_por_ano[a];
        return `<tr><td>${a}</td><td>${fmtMoneyFino(m.contrafactual_por_ano[a])}</td><td>${fmtMoneyFino(m.pos_por_ano[a])}</td><td class="${clsSinal(v)}">${fmtMoney(d)}</td><td class="${clsSinal(v)}">${fmtPct(v)}</td></tr>`;
    }).join('');

    const posicao = m.neutro_aproximado || m.neutro_suspeito
        ? 'Município fora da classificação, por ressalva nos dados de 2025.'
        : `Em 2033, <b>${fmtInt(posUF)}º</b> entre ${fmtInt(nUF)} no estado e <b>${fmtInt(posBR)}º</b> entre ${fmtInt(N_BR)} no país, do maior ganho à maior perda.`;
    const avisos = [aviso, avisoDadosHtml(ALERTAS_DADOS[cod]), CORRECOES_DADOS[cod] ? '<strong>Valores da DCA corrigidos no cálculo.</strong> ' + esc(CORRECOES_DADOS[cod]) : ''];

    $('fichaCorpo').innerHTML = `
        <div class="ficha-top">
            <div>
                <h2 id="fichaTitulo" tabindex="-1">${nomeSeg}<small>${base.uf}</small></h2>
                <p class="ficha-meta">${esc(NOMES_UF[base.uf])} · <span title="Média 2019–2026, IBGE">${fmtInt(m.pop_media)} habitantes<span class="so-largo"> em média (2019–2026)</span></span></p>
            </div>
            <div class="ficha-acoes">
                <button class="btn btn-ghost btn-sm" type="button" id="btnCopiar">Copiar link</button>
                <button class="btn btn-gold btn-sm" type="button" id="btnRelatorio"><span><span class="so-largo">Relatório </span>PDF</span></button><span role="status" class="pdf-status"></span>
            </div>
        </div>
        ${FichaResumo.seloHtml(m, resumo, avisos)}
        <section class="panel accent abertura" id="painelAnos" aria-labelledby="conclusao">
            <h3 class="conclusao" id="conclusao">${esc(FichaResumo.conclusao(m, resumo))}</h3>
            <div class="linha-ano">
                <div id="efeitoLinha" aria-live="polite" aria-atomic="true"></div>
                <div class="ano-sel" id="anoSel" role="group" aria-label="Ano da projeção">${ANOS.map(a => `<button type="button" data-ano="${a}" aria-pressed="${a === '2033'}">${a}</button>`).join('')}</div>
            </div>
            ${SeriesMunicipais.painel()}
            <div class="diagnostico" aria-live="polite" aria-atomic="true">
                <h3 id="leituraTitulo"></h3><p id="leituraAno"></p>
            </div>
        </section>
        <nav class="cap-nav" aria-label="Seções desta página">${PESO_REFORMA.municipios[cod] ? '<a href="#painelPeso">Peso na receita</a>' : ''}${resumo ? '<a href="#cap-longo">Até 2097</a>' : ''}<a href="#painelSeguro">Seguro-Receita</a><a href="#cap-porque">Por quê</a><a href="#cap-compara">Comparação</a><a href="#cap-fazer">O que fazer</a><a href="#cap-detalhes">Cálculo</a></nav>
        ${pesoReformaHtml(cod, m, base)}
        ${FichaResumo.longoPrazoHtml(m, resumo)}
        ${SeriesMunicipais.seguro(m)}
        <h3 class="capitulo" id="cap-porque">Como a receita é repartida</h3>
        <div class="panel" id="painelDecomp" hidden><div class="tit-obs"><h3 id="decompTit">O que explica a diferença</h3>${observacao('obsDecomp', 'os componentes', '<div id="decompObs"></div>')}</div><div id="decompCorpo"></div></div>
        ${painelParticipacaoHtml(m, base)}
        <div class="panel">
            <div class="panel-head"><div><div class="tit-obs"><h3>De onde vem a receita</h3>${observacao('obsComp', 'a composição da receita', `<p>O ISS e a cota-parte do ICMS diminuem até 2032 e dão lugar ao IBS, que responde por toda a receita em 2033.</p>
                <p>* Inclui a cota-parte: no critério histórico, a do ICMS que o município já recebia; no de destino, a sua parcela nos 25% do IBS estadual.</p><p><a href="#" data-tab="metodologia" data-depois="met-3">Ver a metodologia</a></p>`)}</div></div>
                <div class="comp-controles">
                    <div class="toggle" id="compModo" role="group" aria-label="Unidade"><button type="button" data-modo="pct" class="active">%</button><button type="button" data-modo="rs">R$</button></div>
                    <div class="toggle" id="compViz" role="group" aria-label="Forma"><button type="button" data-viz="grafico" class="active">Gráfico</button><button type="button" data-viz="tabela">Tabela</button></div>
                </div></div>
            <div class="canvas-box" id="compBox"><canvas id="gComp" role="img" aria-label="Gráfico de barras empilhadas com a composição da receita projetada de 2029 a 2033: ISS e cota-parte do ICMS residuais, IBS pelo critério histórico, IBS por destino e Seguro-Receita. Os mesmos valores estão na aba Tabela."></canvas></div>
            <div class="table-wrap" id="compTabela" hidden></div>
        </div>
        <div class="panel" id="painelSens" hidden>
            <div class="tit-obs"><h3>Quanto o resultado depende das hipóteses</h3>${observacao('obsSens', 'o teste de hipóteses', `<p>O teste varia duas hipóteses: o ano que define a participação do município no cenário sem reforma e o consumo no destino.</p>
                <p>Cada linha usa um ano-base, com o destino no valor central. A faixa sombreada vai do menor ao maior resultado entre todos os cenários, com o destino reduzido e aumentado pela margem de erro, e não equivale a um intervalo de confiança. A margem é a medida para o estado. O Seguro-Receita fica no valor central.</p>`)}</div>
            <p class="leitura" id="sensTexto"></p>
            <div class="canvas-box canvas-sens"><canvas id="gSens" role="img" aria-label="Gráfico de linhas com a variação projetada da receita de 2029 a 2033 em diferentes anos-base, com a faixa entre o menor e o maior resultado."></canvas></div>
            <details class="sens-ajuste">
                <summary>Ajustar as hipóteses</summary>
                <div class="sens-ctl"><span class="sens-lab" id="sensChipsLab">O cenário sem reforma mantém a participação do município em:</span>
                    <div class="sens-chips" id="sensChips" role="group" aria-labelledby="sensChipsLab"></div>
                    <p class="nota">O ano de 2025 é a referência central e permanece selecionado. O de 2026 é estimado.</p></div>
                <div class="sens-ctl"><label for="sensErro">Margem de erro do consumo no destino</label>
                    <div class="sens-slider"><input type="range" id="sensErro" min="0" max="30" step="0.5" value="10"><span id="sensErroValor"></span><button type="button" class="btn btn-ghost btn-sm" id="sensErroReset">Margem medida</button></div></div>
            </details>
        </div>
        <h3 class="capitulo" id="cap-compara">Como ${nomeSeg} se compara</h3>
        <div class="ficha-grid ficha-contexto">
            <div class="panel"><div class="tit-obs"><h3>Municípios semelhantes</h3>${resumo?.sem.length ? observacao('obsSem', 'os municípios semelhantes', FichaResumo.obsSemelhantes(resumo)) : ''}</div>${FichaResumo.semelhantesHtml(cod, m, resumo, POR_COD)}</div>
            <div class="panel"><h3>${nomeSeg} no mapa ${DE_UF[base.uf]}</h3><p class="panel-sub">${posicao}</p>
                <div class="map-wrapper" id="miniWrap"><svg id="miniSvg" role="img" aria-label="Mapa dos municípios ${DE_UF[base.uf]} com ${nomeSeg} contornado."></svg><div class="map-tip" id="miniTip" role="tooltip"></div></div></div>
        </div>
        <section class="panel" id="cap-fazer"><h3>O que a prefeitura pode fazer</h3>${FichaResumo.providenciasHtml(m, resumo, seguroEfetivo(m, '2033'))}</section>
        <div class="detalhes" id="cap-detalhes">
            <h3 class="detalhes-tit">Detalhes do cálculo</h3>
            <details><summary>Ano a ano, 2029–2033</summary>
                <div class="table-wrap"><table class="dados serie-anual"><thead><tr><th>Ano</th><th>Sem a reforma</th><th>Com a reforma</th><th>Diferença</th><th>Variação</th></tr></thead><tbody>${linhas}</tbody></table></div></details>
            <details id="detCoef"><summary>Coeficientes: histórico e de destino</summary>
                <p class="panel-sub">Os coeficientes histórico e de destino repartem o IBS. A participação de 2025 define a receita do cenário sem reforma.</p>${coefTilesHtml(m)}</details>
            <details id="detHist"><summary>Receita de referência: ISS e cota-parte do ICMS</summary>
                <p class="panel-sub">A média de 2019 a 2026, com 2026 estimado, é a base do coeficiente histórico (LC nº 227/2026, art. 115). A cota-parte aparece ajustada aos repasses do estado. <a href="#" data-abrir="detCoef">Ver o coeficiente histórico →</a></p>${historicoTableHtml(m.historico_por_ano, m.estimativa_2026)}</details>
            <button type="button" class="memo-link" id="btnMemoria">Ver a memória de cálculo deste município</button>
        </div>
        <div class="panel proximos" id="cap-proximos"><h3>Relatório técnico municipal</h3>
            <div class="acoes-fim"><button class="btn btn-gold" type="button" id="btnPdf">Baixar relatório em PDF</button><span role="status" class="pdf-status"></span><button class="btn btn-ghost" id="btnImprimir" type="button">Imprimir ficha</button><button class="btn btn-ghost" type="button" id="btnCompartilhar">Compartilhar</button><a class="btn btn-ghost" href="#" data-tab="agenda">Ver os prazos da reforma</a>${CONFIG.whatsapp ? `<a class="btn btn-ghost" data-contato="whatsapp" href="https://wa.me/${CONFIG.whatsapp}?text=${encodeURIComponent('Olá! Vim pelo painel Municípios na Reforma e tenho uma pergunta sobre ' + base.nome + '/' + base.uf + '.')}" target="_blank" rel="noopener">Enviar uma pergunta ou correção</a>` : ''}</div></div>
        <p class="print-credito">Municípios na Reforma · municipiosnareforma.com.br${CONFIG.email ? ' · ' + CONFIG.email : ''}</p>`;

    document.querySelectorAll('#fichaCorpo .serie-anual, #fichaCorpo .tab-hist').forEach(rotularTabela);
    document.querySelectorAll('.cap-nav a').forEach(a => a.addEventListener('click', e => {
        e.preventDefault();
        $(a.hash.slice(1)).scrollIntoView({block: 'start'});
    }));
    document.querySelectorAll('[data-semelhante]').forEach(b => b.addEventListener('click', () => {
        track('municipio_semelhante', {municipio_codigo: b.dataset.semelhante});
        abrirMunicipio(b.dataset.semelhante);
        window.scrollTo({top: 0});
    }));
    $('memoriaSeguro').addEventListener('click', () => { track('abrir_memoria', {municipio_codigo: cod}); abrirMemoria(cod, 'seguro'); });
    $('btnMemoria').addEventListener('click', () => { track('abrir_memoria', {municipio_codigo: cod}); abrirMemoria(cod); });
    document.querySelectorAll('#cap-proximos [data-contato]').forEach(a => a.addEventListener('click', () => track('clique_contato', {canal: a.dataset.contato, municipio_codigo: cod, local: 'ficha'})));
    $('btnCopiar').addEventListener('click', e => {
        const url = location.origin + location.pathname + rotaFicha(cod, anoFicha);
        (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(() => { e.target.textContent = 'Link copiado'; }, () => { prompt('Copie o link:', url); });
        track('copiar_link', {municipio_codigo: cod});
    });
    $('btnImprimir').addEventListener('click', () => { track('imprimir_ficha', {municipio_codigo: cod}); window.print(); });
    let diagnostico;
    const botoesPdf = [$('btnPdf'), $('btnRelatorio')];
    botoesPdf.forEach(botao => botao.addEventListener('click', async () => {
        const atual = diagnostico, estado = botao.nextElementSibling;
        botoesPdf.forEach(b => { b.disabled = true; b.nextElementSibling.textContent = ''; });
        estado.textContent = 'Gerando relatório…';
        try {
            const {baixarNota} = await import('./relatorio.js?v=4');
            await baixarNota({cod, m, atual, dados: SeriesMunicipais.preparar(m, NAC, REF_NAC),
                fmtMoneyFino, fmtPct, url: 'https://municipiosnareforma.com.br/' + rotaFicha(cod, atual.ano)});
            estado.textContent = '';
            track('imprimir_ficha', {municipio_codigo: cod});
        } catch (erro) {
            console.error(erro);
            estado.textContent = 'Falha ao gerar o PDF. Tente novamente ou use a opção de impressão da ficha.';
        } finally { botoesPdf.forEach(b => b.disabled = false); }
    }));
    $('btnCompartilhar').addEventListener('click', () => {
        const url = location.origin + location.pathname + rotaFicha(cod, anoFicha);
        const texto = base.nome + ' (' + base.uf + ') · Efeito estimado da reforma tributária de ' + fmtPct(m.variacao_por_ano[anoFicha]) + ' em relação à receita de ISS e cota-parte do ICMS estimada para ' + anoFicha + ' sem a reforma tributária.';
        track('compartilhar', {municipio_codigo: cod});
        if (navigator.share) navigator.share({title: 'Municípios na Reforma', text: texto, url}).catch(() => {});
        else window.open('https://wa.me/?text=' + encodeURIComponent(texto + ' ' + url), '_blank', 'noopener');
    });
    const efeitoAno = analise => {
        const {ano, taxa: v, diferenca: d, proximo: neu} = analise;
        const cls = clsSinal(v);
        return `<div class="efeito ${cls}"><b>${fmtPct(v)}</b><strong>${d > 0 ? '+' : ''}${fmtMoneyFino(d)}</strong>
            <span>${neu ? 'diferença próxima de zero' : v < 0 ? 'perda estimada' : 'ganho estimado'} em ${ano}</span></div>`;
    };
    const selecionarAno = ano => {
        if (ano !== anoFicha) {
            anoFicha = ano;
            registrarTela('municipio', true);
            $('btnCopiar').textContent = 'Copiar link';
        }
        diagnostico = diagnosticoMunicipal(m, ano, ALERTAS_DADOS[cod]);
        $('efeitoLinha').innerHTML = efeitoAno(diagnostico);
        $('cenariosAno').innerHTML = [['Com reforma', m.pos_por_ano[ano]], ['Sem reforma', m.contrafactual_por_ano[ano]]]
            .map(([nome, v]) => `<div><dt>${nome} em ${ano}</dt><dd>${fmtMoneyFino(v)}</dd></div>`).join('');
        $('leituraTitulo').textContent = diagnostico.titulo;
        $('leituraAno').textContent = diagnostico.curto;
        $('btnPdf').textContent = 'Baixar relatório de ' + ano + ' em PDF';
        document.querySelectorAll('#anoSel button').forEach(b => b.setAttribute('aria-pressed', b.dataset.ano === ano));
        seriesFicha.selecionar(ano);
        const dh = decompHtml(diagnostico), pd = $('painelDecomp');
        if (pd) { pd.hidden = !dh; $('decompCorpo').innerHTML = dh; $('decompObs').innerHTML = decompObs(diagnostico); $('decompTit').textContent = 'Efeito de cada componente em ' + ano; }
    };
    document.querySelectorAll('#anoSel button').forEach(b => b.addEventListener('click', () => selecionarAno(b.dataset.ano)));
    const instancia = SeriesMunicipais.iniciar(m, anoFicha, selecionarAno, NAC, REF_NAC);
    seriesFicha = instancia;
    const comGraficos = () => {
        desenharGraficos(m);
        GTRAJ = FichaResumo.desenharTrajetoria(m, resumo);
        instancia.graficos();
        selecionarAno(anoFicha);
        iniciarSens(cod, base, m);
    };
    if (typeof Chart !== 'undefined') comGraficos();
    else {      // a biblioteca de gráficos só é pedida quando a primeira ficha é aberta (ou em segundo plano, depois da primeira tela)
        selecionarAno(anoFicha);
        carregarChart().catch(() => {}).then(() => { if (seriesFicha === instancia && ATUAL === cod && $('gSerie')) comGraficos(); });
    }
    carregarMalha().then(() => {
        if (ATUAL !== cod || !$('miniSvg')) return;
        MINI = criarMapa($('miniSvg'), $('miniWrap'), $('miniTip'), {camadaUF: false, todos: false, uf: base.uf, nivel: 'muni', aoClicar: c => abrirMunicipio(c)});
        MINI.destacar(cod);
        PIN = {cod, nome: base.nome}; requestAnimationFrame(marcarPin);
    }).catch(() => { const w = $('miniWrap'); if (w) w.innerHTML = '<p class="nota">O mapa não pôde ser carregado agora.</p>'; });
    $('fichaTitulo').focus({preventScroll: true});
}

/* ── sensibilidade: o mesmo teste do painel dos estados, agora por município ──
   Com a reforma = residual×ref + histórico×φCPT×(1−ca) + destino×φdest×(1±erro) + repasse×(1−ca);
   sem a reforma = ref × bolo projetado, em que ref é a fatia do município no ano-base escolhido. Com ref de 2025 e destino
   central, reproduz a variação publicada. A fatia de cada ano é a de 2025 (coef_neutro) escalada pela receita real do
   município naquele ano em relação a 2025 (série deflacionada da ficha; 2026 é a estimativa). A margem de erro do destino
   é a medida para a UF (sensibilidade-uf.json). */
let GSENS = null, GPART = null, SENS_UF = null, SENS_P = null;
const SENSM = {refs: ['2019', '2025', '2026'], erro: null};
const SENS_ESTILO = {'2019': ['#9c3d3d', [2, 4]], '2020': ['#8a6d3b', [10, 3, 2, 3]], '2021': ['#6b4c9a', [6, 3]], '2022': ['#00799a', [3, 3]],
    '2023': ['#b5651d', [12, 4]], '2024': ['#7a7a7a', [1, 3]], '2026': ['#2e7d32', [8, 4]]};
const fmtV = v => {
    if (v == null || !isFinite(v)) return '—';
    const p = Math.round(v * 10000) / 100;
    return (p > 0 ? '+' : p < 0 ? '−' : '') + Math.abs(p).toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2}) + '%';
};
const fmtErro = e => (e * 100).toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1}) + '%';

function sensRefs(m) {
    const h = m.historico_por_ano || {}, h25 = h['2025'] && h['2025'].total_reais_2025, out = {};
    if (!h25) return out;
    const c0 = m.coef_neutro_pct / 100;
    ANOS_HIST.forEach(a => { if (h[a] && h[a].total_reais_2025 > 0) out[a] = c0 * h[a].total_reais_2025 / h25; });
    if (m.estimativa_2026 && m.estimativa_2026.total_reais_2025 > 0) out['2026'] = c0 * m.estimativa_2026.total_reais_2025 / h25;
    out['2025'] = c0;
    return out;
}
function sensVar(P, refKey, mult, ano) {
    const s = P.nac[ano], ref = P.ref[refKey];
    const pos = s.icms_iss_residual * ref + s.ibs_historico * P.cpt * (1 - s.ca) + s.ibs_destino_liquido * P.pleno * (1 + mult) + (P.rep[ano] || 0) * (1 - s.ca);
    return pos / (ref * s.bolo_projetado) - 1;
}
function sensCalc(P, refs, erro) {
    const linhas = {};
    refs.forEach(r => { linhas[r] = ANOS.map(a => ({lo: sensVar(P, r, -erro, a), c: sensVar(P, r, 0, a), hi: sensVar(P, r, erro, a)})); });
    const banda = ANOS.map((a, i) => { const vs = refs.flatMap(r => [linhas[r][i].lo, linhas[r][i].c, linhas[r][i].hi]); return {min: Math.min(...vs), max: Math.max(...vs)}; });
    return {linhas, banda};
}
/* Quanto o destino teria de diferir do estimado para a variação central (ref. 2025) ser zero; negativo = menor. */
function sensVirada(P, ano) {
    const s = P.nac[ano], ref = P.ref['2025'];
    const alvo = ref * s.bolo_projetado - s.icms_iss_residual * ref - s.ibs_historico * P.cpt * (1 - s.ca) - (P.rep[ano] || 0) * (1 - s.ca);
    const dest = s.ibs_destino_liquido * P.pleno;
    return dest > 0 ? alvo / dest - 1 : null;
}

function iniciarSens(cod, base, m) {
    const caixa = $('painelSens');
    if (!CONFIG.sensibilidade || !caixa || !NAC || !NAC.projecao || typeof Chart === 'undefined') return;
    const ref = sensRefs(m);
    if (!ref['2025'] || !(m.coef_neutro_pct > 0)) return;
    SENS_UF = SENS_UF || getJSON('/data/sensibilidade-uf.json').catch(() => null);
    SENS_UF.then(d => {
        if (ATUAL !== cod || !$('painelSens')) return;
        const u = d && d.por_uf && d.por_uf[base.uf];
        if (!u) return;
        const nac = {}; NAC.projecao.forEach(r => { nac[String(r.ano)] = r; });
        if (!ANOS.every(a => nac[a])) return;
        SENS_P = {nac, ref, cpt: m.coef_cpt_pct / 100, pleno: m.coef_pleno_pct / 100, rep: m.repasse_seguro_receita_por_ano || {}, medido: u.incerteza_rel, nome: base.nome};
        SENSM.erro = null;
        SENSM.refs = ['2019', '2025', '2026'].filter(r => ref[r]);
        $('sensChips').innerHTML = Object.keys(ref).sort().map(r =>
            `<button type="button" class="sens-chip" data-ref="${r}" aria-pressed="false">${r}${r === '2026' ? ' (est.)' : ''}</button>`).join('');
        document.querySelectorAll('#sensChips .sens-chip').forEach(b => b.addEventListener('click', () => {
            const r = b.dataset.ref; if (r === '2025') return;
            SENSM.refs = SENSM.refs.includes(r) ? SENSM.refs.filter(x => x !== r) : SENSM.refs.concat(r);
            track('sens_ano_base', {municipio_codigo: cod, ano: r}); desenharSens();
        }));
        $('sensErro').addEventListener('input', e => { SENSM.erro = Number(e.target.value) / 100; desenharSens(); });
        $('sensErroReset').addEventListener('click', () => { SENSM.erro = null; desenharSens(); });
        $('painelSens').hidden = false;
        desenharSens();
    });
}

function desenharSens() {
    const P = SENS_P; if (!P || !$('gSens')) return;
    if (!SENSM.refs.includes('2025')) SENSM.refs = SENSM.refs.concat('2025');
    const refs = SENSM.refs.slice().sort(), erro = SENSM.erro == null ? P.medido : SENSM.erro;
    const calc = sensCalc(P, refs, erro), i = ANOS.length - 1, a = ANOS[i];
    const c = calc.linhas['2025'][i].c, b = calc.banda[i], eps = 0.00005;
    document.querySelectorAll('#sensChips .sens-chip').forEach(x => x.setAttribute('aria-pressed', refs.includes(x.dataset.ref) ? 'true' : 'false'));
    $('sensErro').value = String(Math.round(erro * 1000) / 10);
    $('sensErroValor').textContent = '±' + fmtErro(erro);
    $('sensErroReset').disabled = SENSM.erro == null;

    const nome = esc(P.nome), cruza = b.min <= eps && b.max >= -eps;
    const v = sensVirada(P, a);
    let frase = b.min > eps ? `Em ${a}, mesmo com outros anos-base e outro consumo no destino, <b>${nome} segue com ganho</b>: de ${fmtV(b.min)} a ${fmtV(b.max)}.`
        : b.max < -eps ? `Em ${a}, mesmo com outros anos-base e outro consumo no destino, <b>${nome} segue com perda</b>: de ${fmtV(b.min)} a ${fmtV(b.max)}.`
        : `Em ${a}, o resultado de ${nome} vai de <b>${fmtV(b.min)} a ${fmtV(b.max)}</b> conforme as hipóteses: <b>o sinal depende delas</b>.`;
    frase += ` Variação central: ${fmtV(c)}.`;
    if (v != null && v > -1) {
        const q = Math.abs(v) * 100;
        frase += ` Para zerar a variação, o consumo no destino teria de ser ${q > 100 ? 'maior que o dobro do' : q.toLocaleString('pt-BR', {maximumFractionDigits: 0}) + '% ' + (v > 0 ? 'maior' : 'menor') + ' que o'} estimado (margem medida: ±${fmtErro(P.medido)}).`;
    }
    $('sensTexto').innerHTML = frase;

    const pc = x => Math.round(x * 10000) / 100;
    const linha = {borderWidth: 2, tension: 0.1, pointRadius: 0, pointHoverRadius: 5, pointBorderWidth: 2, pointBorderColor: '#fff', hitRadius: 14};
    const ds = [
        {label: 'Faixa entre os cenários', data: calc.banda.map(x => pc(x.max)), borderWidth: 0, pointRadius: 0, pointHoverRadius: 0, hitRadius: 0, backgroundColor: 'rgba(31,42,85,.14)', fill: '+1', tension: 0.1},
        {label: 'min', data: calc.banda.map(x => pc(x.min)), borderWidth: 0, pointRadius: 0, pointHoverRadius: 0, hitRadius: 0, fill: false, tension: 0.1}
    ];
    refs.filter(r => r !== '2025').forEach(r => {
        const e = SENS_ESTILO[r] || ['#7a7a7a', [3, 3]];
        ds.push(Object.assign({label: 'Base ' + r + (r === '2026' ? ' (est.)' : ''), data: calc.linhas[r].map(x => pc(x.c)), borderColor: e[0], backgroundColor: e[0], borderDash: e[1]}, linha, {borderWidth: 1.8}));
    });
    ds.push(Object.assign({label: 'Base 2025 (a do painel)', data: calc.linhas['2025'].map(x => pc(x.c)), borderColor: '#062254', backgroundColor: '#062254', pointBackgroundColor: '#062254', pointRadius: 4}, linha, {pointRadius: 4, borderWidth: 3}));

    const estreito = $('gSens').parentElement.clientWidth < 520;
    if (GSENS) GSENS.destroy();
    GSENS = new Chart($('gSens'), {
        type: 'line', data: {labels: ANOS, datasets: ds},
        options: {responsive: true, maintainAspectRatio: false, interaction: {mode: 'index', intersect: false},
            plugins: {legend: {position: 'bottom', labels: {boxWidth: 26, boxHeight: 2, padding: estreito ? 10 : 16, color: '#141414', font: {size: 11}, filter: it => it.text !== 'min'}},
                tooltip: {filter: it => it.dataset.label !== 'min' && it.dataset.label !== 'Faixa entre os cenários', callbacks: {label: c => ' ' + c.dataset.label + ': ' + fmtV(c.parsed.y / 100)}}},
            scales: {y: {grid: {color: ctx => ctx.tick && ctx.tick.value === 0 ? '#8a98a3' : '#e9edf0', drawTicks: false}, border: {display: false}, grace: '10%',
                    ticks: {callback: x => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toLocaleString('pt-BR', {maximumFractionDigits: 1}) + (x === 0 ? '' : '%'), color: '#6b6b6b', font: {size: 11}, padding: 8}},
                x: {grid: {display: false}, border: {color: '#c8d0d6'}, ticks: {font: {size: 11}, color: '#6b6b6b', padding: 6}}}}
    });
}

const COMP_ROTULOS = [['origem', 'ISS e cota-parte do ICMS residuais', '#858384'], ['cpt', 'IBS pelo critério histórico*', '#0f508e'], ['destino', 'IBS por destino*', '#6aa8dd'], ['seguro', 'Seguro-Receita', CORES_PORTAL.seguro]];

function desenharGraficos(m) {
    const tabelaComp = pct => {
        const cab = ANOS.map(a => `<th>${a}</th>`).join('');
        const corpo = COMP_ROTULOS.map(([k, rot]) => `<tr><td>${rot}</td>${ANOS.map(a => {
            const r = m.componentes_por_ano[a] || {}, tot = (r.origem || 0) + (r.cpt || 0) + (r.destino || 0) + (r.seguro || 0), v = r[k] || 0;
            return `<td data-rotulo="${a}">${pct ? (tot ? (v / tot * 100).toLocaleString('pt-BR', {maximumFractionDigits: 1}) + '%' : '—') : fmtMoney(v)}</td>`;
        }).join('')}</tr>`).join('');
        return `<table class="dados adaptavel"><thead><tr><th>Categoria</th>${cab}</tr></thead><tbody>${corpo}</tbody></table>`;
    };
    let modo = 'pct';
    $('compTabela').innerHTML = tabelaComp(true);
    document.querySelectorAll('#compViz button').forEach(b => b.addEventListener('click', () => {
        const tab = b.dataset.viz === 'tabela';
        document.querySelectorAll('#compViz button').forEach(x => x.classList.toggle('active', x === b));
        $('compBox').hidden = tab; $('compTabela').hidden = !tab;
    }));

    if (typeof Chart === 'undefined') {
        document.querySelectorAll('.canvas-box').forEach(b => { b.innerHTML = '<p class="nota">O gráfico não pôde ser carregado. Os valores estão nas tabelas.</p>'; });
        document.querySelectorAll('#compViz button')[1] && document.querySelectorAll('#compViz button')[1].click();
        return;
    }
    const mi = v => v == null ? null : v / 1e6;
    const eixoR$ = {ticks: {callback: v => 'R$ ' + v.toLocaleString('pt-BR') + ' mi', color: '#55576a'}, grid: {color: '#ecebe5'}, beginAtZero: true};
    Chart.defaults.font.family = "'Inter', system-ui, sans-serif";
    const desenhaComp = () => {
        const pct = modo === 'pct';
        const tot = ANOS.map(a => { const r = m.componentes_por_ano[a]; return r.origem + r.cpt + r.destino + r.seguro; });
        const serie = k => ANOS.map((a, i) => pct ? (tot[i] ? m.componentes_por_ano[a][k] / tot[i] * 100 : 0) : mi(m.componentes_por_ano[a][k]));
        if (graficos[0]) { graficos[0].destroy(); graficos.pop(); }
        graficos.push(new Chart($('gComp'), {
            type: 'bar',
            data: {labels: ANOS, datasets: COMP_ROTULOS.map(([k, rot, cor]) => ({label: rot, data: serie(k), backgroundColor: cor}))},
            options: {responsive: true, maintainAspectRatio: false, interaction: {mode: 'index', intersect: false},
                plugins: {legend: {position: 'bottom', labels: {boxWidth: 12}},
                    tooltip: {callbacks: {label: c => ' ' + c.dataset.label + ': ' + (pct ? c.parsed.y.toLocaleString('pt-BR', {maximumFractionDigits: 1}) + '%' : fmtMoney(c.parsed.y * 1e6))}}},
                scales: {x: {stacked: true, grid: {display: false}},
                    y: pct ? {stacked: true, max: 100, ticks: {callback: v => v + '%', color: '#55576a'}, grid: {color: '#ecebe5'}} : Object.assign({stacked: true}, eixoR$)}}
        }));
    };
    desenhaComp();
    desenhaParticipacao(m);
    document.querySelectorAll('#compModo button').forEach(b => b.addEventListener('click', () => {
        modo = b.dataset.modo;
        document.querySelectorAll('#compModo button').forEach(x => x.classList.toggle('active', x === b));
        $('compTabela').innerHTML = tabelaComp(modo === 'pct');
        desenhaComp();
    }));
}

/* ── memória de cálculo (portada do painel) ── */
function memoriaInicial() {
    if (MEMO.cod && !(MEMO.auto && ATUAL && MEMO.cod !== ATUAL)) return;      // escolha do usuário fica; a automática acompanha a ficha aberta
    const cod = ATUAL || (LOCAL && LOCAL.cod) || (UF_VISITANTE && CAPITAIS[UF_VISITANTE]);
    if (cod && POR_COD[cod]) { MEMO.cod = cod; MEMO.auto = true; $('buscaMemo').value = rotuloMuni(cod); }
}
function abrirMemoria(cod, secao) {
    MEMO.cod = cod; MEMO.auto = false;
    if (secao) MEMO.secao = secao;
    $('buscaMemo').value = POR_COD[cod].nome + ' (' + POR_COD[cod].uf + ')';
    mostrarVisao('memoria');
    renderMemoria();
}

function dadosMemoria(uf) {
    if (!CACHE_MEMO.has(uf)) {
        const p = Promise.all([
            MEMO_NAC ? Promise.resolve(MEMO_NAC) : getJSON('/data/memoria-calculo/nacional.json'),
            getJSON('/data/memoria-calculo/' + uf + '.json')
        ]).then(([nac, memo]) => { MEMO_NAC = nac; window.MemoriaCalculo.definirNacional(nac); return memo; });
        p.catch(() => CACHE_MEMO.delete(uf));
        CACHE_MEMO.set(uf, p);
    }
    return CACHE_MEMO.get(uf);
}

/* ── cadastro: abre a memória de cálculo ──
   Só entra em cena quando /api/lead informa que o armazenamento está configurado na Vercel.
   Sem isso (prévia, outro servidor, variáveis ausentes) a memória fica aberta a todos, de modo
   que o cadastro nunca vira uma porta fechada por falha técnica. */
const CHAVE_CADASTRO = 'mnr-cadastro-v1', VERSAO_TERMOS = '2026-10';
let CADASTRO_ATIVO = false, CADASTRO_PULADO = false;
getJSON('/api/lead').then(r => { CADASTRO_ATIVO = !!(r && r.ativo); }).catch(() => { /* sem função: memória aberta */ });
function jaCadastrado() { try { return !!localStorage.getItem(CHAVE_CADASTRO); } catch (e) { return false; } }
function lembrarCadastro() { try { localStorage.setItem(CHAVE_CADASTRO, String(Date.now())); } catch (e) { /* sem armazenamento, pede de novo na próxima vez */ } }
const precisaCadastro = () => CADASTRO_ATIVO && !CADASTRO_PULADO && !jaCadastrado();
const EMAIL_OK = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

function renderCadastro() {
    const base = MEMO.cod ? POR_COD[MEMO.cod] : null;
    $('memoConteudo').innerHTML = `<div class="panel accent cadastro">
        <h3>Cadastro gratuito para abrir a memória de cálculo</h3>
        <p class="panel-sub">A memória mostra os números intermediários de cada coeficiente, para que a conta possa ser refeita. O cadastro nos ajuda a saber quem usa o painel e a avisar quando o modelo for atualizado.</p>
        <form id="formCadastro" class="form-cad" novalidate>
            <div class="campo"><label for="cadNome">Nome completo</label><input id="cadNome" name="nome" autocomplete="name" required></div>
            <div class="campo"><label for="cadEmail">E-mail</label><input id="cadEmail" name="email" type="email" autocomplete="email" required></div>
            <div class="campo"><label for="cadCargo">Cargo ou função</label><input id="cadCargo" name="cargo" autocomplete="organization-title" required></div>
            <div class="campo"><label for="cadVinculo">Vínculo</label><select id="cadVinculo" name="vinculo"><option>Prefeitura</option><option>Câmara municipal</option><option>Governo estadual</option><option>Consultoria ou empresa</option><option>Imprensa ou academia</option><option>Outro</option></select></div>
            <div class="campo campo-largo"><label for="cadMunicipio">Município ou órgão</label><input id="cadMunicipio" name="municipio" autocomplete="off" value="${base ? esc(base.nome + ' (' + base.uf + ')') : ''}"></div>
            <input class="isca" type="text" name="site" tabindex="-1" autocomplete="off" aria-hidden="true">
            <label class="aceite"><input type="checkbox" name="aceite_privacidade" required><span>Li e aceito a <a href="#" data-ir-priv>política de privacidade</a>.</span></label>
            <div class="form-acoes"><button class="btn btn-gold" type="submit">Abrir a memória de cálculo</button><span class="nota" id="cadMsg" role="status"></span></div>
        </form></div>`;
    const f = $('formCadastro'), msg = $('cadMsg');
    f.querySelector('[data-ir-priv]').addEventListener('click', e => { e.preventDefault(); mostrarVisao('privacidade'); });
    f.addEventListener('submit', async e => {
        e.preventDefault();
        const d = Object.fromEntries(new FormData(f).entries());
        const erros = [];
        const marca = (campo, ok) => { const el = f.elements[campo]; if (el) el.setAttribute('aria-invalid', ok ? 'false' : 'true'); if (!ok) erros.push(campo); };
        marca('nome', (d.nome || '').trim().length >= 3);
        marca('email', EMAIL_OK.test((d.email || '').trim()));
        marca('cargo', (d.cargo || '').trim().length >= 2);
        msg.dataset.erro = '1';
        if (erros.length) { msg.textContent = 'Confira os campos marcados.'; f.elements[erros[0]].focus(); return; }
        if (!f.elements.aceite_privacidade.checked) { msg.textContent = 'Para continuar, aceite a política de privacidade.'; f.elements.aceite_privacidade.focus(); return; }
        const botao = f.querySelector('button[type=submit]');
        botao.disabled = true; msg.dataset.erro = '0'; msg.textContent = 'Enviando…';
        try {
            const r = await fetch('/api/lead', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({
                nome: d.nome, email: d.email, cargo: d.cargo, vinculo: d.vinculo, municipio: d.municipio, site: d.site || '',
                municipio_cod: base ? MEMO.cod : '', uf: base ? base.uf : '',
                origem: 'memoria:' + MEMO.secao,
                utm: [...new URLSearchParams(location.search)].filter(([k]) => k.indexOf('utm_') === 0).map(([k, v]) => k + '=' + v).join('&'),
                aceite_privacidade: true, versao_termos: VERSAO_TERMOS
            })});
            if (!r.ok) throw new Error('lead ' + r.status);
            lembrarCadastro();
            track('cadastro', {origem: 'memoria', municipio_codigo: base ? base.cod : ''});
            renderMemoria();
        } catch (err) {
            console.error(err);
            botao.disabled = false; msg.dataset.erro = '1';
            msg.innerHTML = 'Não foi possível enviar agora. Tente de novo, ou <button type="button" class="link-btn" id="cadPular">abra a memória mesmo assim</button>.';
            $('cadPular').addEventListener('click', () => { CADASTRO_PULADO = true; renderMemoria(); });
        }
    });
}

function renderMemoria() {
    if ($('view-memoria').classList.contains('active')) registrarTela('memoria', true);
    document.querySelectorAll('#memoAbas button').forEach(b => b.classList.toggle('active', b.dataset.secao === MEMO.secao));
    const alvo = $('memoConteudo');
    const barrada = precisaCadastro();
    $('memoAbas').hidden = barrada;
    if (barrada) { renderCadastro(); return; }
    if (!MEMO.cod) return;
    const cod = MEMO.cod, base = POR_COD[cod];
    alvo.innerHTML = '<div class="panel"><p class="nota" role="status">Carregando os dados do município…</p></div>';
    Promise.all([dadosMemoria(base.uf), municipiosDaUF(base.uf)]).then(([memo, munis]) => {
        if (MEMO.cod !== cod || !$('view-memoria').classList.contains('active')) return;
        const m = munis[cod];
        if (!m) throw new Error('município ausente');
        let corpo;
        if (MEMO.secao === 'historico') {
            corpo = window.MemoriaCalculo.historico({
                historico: Object.assign({}, m.historico_por_ano, m.estimativa_2026 ? {'2026': m.estimativa_2026} : {}), origem2026: m.estimativa_2026 ? m.estimativa_2026.origem : null,
                neutroAproximado: m.neutro_aproximado, campoTotal: 'total_reais_2025', coefPublicado: m.coef_cpt_pct, fatores: REF_NAC ? REF_NAC.fatores_ajuste : null,
                descricaoReferencia: 'A receita de referência soma o ISS e a cota-parte do ICMS ajustada aos repasses do estado.',
                colunas: [{rotulo: 'ISS', campo: 'iss_reais_2025'}, {rotulo: '+ Cota-parte de ICMS', campo: 'cota_parte_reais_2025'}, {rotulo: '= Referência', campo: 'total_reais_2025', total: true}]
            });
        } else if (MEMO.secao === 'destino') {
            corpo = window.MemoriaCalculo.destinoMuni(memo.refs, m, cod);
        } else {
            corpo = window.MemoriaCalculo.seguro(memo.seguro_municipios[cod] || null, m.receita_media_referencia, 'municipal');
        }
        alvo.innerHTML = `<p class="memo-ente">Memória de cálculo de<b>${esc(base.nome)} (${base.uf})</b></p>` + corpo +
            '<p class="nota" style="margin-top:.9rem">Os valores vêm da mesma execução que alimenta as demais abas. A <a href="#" data-tab="metodologia">Metodologia</a> descreve as fontes e as fórmulas.</p>';
    }).catch(e => { console.error(e); alvo.innerHTML = '<div class="panel"><p class="aviso">Não foi possível carregar a memória de cálculo deste município. Tente novamente em instantes.</p></div>'; });
}


/* Botão do WhatsApp: canal de contato fora das fichas e dos dados. A mensagem leva o município em foco. */
function iniciarZap() {
    const zap = $('zap');
    if (!CONFIG.whatsapp) return;
    zap.hidden = false;
    const mensagem = () => {
        const m = municipioEmFoco();
        return m ? 'Olá! Vim pelo painel Municípios na Reforma e tenho uma pergunta sobre ' + m.nome + '/' + m.uf + '.'
                 : 'Olá! Vim pelo painel Municípios na Reforma e tenho uma pergunta.';
    };
    const atualizar = () => { zap.href = 'https://wa.me/' + CONFIG.whatsapp + '?text=' + encodeURIComponent(mensagem()); };
    atualizar();
    ['pointerdown', 'focus', 'mouseover'].forEach(ev => zap.addEventListener(ev, atualizar));      // o link já sai atualizado no toque ou no clique
    zap.addEventListener('click', () => { atualizar(); const m = municipioEmFoco(); track('clique_contato', {canal: 'whatsapp', municipio_codigo: m ? m.cod : '', local: 'cabecalho'}); });
}


const municipioEmFoco = () => {
    const cod = ATUAL || (LOCAL && LOCAL.cod);
    return cod && POR_COD[cod] ? POR_COD[cod] : null;
};
iniciarZap();
$('btnVoltar').addEventListener('click', () => {
    mostrarVisao(origemFicha?.closest('#view-rankings') ? 'rankings' : 'visao-geral');
    if (origemFicha?.isConnected) {
        origemFicha.focus({preventScroll: true});
        origemFicha.scrollIntoView({block: 'center'});
    }
});
/* Ao imprimir, os detalhes do cálculo saem abertos; depois voltam ao estado em que estavam. */
let ABERTOS_ANTES = null;
window.addEventListener('beforeprint', () => { const ds = [...document.querySelectorAll('.detalhes details')]; ABERTOS_ANTES = ds.map(d => d.open); ds.forEach(d => { d.open = true; }); });
window.addEventListener('afterprint', () => { if (ABERTOS_ANTES) [...document.querySelectorAll('.detalhes details')].forEach((d, i) => { d.open = ABERTOS_ANTES[i]; }); ABERTOS_ANTES = null; });
if (CONFIG.razaoSocial) $('privControlador').textContent = CONFIG.razaoSocial + (CONFIG.cnpj ? ' (CNPJ ' + CONFIG.cnpj + ')' : '');
if (CONFIG.email) $('privContato').textContent = CONFIG.email;
})();
