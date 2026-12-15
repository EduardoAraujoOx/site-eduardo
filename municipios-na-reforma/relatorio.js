// Carregado somente a pedido. Gráficos vetoriais e texto selecionável, sem
// enviar o código do município nem o conteúdo da ficha para outro serviço.
import './vendor/pdf-lib-1.17.1.min.js';

const {PDFDocument, StandardFonts, rgb, PDFName, PDFString} = window.PDFLib;
const cor = h => rgb(...h.match(/../g).map(x => parseInt(x, 16) / 255));
const azul = cor('082958'), tinta = cor('1e314b'), cinza = cor('465c72'), positivo = cor('18599d');
const verde = cor('087259'), ocre = cor('976204'), ouro = cor('f4b51f'), perda = cor('a3262a');
const papel = cor('f1f5fa'), grade = cor('d2dde8'), branco = cor('ffffff');
const tom = x => x < 0 ? perda : x > 0 ? positivo : azul;
const numero = (v, casas) => v.toLocaleString('pt-BR', {minimumFractionDigits: casas, maximumFractionDigits: casas});
const limpar = s => String(s).replace(/−/g, '-').replace(/[\u00a0\u202f]/g, ' ');

async function gerarNota({m, cod, atual: a, dados, fmtMoneyFino, fmtPct, url}) {
    const doc = await PDFDocument.create();
    const [normal, forte, logo] = await Promise.all([
        doc.embedFont(StandardFonts.Helvetica), doc.embedFont(StandardFonts.HelveticaBold),
        fetch('images/logo-municipios-464.png').then(r => r.arrayBuffer()).then(bytes => doc.embedPng(bytes)).catch(() => null)
    ]);
    const titulo = m.nome + ' (' + m.uf + ')';
    doc.setTitle('Impacto da reforma tributária em ' + titulo + ' | ' + a.ano);
    doc.setAuthor('Eduardo Reis Araújo');
    doc.setSubject('Receita municipal na transição para o IBS, 2029 a 2033');
    const W = 595, H = 842, margem = 40, direita = W - margem, largura = W - 2 * margem;
    let pg;
    // As ordenadas são medidas a partir do topo da folha A4.
    function caixa(x, y, width, height, color) {
        pg.drawRectangle({x, y: H - y - height, width, height, color});
    }
    function linha(x, y, x2, y2, color = grade, thickness = .65, tracejada = false) {
        pg.drawLine({start: {x, y: H - y}, end: {x: x2, y: H - y2}, thickness, color, dashArray: tracejada ? [5, 3] : undefined});
    }
    function texto(str, x, y, size = 10, color = tinta, font = normal, align = 'left', max = largura) {
        const s = limpar(str);
        const medida = font.widthOfTextAtSize(s, size);
        if (medida > max) size *= max / medida;
        const dx = Math.min(max, medida) * (align === 'right' ? 1 : align === 'center' ? .5 : 0);
        pg.drawText(s, {x: x - dx, y: H - y, size, font, color});
    }
    function paragrafo(str, y, size = 10.5, color = tinta, x = margem, max = largura) {
        let atual = '';
        for (const palavra of limpar(str).split(/\s+/)) {
            const proxima = atual ? atual + ' ' + palavra : palavra;
            if (normal.widthOfTextAtSize(proxima, size) > max) {
                texto(atual, x, y, size, color);
                y += size * 1.42;
                atual = palavra;
            } else atual = proxima;
        }
        if (atual) texto(atual, x, y, size, color);
        return y + size * 1.42;
    }
    function link(rotulo, destino, x, y) {
        texto(rotulo, x, y, 9, positivo, forte);
        const anotacao = doc.context.obj({Type: 'Annot', Subtype: 'Link', Border: [0, 0, 0],
            Rect: [x, H - y - 2, x + forte.widthOfTextAtSize(rotulo, 9), H - y + 10],
            A: {Type: 'Action', S: PDFName.of('URI'), URI: PDFString.of(destino)}});
        pg.node.addAnnot(doc.context.register(anotacao));
    }
    function pagina(n) {
        pg = doc.addPage([W, H]);
        if (logo) pg.drawImage(logo, {x: margem, y: H - 65, width: 113, height: 40});
        else texto('Municípios na Reforma', margem, 52, 14, azul, forte);
        texto('NOTA TÉCNICA MUNICIPAL', direita, 42, 9.5, azul, forte, 'right');
        texto('IBGE ' + cod + '    /    ' + a.ano, direita, 56, 9, cinza, normal, 'right');
        caixa(margem, 75, largura, 1.5, azul);
        caixa(margem, 75, 74, 1.5, ouro);
        linha(margem, 788, direita, 788);
        texto('Eduardo Reis Araújo', margem, 807, 9, azul, forte);
        link('municipiosnareforma.com.br', url, 224, 807);
        texto('0' + n + '   /   02', direita, 807, 9, cinza, forte, 'right');
    }
    function indicadores(y, lista) {
        caixa(margem, y, largura, 57, papel);
        lista.forEach(([rotulo, valor, color], i) => {
            const x = margem + largura * i / 3;
            if (i) linha(x, y + 10, x, y + 47);
            texto(rotulo, x + 12, y + 19, 9.5, cinza, normal, 'left', 148);
            texto(valor, x + 12, y + 41, 16, color || azul, forte, 'left', 148);
        });
    }
    const dinheiro = v => (v > 0 ? '+' : '') + fmtMoneyFino(v);
    const proj = dados.projecoes;
    const pico = Math.max(...proj.flatMap(p => [p.com, p.sem]));
    const divisor = pico >= 1e7 ? 1e6 : 1e3;
    const unidade = divisor === 1e6 ? 'R$ milhões' : 'R$ mil';
    function valores(v) {
        if (v !== 0 && Math.abs(v) < .005 * divisor) return v > 0 ? '< 0,01' : '> -0,01';
        return numero(v / divisor, 2);
    }
    pagina(1);
    texto(titulo, margem, 111, 24, azul, forte);
    texto('Impacto da reforma tributária em ' + a.ano + '    /    Valores a preços de 2025', margem, 132, 11, cinza);
    indicadores(149, [['Com reforma', fmtMoneyFino(a.com)], ['Sem reforma', fmtMoneyFino(a.sem)],
        [a.proximo ? 'Diferença próxima de zero' : a.diferenca > 0 ? 'Ganho estimado' : 'Perda estimada',
            dinheiro(a.diferenca) + '  (' + fmtPct(a.taxa) + ')', tom(a.diferenca)]]);
    const fimResumo = paragrafo(a.resumo, 228, 10.5);
    texto(a.titulo, margem, fimResumo + 10, 12, azul, forte);
    paragrafo(a.texto, fimResumo + 27, 10);
    texto('Trajetória da receita municipal', margem, 348, 14, azul, forte);
    texto(unidade + ' de 2025', direita, 348, 9, cinza, normal, 'right');
    const minimo = Math.min(...proj.flatMap(p => [p.com, p.sem]));
    // Marcas regulares no eixo vertical, inclusive em municípios pequenos.
    const alvo = Math.max((pico - minimo) / 4, pico * .001, .001);
    const unidadePasso = 10 ** Math.floor(Math.log10(alvo));
    const passo = Math.ceil(alvo / unidadePasso * 2) * unidadePasso / 2;
    const origem = Math.floor(minimo / passo) * passo;
    const nMarcas = Math.ceil((pico - origem) / passo);
    const base = origem - passo * .22;
    const X = i => 110 + i * 107;
    const Y = v => 496 - 125 * (v - base) / (passo * (nMarcas + .44));
    const selecionado = proj.findIndex(p => p.ano === a.ano);
    caixa(X(selecionado) - 12, 365, 24, 138, papel);
    for (let i = 0; i <= nMarcas; i++) {
        const v = origem + passo * i;
        linha(99, Y(v), direita, Y(v));
        texto((v / divisor).toLocaleString('pt-BR', {maximumFractionDigits: 3}), 92, Y(v) + 3, 8.5, cinza, normal, 'right', 52);
    }
    proj.forEach((p, i) => texto(p.ano, X(i), 516, 9, i === selecionado ? azul : cinza, i === selecionado ? forte : normal, 'center'));
    for (const [k, color] of [['com', verde], ['sem', ocre]]) {
        proj.forEach((p, i) => {
            if (i) linha(X(i - 1), Y(proj[i - 1][k]), X(i), Y(p[k]), color, 2, k === 'sem');
            if (k === 'com') pg.drawCircle({x: X(i), y: H - Y(p[k]), size: 3.3, color});
            else caixa(X(i) - 2.4, Y(p[k]) - 2.4, 4.8, 4.8, color);
        });
    }
    linha(169, 535, 191, 535, verde, 2);
    texto('Com reforma', 197, 538, 9.5, verde, forte);
    linha(307, 535, 329, 535, ocre, 2, true);
    texto('Sem reforma', 335, 538, 9.5, ocre, forte);
    const colunas = [51, 181, 281, 375, 447, 544];
    function linhaTabela(y, itens, font, color) {
        itens.forEach((v, i) => texto(v, colunas[i], y, 9.4, color, font, i ? 'right' : 'left', i ? colunas[i] - colunas[i - 1] - 9 : 40));
    }
    caixa(margem, 559, largura, 24, azul);
    linhaTabela(575, ['Ano', 'Com reforma', 'Sem reforma', 'Diferença', 'Variação', 'Seguro líquido'], forte, branco);
    proj.forEach((p, i) => {
        const y = 583 + i * 23, foco = i === selecionado;
        if (foco) { caixa(margem, y, largura, 23, papel); caixa(margem, y, 3, 23, ouro); }
        linhaTabela(y + 15, [p.ano, valores(p.com), valores(p.sem), valores(p.efeito), fmtPct(m.variacao_por_ano[p.ano]), valores(p.liquido)],
            foco ? forte : normal, foco ? azul : tinta);
        linha(margem, y + 23, direita, y + 23);
    });
    paragrafo(`Valores em ${unidade} de 2025. O Seguro-Receita líquido já integra a receita com reforma. A diferença é calculada antes do arredondamento.`, 716, 9, cinza);
    if (a.ressalvas.length) paragrafo('Atenção. ' + a.ressalvas.join(' '), 747, 9, perda);
    else paragrafo('A comparação abrange as receitas que o IBS substitui. IPTU, ITBI, FPM e outras receitas do orçamento municipal ficam fora do cálculo.', 747, 9.5, cinza);


    pagina(2);
    texto('O que explica o resultado em ' + a.ano, margem, 110, 19, azul, forte);
    texto(titulo, margem, 130, 11, cinza, forte);
    const maior = Math.max(...a.partes.map(p => Math.abs(p.v)), 1);
    texto('Efeito de cada componente em relação ao cenário sem reforma', margem, 160, 11, azul, forte);
    if (a.partes.length) {
        linha(312, 173, 312, 286, cinza, .75);
        a.partes.forEach((parte, i) => {
            const y = 189 + i * 29, tam = parte.v / maior * 106;
            texto(parte.nome, margem, y, 10, tinta);
            if (tam) caixa(312 + Math.min(tam, 0), y - 9, Math.abs(tam), 11, tom(parte.v));
            texto(dinheiro(parte.v), direita, y, 10.5, tom(parte.v), forte, 'right');
        });
    } else paragrafo('A base disponível não permite separar os efeitos por componente.', 194);
    linha(margem, 296, direita, 296, azul);
    texto('Diferença anual', margem, 315, 11, azul, forte);
    texto(dinheiro(a.diferenca), direita, 315, 12, tom(a.diferenca), forte, 'right');
    paragrafo('O efeito do Seguro-Receita é o repasse bruto menos a parcela reservada ao fundo. A contribuição ao Comitê Gestor do IBS (CGIBS) aparece separadamente e incide também sobre o repasse.', 337, 9.5, cinza);
    const ano = proj[selecionado];
    texto('Seguro-Receita', margem, 388, 13, azul, forte);
    paragrafo(ano.bruto > 0
        ? `O repasse bruto de ${fmtMoneyFino(ano.bruto)} resulta em ${fmtMoneyFino(a.liquido)} líquidos após a contribuição ao CGIBS. Sem esse repasse, mantidas as demais regras, a diferença em relação ao cenário sem reforma seria de ${dinheiro(a.semRepasse)}.`
        : `A simulação não prevê repasse ao município em ${a.ano}. A reserva para o fundo reduz a parcela do IBS repartida pelo destino, inclusive para municípios que não recebem compensação.`, 407);
    texto('Participação do município', margem, 475, 13, azul, forte);
    const coef = v => v == null ? '—' : numero(v, 6) + '%';
    indicadores(488, [[m.neutro_aproximado ? 'Referência aproximada' : 'Referência de 2025', coef(m.coef_neutro_pct)],
        ['Coeficiente histórico', coef(m.coef_cpt_pct)], ['Coeficiente de destino', coef(m.coef_pleno_pct)]]);
    const referencia = m.neutro_aproximado ? 'o coeficiente histórico como aproximação da participação de 2025' : 'a participação municipal de 2025 na arrecadação nacional de ICMS e ISS';
    let y = paragrafo(`Sem a reforma, a projeção mantém ${referencia}. Com a reforma, soma o IBS líquido às receitas remanescentes de ISS e cota-parte do ICMS até 2032. A partir de 2033, o IBS substitui os dois impostos.`, 565, 10);
    y = paragrafo(`O critério histórico distribui 80% do IBS de 2029 a 2032 e 90% em 2033. O coeficiente usa as receitas de 2019 a 2026, com estimativa provisória para 2026. O fundo recebe 5% do IBS restante. O saldo segue o critério de destino.`, y + 7, 10);
    linha(margem, 671, direita, 671);
    texto('Fontes e limites da estimativa', margem, 692, 11, azul, forte);
    paragrafo('Siconfi/STN (DCA e RREO), IBGE (Censo e POF), Banco Central e IFI. Base legal na EC nº 132/2023 e nas LCs nº 214/2025 e nº 227/2026. As estimativas são independentes e podem mudar com a arrecadação, o consumo e os coeficientes oficiais.', 710, 9.5, cinza);
    link('Consultar a ficha municipal', url, margem, 769);
    link('Metodologia e fontes', 'https://municipiosnareforma.com.br/?aba=metodologia', 216, 769);
    link('Eduardo Reis Araújo', 'https://www.eduardoreisaraujo.com.br/', 411, 769);
    return doc.save();
}

export async function baixarNota(opcoes) {
    const pdf = await gerarNota(opcoes);
    const endereco = URL.createObjectURL(new Blob([pdf], {type: 'application/pdf'}));
    const a = document.createElement('a');
    const slug = opcoes.m.nome.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/gi, '-');
    a.download = `Nota-Municipal-${slug}-${opcoes.m.uf}-${opcoes.atual.ano}.pdf`;
    a.href = endereco;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(endereco), 60000);
}
