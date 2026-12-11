#!/usr/bin/env node

/**
 * Article Generator Script
 * Generates individual HTML pages for each article from artigos.json
 */

const fs = require('fs');
const path = require('path');

// Read the template
const templatePath = path.join(__dirname, 'publicacoes', 'template.html');
const template = fs.readFileSync(templatePath, 'utf8');

// Read the articles data
const artigosPath = path.join(__dirname, 'data', 'artigos.json');
const artigosData = JSON.parse(fs.readFileSync(artigosPath, 'utf8'));

// Function to generate HTML for tags
function generateTagsHTML(tags) {
    return tags.map(tag => `<span class="article-tag">${esc(tag)}</span>`).join('\n                    ');
}

const SITE = 'https://www.eduardoreisaraujo.com.br';
const PESSOA = { '@type': 'Person', name: 'Eduardo Reis Araújo', url: SITE + '/' };

// Capa em endereço absoluto (as capas externas já vêm com https://)
function imagemAbs(img) {
    return /^https?:\/\//.test(img) ? img : `${SITE}/${img.replace(/^\//, '')}`;
}

// Dados estruturados (schema.org/Article) para o Google
function jsonLd(article) {
    const autores = [PESSOA];
    article.autor.split(' e ').slice(1).forEach(nome => autores.push({ '@type': 'Person', name: nome.trim() }));
    const d = {
        '@context': 'https://schema.org', '@type': 'Article', headline: article.titulo,
        description: article.resumo, image: [imagemAbs(article.imagem)], datePublished: article.data,
        author: autores, publisher: PESSOA, inLanguage: 'pt-BR', articleSection: article.categoria,
        keywords: (article.tags || []).join(', '),
        mainEntityOfPage: `${SITE}/publicacoes/${article.slug}.html`
    };
    if (article.linkExterno) d.isBasedOn = article.linkExterno;
    return JSON.stringify(d, null, 2).replace(/<\//g, '<\\/').split('\n').map(l => '    ' + l).join('\n');
}

// Escapa texto para HTML (atributos e corpo); o conteúdo do artigo já vem em HTML
function esc(v) {
    return String(v ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;').replace(/'/g, '&#x27;');
}

// Function to replace placeholders in template
function generateArticlePage(article) {
    let html = template;

    // Replace all placeholders
    const replacements = {
        '{{TITULO}}': article.titulo,
        '{{SUBTITULO}}': article.subtitulo || article.resumo,
        '{{RESUMO}}': article.resumo,
        '{{SLUG}}': article.slug,
        '{{AUTOR}}': article.autor,
        '{{AUTOR_CARGO}}': article.autorCargo,
        '{{DATA_ISO}}': article.data,
        '{{DATA_FORMATADA}}': article.dataFormatada,
        '{{CATEGORIA}}': article.categoria,
        '{{TEMPO_LEITURA}}': article.tempoLeitura,
        '{{IMAGEM_ABS}}': imagemAbs(article.imagem),
        '{{JSON_LD}}': jsonLd(article),
        '{{IMAGEM}}': article.imagem,
        '{{IMAGEM_ALT}}': article.imagemAlt,
        '{{TAGS}}': article.tags.join(', '),
        '{{TAGS_HTML}}': generateTagsHTML(article.tags),
        '{{LINK_EXTERNO}}': article.linkExterno,
        '{{CONTEUDO}}': article.conteudo || ''
    };

    const semEscape = new Set(['{{CONTEUDO}}', '{{TAGS_HTML}}', '{{JSON_LD}}']);
    for (const [placeholder, value] of Object.entries(replacements)) {
        html = html.split(placeholder).join(semEscape.has(placeholder) ? value : esc(value));
    }

    // Sem link externo, remove o bloco "Leia na publicação original"
    if (!article.linkExterno) {
        html = html.replace(/\n\s*<a href="[^"]*"[^>]*class="original-link"[\s\S]*?<\/a>/, '');
    }

    return html;
}

// Generate a page for each article
const publicacoesDir = path.join(__dirname, 'publicacoes');
if (!fs.existsSync(publicacoesDir)) {
    fs.mkdirSync(publicacoesDir, { recursive: true });
}

let generated = 0;
let errors = 0;

artigosData.artigos.forEach(article => {
    try {
        const html = generateArticlePage(article);
        const filePath = path.join(publicacoesDir, `${article.slug}.html`);
        fs.writeFileSync(filePath, html, 'utf8');
        console.log(`✓ Generated: ${article.slug}.html`);
        generated++;
    } catch (error) {
        console.error(`✗ Error generating ${article.slug}.html:`, error.message);
        errors++;
    }
});

console.log(`\n📄 Summary:`);
console.log(`   Generated: ${generated} pages`);
console.log(`   Errors: ${errors}`);
console.log(`   Total articles: ${artigosData.artigos.length}\n`);
