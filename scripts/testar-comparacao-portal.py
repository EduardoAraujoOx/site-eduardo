"""Exercita a lista e a comparação no portal após a cópia dos dados para o build."""
import json
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

PORTAL = Path(__file__).resolve().parents[1] / 'municipios-na-reforma'
ORIGEM = 'https://portal.test'


def servir(route):
    url = urlsplit(route.request.url)
    if url.hostname != 'portal.test':
        return route.abort()
    if url.path.startswith('/api/'):
        return route.fulfill(json={'ativo': False, 'uf': None})
    arquivo = (PORTAL / (url.path.lstrip('/') or 'index.html')).resolve()
    assert arquivo.is_relative_to(PORTAL)
    route.fulfill(path=str(arquivo))


def testar(browser, largura):
    erros = []
    page = browser.new_page(viewport={'width': largura, 'height': 840})
    page.on('pageerror', lambda erro: erros.append(str(erro)))
    page.route('**/*', servir)
    page.goto(ORIGEM)
    campo = page.locator
    campo('#contexto dl').wait_for()
    campo('#ordemMapa [value=perdas]').click()
    expect(campo('#trilhoLista button').first.locator('.vl.neg')).to_be_visible()
    campo('#toggleNivel [data-nivel=muni]').click()
    campo('#toggleViz [data-viz=tabela]').click()
    campo('#mapaTabela [data-faixa="−5% a +5%"]').click()
    campo('#paginaDepois').click()
    item = campo('#trilhoLista button').first
    codigo = item.get_attribute('data-cod')
    item.click()
    campo('#fichaTitulo').wait_for()
    campo('#anoSel [data-ano="2030"]').click()
    expect(campo('#leituraTitulo')).to_be_visible()
    with page.expect_download() as evento:
        campo('#btnRelatorio').click()
    pdf = evento.value
    assert pdf.suggested_filename.endswith('-2030.pdf')
    assert pdf.path().read_bytes().startswith(b'%PDF-')
    if shutil.which('pdftotext'):
        texto = subprocess.check_output(['pdftotext', str(pdf.path()), '-'], text=True)
        paginas = [p for p in texto.split('\f') if p.strip()]
        assert len(paginas) == 2
        for pagina in paginas:
            assert codigo in pagina and '2030' in pagina
            assert 'NaN' not in pagina and 'undefined' not in pagina
    campo('#btnVoltar').click()
    expect(item).to_be_focused()
    expect(item).to_have_attribute('data-cod', codigo)
    expect(campo('#trilhoContagem')).to_contain_text('31–60')
    expect(campo('#faixaAtiva')).to_contain_text('−5% a +5%')
    campo('#faixaAtiva button').click()
    expect(campo('#faixaAtiva')).to_be_hidden()
    if largura <= 700:
        campo('#navToggle').click()
    campo('[data-view=rankings]').click()
    campo('#rankUF').select_option('ES')
    dados = json.loads((PORTAL / 'data/painel-municipios/ES.json').read_text())['municipios']
    for incluir in (False, True):
        campo('#rankPeq').set_checked(incluir)
        base = [m for m in dados.values() if m['cobertura_anos'] >= 5
                and not m.get('neutro_aproximado') and not m.get('neutro_suspeito')
                and (incluir or m['pop_media'] >= 10000)]
        for classe, sinal in [('neg', -1), ('pos', 1)]:
            n = sum(m['variacao_por_ano']['2033'] * sinal > 0 for m in base)
            expect(campo('#rankResumo dd.' + classe)).to_contain_text(f'{n} ')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    campo('#tabPerdas button').first.click()
    campo('#fichaTitulo').wait_for()
    campo('#btnVoltar').click()
    expect(campo('#rankPeq')).to_be_checked()
    expect(campo('#tabPerdas button').first).to_be_focused()
    assert not erros, erros
    page.close()
    print(f'OK em {largura} px')


if __name__ == '__main__':
    with sync_playwright() as pw:
        navegador = pw.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
        for largura in [360, 768, 1440]:
            testar(navegador, largura)
        navegador.close()
