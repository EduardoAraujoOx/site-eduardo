// Acrescenta à cópia pública os valores municipais antes da conciliação estadual.
// A base de cálculo e os JSONs de origem permanecem intactos.
import {readFileSync, readdirSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';

const fonte = fileURLToPath(new URL('../data/', import.meta.url));
const destino = fileURLToPath(new URL('../municipios-na-reforma/data/painel-municipios/', import.meta.url));
const ler = path => JSON.parse(readFileSync(path, 'utf8'));
const declaracoes = ler(join(fonte, 'reforma-tributaria.json')).dca_detalhes;
const ipca = ler(join(fonte, 'macro-parametros.json')).deflator_ipca_para_2025;
let total = 0;
for (const arq of readdirSync(destino).filter(n => /^[A-Z]{2}\.json$/.test(n))) {
    const caminho = join(destino, arq);
    const estado = ler(caminho);
    for (const [cod, m] of Object.entries(estado.municipios)) {
        for (const [ano, h] of Object.entries(m.historico_por_ano)) {
            const registro = declaracoes[ano]?.[cod];
            if (!registro || !(ipca[ano] > 0)) throw Error('Base histórica incompleta em ' + cod + '/' + ano);
            // Ausência de lançamento é diferente de arrecadação declarada igual a zero.
            h.iss_nominal = registro.valor ?? null;
            h.cota_nominal = registro.cota_parte_icms ?? null;
            h.ipca = ipca[ano];
        }
        total++;
    }
    writeFileSync(caminho, JSON.stringify(estado));
}
if (total !== Object.keys(ler(join(destino, 'index.json')).municipios).length) throw Error('Divergência no número de municípios');
console.log('Série histórica municipal preparada para ' + total + ' municípios.');
