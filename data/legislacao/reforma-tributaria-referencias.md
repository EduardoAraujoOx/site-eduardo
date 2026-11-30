# Legislação da Reforma Tributária — referências verificadas

Compilado em 11/ago/2026, para uso interno pelos scripts e páginas de estudo
deste repositório (`data/build-*.py`, `estudos/ibs-*.html`, `estudos/seguro-receita-*.html`).

**Estado desta compilação:** o Planalto (`planalto.gov.br`) esteve inacessível
(timeout/503) durante toda a sessão em que este arquivo foi montado — não foi
possível baixar o texto integral bruto das três leis diretamente da fonte
primária. Em 11/ago/2026, o autor do site enviou três arquivos com trechos
extraídos de fontes espelho (texto integral da LC 227/2026, o Título III da
LC 227/2026 — arts. 103 a 131 — e os artigos constitucionais da CF/88 com a
redação da EC 132/2023), o que permitiu confirmar literalmente praticamente
todos os dispositivos usados nos cálculos deste site. Trechos marcados
**[LITERAL]** foram conferidos palavra por palavra; trechos marcados
**[PARÁFRASE]** vêm de buscas/resumos e devem ser reconfirmados contra a fonte
primária antes de qualquer uso que exija precisão literal (ex.: citação direta
num estudo publicado).

Fontes primárias (a re-tentar quando o Planalto estiver acessível):
- EC 132/2023: https://www.planalto.gov.br/ccivil_03/constituicao/emendas/emc/emc132.htm
- LC 214/2025: https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp214.htm
- LC 227/2026: https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp227.htm

---

## 1. EC 132/2023 — ADCT (Ato das Disposições Constitucionais Transitórias)

### Art. 128 — extinção gradual do ICMS/ISS
**[PARÁFRASE, uso já validado nos estudos]** A alíquota do ICMS e do ISS é
reduzida a cada ano, de 2029 a 2032, à razão de um décimo, e extinta em 2033.
Parâmetro `fa` em `data/build-ibs-projecao-nacional.py` e
`estudos/ibs-projecao-arrecadacao-*.html`.

### Art. 130 — alíquotas de referência e neutralidade
**[LITERAL]** Caput: *"Resolução do Senado Federal fixará, para todas as
esferas federativas, as alíquotas de referência dos tributos previstos nos
arts. 156-A e 195, V, da Constituição Federal, observados a forma de cálculo e
os limites previstos em lei complementar, de forma a assegurar:"*

- **Inciso I**: *"de 2027 a 2033, que a receita da União com a contribuição
  prevista no art. 195, V, e com o imposto previsto no art. 153, VIII, todos
  da Constituição Federal, seja equivalente à redução da receita"* (CBS/IS —
  neutralidade federal).
- **Inciso II**: *"de 2029 a 2033, que a receita dos Estados e do Distrito
  Federal com o imposto previsto no Art. 156-A da Constituição Federal seja
  equivalente à redução"* (do ICMS) — base da neutralidade estadual que
  fundamenta a razão bolo/PIB usada no Estudo 11.
- **Inciso III**: *"de 2029 a 2033, que a receita dos Municípios e do
  Distrito Federal com o imposto previsto no art. 156-A seja equivalente à
  redução da receita do imposto previsto no art. 156, III"* (do ISS) —
  idem, para municípios.

§4º/§5º (Teto de Referência, **[PARÁFRASE]**): compara a média 2029-2033 de
CBS+Imposto Seletivo+IBS com a média 2012-2021 de IPI+ICMS+ISS+PIS/Cofins+
IOF-seguros; se ultrapassado, reduz a alíquota a partir de 2035 — fora do
horizonte de todos os estudos deste site, não usado nos cálculos.

### Art. 131 — implementação progressiva do IBS e transição histórico→destino
**[PARÁFRASE — confirmar literal quando possível]** §1º, I-II: fixa α_a
(fração do IBS bruto pelo critério histórico) em 80% para 2029-2032 e 90%
para 2033. A partir de 2034, reduz o valor de 2033 em 1/45 a cada ano, até
zero em 2078 (100% destino) — "os 50 anos de transição" (2029-2078). Usado em
`data/build-ibs-projecao-longo-prazo.py`.

### Art. 132 — Seguro-Receita
**[PARÁFRASE, caput já citado nos estudos]**: do imposto apurado com base nas
alíquotas de referência (art. 130), deduzida a retenção do art. 131 §1º, será
retido 5% para distribuição aos entes com as menores razões entre (I) o valor
apurado com base nas alíquotas de referência e (II) a receita média (art.
131, §2º, I-III), limitada a 3x a média nacional por habitante da esfera.
Regulamentado por LC 227/2026 art. 117. Esse percentual de 5% permanece
constante até 2077, só caindo (linearmente, até 0% em 2097) a partir de 2078
— fora do horizonte de todos os estudos deste site.

---

## 2. LC 214/2025

### Arts. 361-365 — cálculo da alíquota de referência
**[LITERAL — confirmado 11/ago/2026 via arquivo enviado pelo autor do site]**
Para cada ano da transição (2029 a 2033), a lei fixa a alíquota de referência
(estadual e municipal, separadamente) exigindo equivalência entre (i) a razão
apurada para o(s) ano(s)-base mais recente(s) disponíveis e (ii) **"a média da
razão entre a receita de referência dos Estados [ou dos Municípios] e o PIB
nos anos de 2024 a 2026"** (redação idêntica nos §§1º/2º dos cinco artigos).
Ex., art. 361, §1º: *"A alíquota de referência do IBS estadual para 2029 será
fixada de forma que haja equivalência entre: I - a razão entre a soma dos
valores de que tratam os incisos I e III do caput deste artigo e o PIB em
2027; e II - a média da razão entre a receita de referência dos Estados e o
PIB nos anos de 2024 a 2026."* Isso **confirma literalmente e exatamente** o
método usado no Estudo 11 (`razao_referencia` = ICMS+ISS+FECOP médio /
PIB médio, 2024-2026, aplicado ao PIB projetado) — não é uma aproximação
nossa, é a fórmula legal. Regulamenta o mecanismo de neutralidade do ADCT
art. 130, II e III (acima). Base de `razao_referencia` em
`data/build-ibs-projecao-nacional.py`.

### Art. 43 — período de apuração mensal do IBS
**[PARÁFRASE, via Resolução CGIBS nº 14/2026]**: o período de apuração do IBS
é mensal.

---

## 3. LC 227/2026

### Art. 47 — obrigações do CGIBS (estimativa de arrecadação, orçamento)
**[PARÁFRASE]** incisos I-II e §1º: determina a publicação, até 31/jul de
cada ano, da estimativa de arrecadação do IBS para o exercício seguinte, da
proposta de percentual destinado ao financiamento do CGIBS, e da metodologia
de cálculo. Ver Resolução CGIBS nº 14/2026 (2027, ano-teste, alíquota 0,1%).

### Art. 51 — financiamento do CGIBS (taxa `ca`)
**[LITERAL — confirmado 11/ago/2026]**

> Art. 51. Nos exercícios financeiros de 2026 a 2032, o percentual do produto
> da arrecadação do IBS destinado ao financiamento do CGIBS de que trata o
> inciso I do caput do art. 47 desta Lei Complementar:
>
> I - será de:
> a) até 100% (cem por cento), limitado ao montante aprovado no orçamento do
> CGIBS, no exercício financeiro de 2026 [...]; e
> b) até 50% (cinquenta por cento) nos exercícios financeiros de 2027 e 2028; e
>
> II - não poderá ser superior a:
> a) 2% (dois por cento) no exercício financeiro de 2029;
> b) 1% (um por cento) no exercício financeiro de 2030;
> c) 0,67% (sessenta e sete centésimos por cento) no exercício financeiro de
> 2031; e
> d) 0,5% (cinco décimos por cento) no exercício financeiro de 2032.

Confirma **exatamente** o parâmetro `ca` já usado nos estudos para 2029-2032
(2,00% / 1,00% / 0,67% / 0,50%). A lei só fixa teto explícito até 2032 — o
valor de 2033 em diante (mantido em 0,50%, com `estimated: true` no código)
continua sendo extrapolação nossa, não uma exigência legal, mas é a hipótese
mais razoável (piso já atingido em 2032, sem indicação de queda adicional).

### Arts. 105-111 — apuração da Receita-Base (cadeia completa)
**[LITERAL — confirmado 11/ago/2026]** O Capítulo II do Título III define,
em cadeia, como se chega à Receita-Base de cada ente:

> Art. 105, parágrafo único. A Receita-Base de cada ente federativo
> corresponde à receita inicial, apurada nos termos do art. 106, após os
> ajustes de que tratam os arts. 107 a 111 desta Lei Complementar.
>
> Art. 109. De 2029 a 2077, serão retidos do produto da arrecadação do IBS
> destinada a cada Estado e Município e ao Distrito Federal, nos termos do
> art. 108 desta Lei Complementar: I - de 2029 a 2032, 80% (oitenta por
> cento); II - em 2033, 90% (noventa por cento); e III - de 2034 a 2077,
> percentual correspondente ao aplicado em 2033, reduzido à razão de 1/45
> (um quarenta e cinco avos) por ano.
>
> Art. 110. De 2029 a 2096, serão retidos [...], após a retenção de que trata
> o art. 109 [...]: I - de 2029 a 2077, 5% (cinco por cento); e II - de 2078
> a 2096, o percentual [...] reduzido à razão de 1/20 (um vinte avos) por
> ano.
>
> Art. 111. Considera-se Receita-Base de cada Estado e Município e do
> Distrito Federal o produto da arrecadação apurado nos termos do art. 108,
> **após as retenções de que tratam os arts. 109 e 110** desta Lei
> Complementar [...].

**Confirma exatamente** os parâmetros α_a (art. 109 → 80%/2029-2032, 90%/2033,
-1/45 ao ano/2034-2077) e ρ (art. 110 → 5%/2029-2077, -1/20 ao ano/2078-2096)
já usados em `data/build-ibs-projecao-longo-prazo.py` e
`data/build-seguro-receita-repasses.py`, sem nenhuma divergência. E **resolve
definitivamente** a dúvida sobre a natureza da Receita-Base: ela é apurada
**depois** de retirados tanto o bolo histórico (art. 109) quanto o bolo do
Seguro-Receita (art. 110) — ou seja, é especificamente a parcela **destino**
que fica retida com o ente (φ^dest), não o IBS total do ente.

### Arts. 114-116 — critério histórico (transição)
**[LITERAL — confirmado 11/ago/2026]** Definem o Coeficiente de Participação
de Transição, base do `φ^CPT` usado em `coeficientes-uf.json`, calculado
a partir do DCA/Siconfi. O ponto central, art. 115,
caput, incisos I e III:

> I - para os Estados: a) a arrecadação com o ICMS, **após a aplicação do
> disposto na alínea "a" do inciso IV do caput do art. 158 da Constituição
> Federal** [...];
> [...]
> III - para os Municípios: a) a arrecadação do imposto de que trata o
> inciso III do caput do art. 156 [ISS]; e b) **a parcela creditada na forma
> da alínea "a" do inciso IV do caput do art. 158** da Constituição Federal
> [a cota-parte de ICMS já recebida pelo Município].

Isso confirma literalmente o relato do contato do autor do site (seção 5
abaixo): o φ^CPT de cada Estado já é apurado **líquido** da cota-parte de
ICMS que ele repassa aos seus Municípios (art. 158, IV, "a"), e o φ^CPT de
cada Município já **inclui** a cota-parte de ICMS que ele efetivamente
recebe. A divisão estado/município do histórico está, portanto, embutida no
próprio coeficiente — nenhum ajuste adicional é necessário nem correto.
**Importante:** essa cota-parte histórica (art. 158, IV, "a", §1º) usa o
critério **antigo do ICMS** — 65% no mínimo por valor adicionado + até 35%
por lei estadual —, diferente do critério **novo** do IBS-destino (art. 158,
IV, "b", §2º — população/educação/ambiental/igualitário, ver CF art. 158
abaixo). São dois critérios de cota-parte municipal diferentes, cada um
aplicável a uma fatia diferente da receita.

### Art. 117 — Seguro-Receita (regulamentação)
**[LITERAL — confirmado 11/ago/2026]** "Da distribuição complementar para os
entes federativos com maior perda de participação relativa na receita":
nivelamento sequencial entre os entes de menor razão entre:

> I - a média, nos 12 (doze) meses anteriores, da receita mensal do IBS
> apurada com base nas alíquotas de referência, nos termos do art. 108 desta
> Lei Complementar, **após a aplicação do disposto na alínea "b" do inciso IV
> do caput do art. 158** da Constituição Federal; e
>
> II - a receita média de referência ajustada, calculada nos termos dos §§
> 3º a 6º deste artigo [receita média de referência do art. 115, limitada a
> 3x a média per capita da esfera].

Implementado em `data/build-seguro-receita-repasses.py`. **Nuance
importante, ainda não refletida no código:** diferente do histórico (que já
nasce líquido/bruto de cota-parte por natureza do próprio dado-fonte, ver
arts. 114-116 acima), aqui é a **própria lei** que manda calcular o
numerador da razão do Estado **já líquido** dos 25% que serão repassados aos
Municípios via cota-parte do IBS-destino (art. 158, IV, "b"). Ou seja, o
nivelamento do Seguro-Receita compara Estados e Municípios **cada um já com
sua fatia líquida/recebida da cota-parte**, não a receita bruta do IBS-destino
estadual antes da partilha. Isso é consistente com a leitura de que φ^dest
deveria ser calculado por esfera (estado vs. município) já considerando a
cota-parte — mas não da forma que o Estudo 06/12 fazem hoje (ver "Implicação
para os estudos" abaixo).

### Art. 118 — Receita-Base do Estado (dedução e repasse da cota-parte municipal)
**[LITERAL — colado pelo autor do site, 11/ago/2026]**

> Art. 118. A Receita-Base de cada Estado apurada nos termos do art. 111 desta
> Lei Complementar:
>
> I - será acrescida das multas punitivas e dos juros de mora sobre elas
> incidentes na hipótese em que o ente federativo tenha promovido a
> fiscalização nos termos dos §§ 1º e 2º do art. 4º desta Lei Complementar;
>
> II - será deduzida, a cada período de determinação do montante do produto
> da arrecadação a ser distribuído:
>
> a) do montante correspondente à compensação ou ao ressarcimento do saldo
> credor de ICMS do respectivo Estado;
>
> b) do montante correspondente à compensação devida pelo Estado em função da
> existência em estoque, em 31 de dezembro de 2032, de mercadoria sujeita ao
> regime de substituição tributária relativamente ao ICMS; e
>
> c) do montante correspondente à devolução específica de IBS a pessoas
> físicas, nos termos previstos em lei estadual.
>
> [...]
>
> § 2º Do montante apurado na forma do caput deste artigo, será deduzida a
> parcela destinada ao Fundo de Combate à Pobreza do Estado, no percentual
> previsto na respectiva legislação.
>
> § 3º Do montante apurado na forma do § 2º deste artigo, será deduzida a
> parcela pertencente aos Municípios do Estado, nos termos da alínea "b" do
> inciso IV do caput do art. 158 da Constituição Federal, a qual será
> distribuída nos termos do art. 128 desta Lei Complementar.
>
> § 4º Do montante apurado na forma do § 3º deste artigo e do valor destinado
> ao Fundo de Combate à Pobreza do Estado, serão deduzidos:
>
> I - o percentual previsto no inciso II do caput do art. 212-A da
> Constituição Federal destinado ao Fundo de Manutenção e Desenvolvimento da
> Educação Básica e de Valorização dos Profissionais da Educação (Fundeb); e
>
> II - o percentual destinado ao financiamento do CGIBS.
>
> § 5º Os valores apurados na forma do § 3º deste artigo e os valores
> destinados ao Fundo de Combate à Pobreza, após as deduções a que se refere
> o § 4º deste artigo, serão transferidos aos Estados, no prazo estabelecido
> no § 3º do art. 104 desta Lei Complementar.
>
> § 8º O CGIBS deverá distribuir, de forma segregada, os recursos de que
> trata este artigo.

**Confirmado (art. 111, acima):** a Receita-Base de que trata o caput deste
artigo é, de fato, especificamente a parcela **destino** do IBS estadual —
apurada após as retenções do histórico (art. 109) e do Seguro-Receita (art.
110). É sobre ELA, depois do Fundo de Combate à Pobreza (§2º), que incide a
cota-parte municipal de 25% (§3º: *"será deduzida a parcela pertencente aos
Municípios do Estado, nos termos da alínea 'b' do inciso IV do caput do art.
158 [...], a qual será distribuída nos termos do art. 128"*) — não sobre o
IBS estadual total. O art. 119 (Município) e o art. 120 (DF), por
contraste, **não têm** dedução de cota-parte equivalente — confirma que só o
Estado repassa cota-parte ao Município, nunca o contrário.

### Art. 128 — critérios de distribuição da cota-parte municipal
**[LITERAL — colado pelo autor do site, 11/ago/2026]**

> Art. 128. O CGIBS transferirá aos Municípios o valor a eles pertencente nos
> termos da alínea "b" do inciso IV do caput do art. 158 da Constituição
> Federal, e retido nos termos do § 3º do art. 118 desta Lei Complementar,
> observados os seguintes critérios de distribuição previstos no § 2º do
> art. 158 da Constituição Federal:
>
> I - 80% (oitenta por cento) na proporção da população;
>
> II - 10% (dez por cento) com base em indicadores de melhoria nos resultados
> de aprendizagem e de aumento da equidade, considerado o nível
> socioeconômico dos educandos, de acordo com o que dispuser lei estadual;
>
> III - 5% (cinco por cento) com base em indicadores de preservação
> ambiental, de acordo com o que dispuser lei estadual;
>
> IV - 5% (cinco por cento) em montantes iguais para todos os Municípios do
> Estado.
>
> § 1º Do montante destinado a cada Município, nos termos do caput deste
> artigo serão deduzidos:
>
> I - o percentual previsto no inciso II do caput do art. 212-A da
> Constituição Federal destinado ao Fundeb; e
>
> II - o percentual destinado ao financiamento do CGIBS.
>
> § 2º O valor apurado na forma do caput deste artigo, após as deduções a que
> se refere o § 1º deste artigo, será transferido ao Município no prazo
> estabelecido no § 3º do art. 104 desta Lei Complementar.

**Confirma o relato do contato do autor do site:** o CGIBS transfere direto
ao Município ("O CGIBS transferirá aos Municípios..."), sem o Estado como
intermediário — diferente da sistemática do ICMS/cota-parte tradicional.

---

## 4. CF/88, art. 158 (redação dada pela EC 132/2023)

**[LITERAL — confirmado 11/ago/2026, via arquivo enviado pelo autor do site]**

> Art. 158. Pertencem aos Municípios: [...]
>
> IV - 25% (vinte e cinco por cento):
> a) do produto da arrecadação do imposto do Estado sobre operações relativas
> à circulação de mercadorias [...] [ICMS];
> b) do produto da arrecadação do imposto previsto no art. 156-A [IBS]
> distribuída aos Estados.
>
> § 1º As parcelas [...] mencionadas no inciso IV, "a" [ICMS], serão
> creditadas conforme os seguintes critérios: I - 65% (sessenta e cinco por
> cento), no mínimo, na proporção do valor adicionado [...]; II - até 35%
> (trinta e cinco por cento), de acordo com o que dispuser lei estadual,
> observada [...] a distribuição de, no mínimo, 10 pontos percentuais com
> base em indicadores de melhoria [...] educação [...].
>
> § 2º As parcelas [...] mencionadas no inciso IV, "b" [IBS-destino], serão
> creditadas conforme os seguintes critérios: I - 80% (oitenta por cento) na
> proporção da população; II - 10% (dez por cento) com base em indicadores de
> melhoria nos resultados de aprendizagem e de aumento da equidade [...];
> III - 5% (cinco por cento) com base em indicadores de preservação
> ambiental [...]; IV - 5% (cinco por cento) em montantes iguais para todos
> os Municípios do Estado.

**Ponto central confirmado:** são **dois critérios de cota-parte municipal
totalmente diferentes**, aplicados a bases diferentes. O ICMS (§1º) segue o
critério tradicional, majoritariamente por **valor adicionado** (65% mínimo)
— reflete onde a atividade econômica ocorre. O IBS-destino (§2º) segue um
critério **novo**, majoritariamente por **população** (80%) — não tem
relação com o local de consumo dentro do Estado. É o mesmo critério do art.
128 da LC 227/2026 (idêntico, ver seção 3 acima).

### Implicação para os estudos — achado estrutural (não implementado, decisão pendente do autor do site)

Com os arts. 105-120 da LC 227/2026 e o art. 158 da CF/88 lidos por inteiro,
dá para fechar a questão que ficou em aberto: **o mecanismo legal não calcula
um φ^dest por Município.** Ele funciona assim, para a fatia destino:

1. O art. 108 apura, operação a operação, a receita de destino de cada
   **Estado** (é aqui que entra o conceito de "destino" — o local da
   operação, art. 106, §1º, II). Não há apuração de destino por Município
   nessa etapa; o Município só aparece nas mesmas regras do art. 106-108,
   como um ente equivalente ao Estado (a lei trata "Estado, Distrito Federal
   e Município" em paralelo o tempo todo em relação a bens/serviços cuja
   competência de destino é municipal — ISS/serviços — mas a fatia de
   **IBS de competência estadual** distribuída aos Municípios não vem de
   uma apuração de destino municipal; vem da cota-parte).
2. A Receita-Base do Estado (art. 111 = pós-retenção histórico + Seguro-
   Receita, isto é, especificamente destino) é reduzida pelo Fundo de
   Combate à Pobreza e então, por força do art. 118, §3º c/c art. 158, IV,
   "b", 25% dela é separada e repassada aos Municípios do Estado — **não
   proporcionalmente a onde o consumo ocorreu dentro do Estado**, e sim
   pelos critérios do art. 128/158 §2º: 80% população, 10% educação-
   equidade, 5% ambiental, 5% igualitário entre Municípios.

Ou seja: **a fatia municipal do IBS-destino não é "o IBS que o Município
teria arrecadado como destino", é uma redistribuição do bolo destino
estadual por população/educação/ambiente** — um critério redistributivo, não
um critério de destino per se. Isso é estruturalmente diferente do que a
estimativa de Gobetti e Monteiro (IPEA, 2023) tenta capturar (que é uma
participação relativa estado/município na base tributável, no espírito de
"quem geraria mais IBS-destino se fosse cobrado separadamente"), e também
diferente de simplesmente aplicar 25%/75% sobre o φ^dest já calculado por
esfera nos estudos.

**Primeira correção, 11/ago/2026 (parcialmente superada — ver abaixo).**
Estudo 06, Estudo 03 (ES), Estudo 12 e a extensão de longo prazo trocaram o
`φ^dest_município` (que vinha da variação relativa específica por UF de
Gobetti e Monteiro, Tabela 2 do paper) por **25% fixo do `φ^dest_estado` da
mesma UF** — só a fração de cota-parte (CF art. 158, IV, "b"; LC 227/2026
arts. 118, §3º, e 128), mantendo Gobetti e Monteiro como fonte do
`φ^dest_estado`.

**Achado adicional, mesma data:** essa correção capturava só a cota-parte,
não a segunda perna do problema. **LC 214/2025, art. 361** fixa, separada e
independentemente, uma "alíquota de referência **estadual**" (inciso I) e
uma "alíquota de referência **municipal**" (inciso II) — não uma derivada da
outra. E o próprio Gobetti e Monteiro, na Carta de Conjuntura 60 (IPEA, 28
ago. 2023, p. 3), descrevem o efeito redistributivo como a combinação de
**três** mudanças, não duas: *"i) substituição do ICMS por um imposto
estadual no destino; ii) redistribuição da cota-parte municipal do imposto
estadual com base em novos critérios [...]; e iii) substituição do ISS por
um imposto municipal de base ampla e também cobrado no destino."* O item
(iii) — a parcela municipal do IBS, sucessora do ISS, cobrada no destino e
pertencente diretamente ao Município (não uma cota-parte de nada) — não
tinha nenhuma contrapartida no modelo com 25% fixo. Reproduzido de:
`swgobetti@gmail.com`; Gobetti, S. W.; Monteiro, P. K. *Impactos
redistributivos da reforma tributária: estimativas atualizadas.* Carta de
Conjuntura n. 60, Nota de Conjuntura 18. IPEA, 28 ago. 2023. Disponível em
<https://repositorio.ipea.gov.br/bitstreams/079492a6-d88a-42ac-bd75-127454c35f23/download>.

**Segunda correção, ago/2026 (vigente).** O site passou a usar uma
estimativa própria e independente do coeficiente de destino — POF
2017-2018 × Censo 2022 (<a href="/estudos/ibs-destino-pof-censo.html">Estudo
13</a>) —, aplicada às duas esferas a partir da MESMA participação da UF no
consumo nacional (φ_UF), já que a parcela estadual e a municipal do IBS
incidem sobre a mesma base (LC 214/2025 art. 361 confirma que "IBS
estadual" e "IBS municipal" são duas alíquotas de referência sobre a mesma
base de consumo, não bases diferentes):

$$\text{Estado}_{UF} = \varphi_{UF} \times 0{,}75\,\frac{r_E}{r_E+r_M}
\qquad
\text{Município}_{UF} = \varphi_{UF} \times \left(\frac{r_M + 0{,}25\,r_E}{r_E+r_M}\right)$$

onde $r_E$ e $r_M$ são as alíquotas de referência estadual e municipal
(LC 214/2025 art. 361). O fator $0{,}75$/$0{,}25$ é a cota-parte municipal
do IBS estadual (mesma base legal acima). Gobetti e Monteiro (IPEA, 2023)
deixou de ser insumo do modelo em qualquer esfera — permanece só como
fonte de comparação nos Estudos 07 e 13.

Arquivos alterados: `estudos/ibs-projecao-arrecadacao-br.html`,
`estudos/ibs-projecao-arrecadacao-es.html`,
`estudos/ibs-projecao-longo-prazo.html`,
`data/build-rateio-destino-municipios.py`,
`data/build-seguro-receita-repasses.py`,
`data/build-seguro-receita-repasses-longo-prazo.py`,
`data/build-phi-dest-pof-censo.py` (fonte de φ_UF, `data/phi-dest-pof-censo.json`).

**Rateio entre municípios individuais de uma mesma UF** (Estudo 12,
inalterado pela segunda correção): usa o critério do art. 128 — 80%
população + 5% igualitário (valores exatos da lei, usando
`data/populacao-municipios-media-2019-2026.json`, IBGE) + 10%
educação-equidade + 5% ambiental (art. 128, incisos II e III — dependem de
indicadores fixados por lei estadual; nenhum Estado regulamentou ainda,
então são aproximados pelo mesmo critério populacional do inciso I). Na
prática: 95% população + 5% igualitário, até que algum Estado regulamente
os 15% restantes.

**Terceira correção, ago/2026 (vigente).** A segunda correção aproximava
$r_E$/$r_M$ pela razão real ICMS/ISS de um único ano (2025). O texto do
art. 361, §§1º/2º, manda algo mais específico: *"a média da razão entre a
receita de referência [dos Estados / dos Municípios] e o PIB nos anos de
2024 a 2026"* — não uma razão entre dois totais de um ano só. $r_E$/$r_M$
passaram a ser calculados como a média, entre 2024 e 2025 (dois anos
fechados; 2026 fica de fora por ainda estar incompleto na data de cálculo
— decisão do autor do site, 12/ago/2026), da razão (receita de
referência/PIB) de cada esfera: receita de referência dos Estados =
ICMS + FECOP; dos Municípios = ISS (SICONFI/STN DCA Anexo I-C; PIB nominal
de `data/macro-parametros.json`). O cálculo é feito uma única vez em
`data/build-phi-dest-pof-censo.py` (função `compute_frac_estado_muni`) e
gravado em `data/phi-dest-pof-censo.json` (`frac_estado_pct`,
`frac_muni_pct`) — os seis consumidores (3 páginas HTML + 3 scripts
Python) leem esses dois campos em vez de recalcular a razão localmente.
Resultado: $r_E$/$r_M$ (antes da cota-parte) foi de 85,06%/14,94% (só
2025, sem FECOP) para 85,41%/14,59% (média 2024-2025, com FECOP incluído
em $r_E$ — mesmo tratamento que o Estudo 11 já dá ao FECOP na receita de
referência combinada); a fração final aplicada a φ_UF foi de
63,7971%/36,2029% para 64,0573%/35,9427% (estado/município). Efeito no
Espírito Santo: φ_ES^dest (estado) subiu de 1,1000% para 1,1045%.

Datasets regenerados: `data/phi-dest-pof-censo.json`,
`data/rateio-destino-municipios.json`, `data/seguro-receita-repasses.json`,
`data/seguro-receita-repasses-longo-prazo.json`.

**Pendência conhecida:** o ano de 2026 ainda fica de fora da média (só
2024-2025), então $r_E$/$r_M$ não são, ainda, o triênio 2024-2026 completo
que o art. 361 usa para fixar a alíquota de referência definitiva de 2029.
Quando o DCA de 2026 fechar (2027), recalcular incluindo o terceiro ano.
Também permanece em aberto a possibilidade de, no futuro, desmembrar o
Estudo 11 numa trajetória separada por esfera (hoje só projeta uma receita
de referência combinada) para dar mais precisão a $r_E$/$r_M$ nos anos
projetados (2029 em diante) — hoje a fração é fixa a partir da base
2024-2025 e não evolui com a trajetória.

**Quarta mudança, ago/2026 (vigente): projeção em R$ constantes de 2025
(sem IPCA).** Até esta data, a trajetória de PIB usada para projetar o
bolo nacional (Estudo 11 e extensão de longo prazo) compunha crescimento
real E inflação projetada (Focus/IFI): `PIB(t) = PIB(t-1) × (1+g) ×
(1+IPCA)`. Isso tornava todo R$ reportado um valor nominal (a preços
correntes daquele ano futuro) — inofensivo em horizontes curtos, mas
problemático na extensão de longo prazo (até 2077): 44 anos de inflação
projetada composta (3% a.a.) multiplicam qualquer valor por
aproximadamente 3,5×, tornando R$ de 2077 incomparável a olho nu com R$ de
hoje sem uma etapa extra de deflação que o leitor teria que fazer sozinho.
Decisão (autor do site, 12/ago/2026): parar de compor o IPCA. A trajetória
de PIB soma só o crescimento real projetado a partir do PIB nominal de
2025 (ano-base, onde nominal e real coincidem): `PIB(t) = PIB(t-1) ×
(1+g)`. O IPCA projetado continua registrado nos datasets e tabelas, só
como referência, mas não entra mais na conta. Efeito: todos os valores em
R$ de "projecao"/"macro_path" no Estudo 11, na extensão de longo prazo e
nos Estudos 06/03 (que consomem `ibs_historico`/`ibs_destino_liquido`
diretamente do Estudo 11) passaram a ser R$ constantes de 2025, não mais
R$ nominais de cada ano futuro — mesma base da coluna `bolo_real_2025` já
usada para a série histórica (2013-2025). Como é uma mudança de escala
pura (todo valor futuro fica menor, na mesma proporção), percentuais e
razões (ex.: delta% de cada UF vs. contrafactual) não mudam.

Arquivos alterados: `data/build-ibs-projecao-nacional.py`,
`data/build-ibs-projecao-longo-prazo.py`, `data/build-nota-tecnica-pdf.py`,
`data/build-ibs-projecao-nacional-xlsx.py`,
`estudos/ibs-projecao-nacional.html`,
`estudos/ibs-projecao-longo-prazo.html`,
`estudos/ibs-projecao-arrecadacao-br.html`,
`estudos/ibs-projecao-arrecadacao-es.html` (labels/prosa; a lógica de
cálculo destas duas últimas não mudou, só os valores que consomem prontos
do Estudo 11). O campo `pib_nominal` do array `projecao`/`macro_path` foi
renomeado para `pib_real`; o array `historico` manteve `pib_nominal`
inalterado (é dado observado, não projeção).

**Testado e descartado, ago/2026: janela de PIB histórico estendida para
2005-2025.** Para comparar a premissa de crescimento real de longo prazo
(IFI, 2,2% a.a., continuada de 2034 a 2077) com uma média histórica,
`data/collect-macro-focus-ifi.py` chegou a coletar BCB/SGS série 1207 de
2005 em diante. Resultado do teste: CAGR real 2005-2025 (20 anos) = 3,55%
a.a.; CAGR real 2013-2025 (12 anos, pós-superciclo de commodities) = 1,75%
a.a. A premissa da IFI ficava entre as duas janelas. **Decisão (autor do
site, 12/ago/2026): manter a premissa da IFI (2,2% a.a.), não trocar pela
média histórica.** Motivo: séries de Contas Nacionais tão longas correm o
risco de atravessar mudanças de metodologia (rebase de ano-referência,
revisões retroativas do IBGE) sem que isso fique visível só olhando os
números — comparar médias de janelas diferentes nessas condições pode
levar a uma conclusão equivocada sobre qual taxa é "mais real". A coleta
foi revertida para a janela original (2013-2025, a mesma do restante do
Estudo 11) em `data/collect-macro-focus-ifi.py` e `data/macro-parametros.json`.

**Pendência em aberto (não implementada): granularidade de município para
a fatia "própria" do IBS-municipal.** A POF não abre por município, só por
UF — inviabilizando replicar a fórmula POF×Censo em nível de cidade. O
próprio paper de Gobetti e Monteiro (2023, p. 2) registra que pretendiam
fazer exatamente isso com dados de renda municipal do Censo 2022, mas que
"tais dados ainda não estão disponíveis ao público" na época. Em ago/2026,
essa lacuna parece ter sido preenchida: a tabela SIDRA 10296 (Censo 2022,
módulo Trabalho e Rendimento) publica rendimento domiciliar per capita por
município (nível N6), e o IBGE já divulgou o valor médio por cidade
publicamente. Um proxy baseado em ISS declarado por município (SICONFI)
foi descartado por reintroduzir o viés de origem que a mudança para
POF×Censo já corrigiu em nível de UF (ISS hoje é cobrado na origem, não no
destino). Renda per capita tem uma limitação própria: consumo é uma função
côncava da renda (famílias mais pobres consomem quase 100% da renda;
famílias mais ricas poupam uma fração maior), então usar renda linearmente
como proxy de consumo tende a superestimar a fatia de municípios ricos.

**Implementado, ago/2026 (autor do site autorizou após a discussão acima).**
`data/collect-censo-2022-renda-municipios.py` coleta o rendimento
domiciliar per capita médio de 2022 por município (SIDRA tabela 10295,
variável 13431, nível N6; 5.570 municípios, 1 sem dado por amostra
insuficiente — Boa Esperança do Norte/MT, com fallback para a média da UF).

`data/build-rateio-destino-municipios.py` foi reescrito para separar,
dentro da fatia municipal de cada UF, as duas fontes que a lei distingue:

  - **cota-parte** (25% do destino do estado, CF art. 158, IV, "b") =
    Estado_UF / 3 (já que 0,25/0,75 = 1/3 da fatia estadual) — continua
    rateada entre os municípios pelo critério do art. 128 (95% população +
    5% igualitário, como antes);
  - **destino próprio** (sucessor do ISS, LC 227/2026 art. 106) =
    Município_UF − cota_parte_UF — agora rateada por renda domiciliar per
    capita × população (o proxy de intensidade de consumo por município,
    já que a POF não abre por município), não mais por população pura.

`phi_dest_m = cota_parte_m + propria_m` — por construção, a soma continua
batendo com o agregado por UF (verificado no script). `data/build-seguro-receita-repasses.py`,
`data/build-seguro-receita-repasses-longo-prazo.py` e
`data/build-seguro-receita-planilha.py` foram regenerados sobre o novo
rateio (o total do fundo por ano não muda; a lista de quem se qualifica
mudou, de 763 para 1.115 dos 5.596 entes, porque a distribuição
intra-UF mudou). A limitação do proxy de renda (viés a favor de
municípios mais ricos) permanece documentada, não corrigida — não há
dado público de propensão a consumir por município.

Explicação acessível e sempre visível (fora de `<details>`) dos cinco
passos completos, do bolo nacional ao repasse anual por município, com um
exemplo numérico (Vitória/ES, 2033): seção "Como chegamos a esse número,
cidade por cidade" em `estudos/seguro-receita-repasses.html`, logo acima
das tabelas.

---

## 5. Relato direto (contato do autor do site, ago/2026) — não é fonte legal

Resumo da mensagem recebida (contexto no histórico da conversa, não citável
como fonte primária num estudo): a partir de 2029 existem "3 tipos de IBS"
(1 — Transição/histórico, 2 — Seguro-Receita, 3 — IBS Destino); os tipos 1 e 2
já têm coeficiente líquido de cota-parte municipal (não precisa aplicar de
novo); só o tipo 3 passa pela cota-parte do art. 128/158 CF; o CGIBS manda
direto ao município, sem passar pelo estado. **Confirmado pela leitura
literal dos arts. 105-120 (seção 3 acima):** o tipo 1 (art. 115, I "a" vs.
III "b") já é líquido/creditado por natureza do dado-fonte; o tipo 2 (art.
117, I) usa expressamente a receita "após a aplicação" da cota-parte b) do
art. 158; e o tipo 3 é exatamente a Receita-Base do art. 111/118 §3º, de onde
saem os 25% do art. 128. O único ponto do relato que a leitura da lei
qualifica melhor é o "CGIBS manda direto ao município": tecnicamente o art.
118, §3º diz que a parcela municipal é **deduzida da Receita-Base do
Estado** e "distribuída nos termos do art. 128" — o art. 128 confirma que
quem executa essa distribuição é o próprio CGIBS ("O CGIBS transferirá aos
Municípios [...]"), então o Estado nunca chega a ter esse valor em caixa; a
transferência é direta, como relatado.

---

## 6. Correções e decisões registradas, set/2026

**Correção, 08/set/2026 (vigente, PR #265): receita estadual do DF soma o
ISS que arrecada como esfera única.** O DF não tem municípios (art. 115,
LC 227/2026), então todo o ISS que arrecada deveria contar como receita
"estadual" — mas duas fórmulas omitiam essa soma: (a) `r_estado`
(base do coeficiente neutro/contrafactual) não somava `+iss` para o DF; (b)
`coefCPT` lia `coeficiente_estado_pct` (só ICMS+FECOP) em vez de
`coeficiente_total_pct` (ICMS+FECOP+ISS) para o DF — este segundo ponto
afeta valores em R$ reais da transição 2029-2033, não só a comparação com
Gobetti e Monteiro. Corrigido em `data/build-resultados-consolidados.py`,
`data/build-phi-dest-pof-censo.py`, `data/build-rateio-destino-municipios.py`
e nas três páginas que replicam a fórmula em JS (`ibs-projecao-arrecadacao-br.html`,
`ibs-projecao-arrecadacao-es.html`, `ibs-projecao-longo-prazo.html`).
Efeito: receita estadual do DF em 2031 subiu de R$ 15,1 bi para R$ 19,1 bi;
a divergência do DF vs. a base 2025 de Gobetti e Monteiro, antes +30,7%
(sinalizada como discrepância grande), caiu para -0,001% (dentro da margem
esperada). Não afeta nenhuma outra UF, inclusive o ES (confirmado por
regeneração e comparação bit a bit dos artefatos dependentes).

**Pendência conhecida, não implementada (decisão do autor do site,
set/2026): divergência de AM, GO e MT vs. Gobetti e Monteiro.** Uma
documento de terceiros (publicidade não confirmada; não reproduzido neste
repositório) indica que a LC 227/2026 exige somar de volta, à base do
coeficiente histórico desses três estados especificamente, valores de
"fundos vinculados a diferimento/regime especial de ICMS" (valores omitidos). Investigação exaustiva no
SICONFI (contas do DCA Anexo I-C, registro de entes, fundos reais como
Fundeinfra/GOINFRA em GO e FTI/FMPES/FDH no AM) não encontrou esses valores
de forma independentemente verificável nas fontes públicas. Decisão: manter
os coeficientes de AM/GO/MT como estão hoje (sem o ajuste dos fundos),
documentando a divergência como limitação conhecida — não corrigir sem uma
fonte primária verificável.

**Correção, 09/set/2026 (vigente): ordem das retenções de Seguro-Receita e
CGIBS sobre a parcela destino do IBS.** O texto literal da LC 227/2026
(arts. 109 a 111 e 118, §§2º a 4º) mostra que a retenção de 5% do
Seguro-Receita (art. 110) incide sobre a parcela destino **bruta**, logo
após a retenção do critério histórico (art. 109), formando a "Receita-Base"
do art. 111 — **antes** de qualquer menção ao CGIBS, que só aparece bem
depois, no art. 118 §4º, já após o Fundo de Combate à Pobreza (§2º) e a
cota-parte municipal (§3º). O pipeline calculava na ordem inversa (CGIBS
primeiro, Seguro-Receita depois, sobre a base já líquida de CGIBS).
Corrigidos: `data/build-ibs-projecao-nacional.py`,
`data/build-ibs-projecao-longo-prazo.py` (ordem das retenções),
`estudos/ibs-projecao-arrecadacao-es.html` (mesma reimplementação local em
JS), e textos/fórmulas em `data/build-nota-tecnica-pdf.py`,
`data/build-ibs-projecao-nacional-xlsx.py`,
`materiais/nota-metodologica-ibs.md` e as páginas HTML correspondentes
(`ibs-projecao-nacional.html`, `ibs-projecao-arrecadacao-br.html`,
`ibs-projecao-longo-prazo.html`, `seguro-receita-repasses.html`,
`nota-metodologica-ibs.html`). Efeito: o valor final que chega a cada ente
("IBS destino líquido") **não muda** — a ordem entre duas deduções
percentuais é matematicamente comutativa. Mas o tamanho do fundo do
Seguro-Receita aumenta (base bruta, maior) e o CGIBS cai exatos 5% em todos
os anos; no ES, o efeito é irrisório (Δ% de 2033 no cenário principal foi de
-7,6893% para -7,6858%, 0,0035 ponto percentual). Pipeline reexecutado na
ordem correta de dependências.

**Pesquisado e descartado por decisão do autor do site, set/2026:
indicador de sustentabilidade (IDSC-BR) como proxy do critério "5%
ambiental" da cota-parte municipal.** O art. 128, LC 227/2026 reserva 5% da
cota-parte municipal do IBS-destino a "indicadores de preservação
ambiental", a serem regulamentados por lei estadual — nenhum estado o fez
ainda sob a lei nova (o ES nunca chegou a regulamentar nem o antigo "ICMS
Ecológico", Lei 5.265/1996, ainda pendente do PL 7/2021). O Índice de
Desenvolvimento Sustentável das Cidades - Brasil (IDSC-BR, SDSN/Instituto
Cidades Sustentáveis, 100 indicadores, 17 ODS, cobre os 5.570 municípios)
foi identificado como candidato a proxy uniforme e independente para esse
critério — pesquisa concluída, mas o autor optou por não avançar com essa
frente. Hoje o modelo aproxima os 15% de educação-equidade + ambiental pelo
próprio critério populacional (ver "Implementado, ago/2026" acima).

**Frentes "microdados da POF" e "compras" — resultados preliminares (out/2026, simulação, nada publicado).**
(1) Elasticidade-renda do consumo, microdados da POF 2017-18 (`data/estima-elasticidade-pof.py`,
saída `data/pof-elasticidade-consumo.json`; microdados em ftp.ibge.gov.br, não versionados).
Auditoria: o consumo somado dos microdados reproduz a tabela 1.1.13 do IBGE com razão 1,0000 nas
27 UFs (fórmula oficial da Memória de Cálculo, com o fator V9011 de meses nos itens mensais; a
primeira versão omitia o fator e dava 76% da tabela). Resultados: Brasil 0,75 (domiciliar) e 0,74
(20 quantis de renda per capita); regiões de 0,63 (Norte) a 0,77 (Sudeste); rural 0,70, urbano
0,75; entre 54 células UF x situação, 0,87 (EP 0,02); aparado 1%/99%, 0,78. A curva não é
constante (0,47 nos 20% mais pobres a 0,89 na faixa 50-80%). Caso-base da simulação: 0,80
(coincide com a tabela 1.1.1 publicada); sensibilidade 0,75-0,87.
(2) Mediana de renda por município (Censo 2022, SIDRA 10295 var. 13534; coletor
`collect-censo-2022-renda-mediana-municipios.py`) permite lognormal com média e mediana.
(3) Compras por ente: `collect-compras-dca.py` (27 UFs, DCA I-D 2024-2025, média a preços de 2025); proxy bruta. Auditoria: 3.3.90.39 (outros serviços PJ) é 52% da proxy;
dois municípios de TO com valor negativo e 24 sem dado (imputados pela mediana per capita da UF,
30 no total); outlier extremo Quinta do Sol/PR (95% da despesa em compras); elementos não
incluídos: transferências a entidades privadas (3.3.50) (passagens, 3.3.90.33, e terceirização, 3.3.90.34, entraram depois; imputação final: 14 municípios, com a média 2024-2025).
(4) Simulação `simula-rateio-compras-consumo.py` -> `rateio-destino-municipios-cenarios.json`
(cenários: base, consumo, compras, central, conservador, central com teto de compras per capita no
p99 nacional, central sem cota sobre compras estaduais). Invariantes verificados: soma das UFs =
100% em todos os cenários; estado + municípios = total da UF; o cenário base reproduz o rateio
publicado (dif. máx. 0,0004 pp, em um município de MT sem renda). Variação do coeficiente de
destino municipal vs. modelo atual: só consumo, média |Δ| 2,9% (capitais perdem 2-10%); só
compras, 12,5% (máx. +294%); central, 14,2%; central com teto, 14,1% (Presidente Kennedy +60%
em vez de +296%). Efeito na receita de 2033 (destino é só ~9-10% da receita pela retenção de
90%): média ~1% em ES e PR; extremos Presidente Kennedy +14,6% (+2,9% com teto) e Curitiba
-1,3%. ES passa de 1,724% para 1,763% do total nacional (phi estadual+municipal), PR de 5,970%
para 5,936%.
INTEGRADO AO MODELO (out/2026; f = 1,0 estimado com a TRU 2023 do IBGE em data/estima-fracao-compras-carga.py, faixa 0,8-1,0; proxy com 3.3.90.33/.34; compras > 90% da despesa imputadas): `rateio_consumo_compras.py` (parâmetros por variável de ambiente:
RATEIO_EPS=0,80; RATEIO_THETA_M=0.4161; RATEIO_THETA_E=0.0601 (calibrados em calibra-peso-compras.py); RATEIO_TETO_P=0,99; justificativas em materiais/parametros-rateio-consumo-compras.md; com THETA_M=0 e EPS=1 a
cadeia reproduz o modelo anterior exatamente, verificado). Pontos alterados: `build-rateio-destino-
municipios.py` (pesos do destino próprio), `build-phi-dest-pof-censo.py` (coeficientes por esfera e
UF com compras: coef_estado_compras_pct, coef_muni_compras_pct) e os consumidores
(`seguro-receita-repasses` x2, `resultados-consolidados`, `faixa-phi-dest`, `memoria-calculo`,
`pr-final-audited`, `pr-full-audit-sensitivity`, `reproject-pr-audited`, `tabela-cenarios-pr`) via
`rcc.esferas_uf()`; páginas JS `ibs-projecao-arrecadacao-br/es`, `ibs-projecao-longo-prazo`; painel
e painelufir (memória de cálculo com conferências). Efeito vs. modelo anterior: coeficiente de
destino municipal, média |Δ| 14,1%; receita municipal de 2033, média 1,5% (máx. +13,7%,
municípios pequenos e pobres com compras per capita altas); receita por UF em 2033, média 0,3% (máx.
0,85%, AC); ES +0,12% e PR -0,07% em 2033. Pendências: revisar a proxy de compras elemento a elemento
(3.3.90.39 é 52%); fixar θ com dado oficial; leitura da cota-parte sobre compras estaduais.

**Compras governamentais — legislação conferida e estudo publicado (out/2026).**
O IBS/CBS sobre compras da administração direta, autarquias e fundações retorna
100% ao ente **comprador** (CF art. 149-C; LC 214 arts. 472-473), com redutor
uniforme calibrado por neutralidade de receita (art. 370; de 2034 mantém-se o
nível de 2033). Compras da União geram só CBS; compras estaduais concentram na
alíquota estadual do IBS a soma IBS+CBS (art. 473 §1º, II); compras municipais,
na municipal. O IBS do ente contratante compõe a receita inicial (LC 227 art.
106, III) e, portanto, a Receita-Base, sujeita aos arts. 109-111 e 118. Texto
transcrito em `13_COMPRAS_GOVERNAMENTAIS_...md`; estudo acessível em
`estudos/compras-governamentais-ibs.html` (Estudo 17). Dimensionamento nacional
próprio: ver Estudo 17. **Ainda não incorporado às estimativas por ente.**
Leitura dos arts. 105-111/114-117 (out/2026): o IBS das compras entra na receita
inicial e sofre as mesmas retenções (80%/90%/…/5%) e redistribuições (CPT, Seguro-
Receita); logo o ajuste é no coeficiente de destino, sem mexer no bolo, no CPT nem
no Seguro-Receita, e o efeito em 2029-2033 é atenuado pela retenção (destino pesa
10-20%). Ponto em aberto: se a parcela "CBS-equivalente" conta como IBS extinto
(art. 106, III). Plano: separar o IBS de cada esfera em parte famílias e parte compras e ratear esta
pela despesa observada (DCA Anexo I-D, elementos 30/32/35/37/39/40 e 4.4.90.35/
39/40/51/52/61); cenários para o redutor, para a cota-parte de 25% sobre compras
estaduais (leitura literal: incide; não expresso em lei) e para a parcela fora
do regime (dispensa presencial; Simples/MEI e alíquotas uniformes só escapam do
redutor).

---

## 7. Registro de auditoria, out/2026 (sem alteração de código)

**Auditoria do FCP (concluída para esta etapa, 02/out/2026).**

1. *Erro identificado.* O art. 118, §§ 2º e 3º, da LC 227/2026 manda deduzir da Receita-Base do Estado, primeiro, a parcela do Fundo de Combate à Pobreza (FCP) e, só do remanescente, os 25% pertencentes aos Municípios (CF, art. 158, IV, "b"). O modelo aplica `frac_estado = 0,75 · alpha_E` ao total estadual de destino, de modo que 25% da parcela do FCP são repassados aos municípios. O FCP sobre o IBS só existe a partir de 1º/jan/2033 (art. 129, caput), portanto o erro vale de 2033 em diante.
2. *Impacto relativamente pequeno.* Com os tetos do art. 129 (cenário de teto), o deslocamento dos municípios para os Estados seria de cerca de R$ 0,4 bi em 2033, R$ 1,4 bi em 2050 e R$ 4,3 bi em 2077 (0,04%, 0,08% e 0,14% do bolo do IBS), concentrado no Rio de Janeiro.
3. *Percentual de FCP dependente de lei específica.* O art. 129 fixa só o teto (1%; para Estados com razão FCP/ICMS 2019-2026 acima de 1%: 3/4 dessa razão em 2033-2040, 1/2 em 2041-2048, 1/4 em 2049-2056 e 1% a partir de 2057). O percentual efetivo será definido por lei de cada ente e informado ao CGIBS até 31/jul do ano anterior. Deve ser tratado por cenários, não como previsão.
4. *Seguro-Receita:* nenhuma alteração por enquanto (o art. 117, I, fala em receita "após a aplicação" da alínea "b" do art. 158, sem mencionar o FCP; ambiguidade não resolvida).

Correção do FCP **não implementada**, por decisão do autor.

**Auditoria dos fundos do art. 115, I, "b" e da variável `outras`:** ver `data/auditoria-fundos-art115/`.

### 7.1 Fundos do art. 115, I, "b" (LC 227/2026) e art. 350, II, "b" (LC 214/2025): verificação, 03/out/2026

**Correção ao registro anterior (seção 6, "Pendência conhecida").** Os valores atribuídos a documento de terceiros não são médias 2019-2026: são médias 2021-2023 das contribuições, corrigidas pelo §3º, II do art. 115 (variação do ICMS da UF até 2023 e do ICMS+ISS nacional de 2023 a 2026). Só o valor do Amazonas é verificável no DCA/Siconfi (ver `data/fundos-art115-b.json`); os demais dependem de informação oficial.

**Enquadramento por Estado (critério: fundo em funcionamento em 30/04/2023, contribuição como condição para diferimento, regime especial ou outro tratamento diferenciado de ICMS, e fora do art. 136 do ADCT).**

| UF | Fundo | Base estadual | Verificação |
|---|---|---|---|
| GO | PROTEGE | Lei 14.469/2003 (criada em 16/07/2003), art. 9º, II-IV | Texto da lei lido: benefício ou incentivo fiscal condicionado à contribuição (até 15%; PRODUZIR e incentivos financeiros até 2%). Enquadra. |
| MT | FUNDES (unificou FUNDEIC e FDR) | Lei 11.308/2021 | Só fontes secundárias; texto da lei não lido. FETHAB (contribuições sobre commodities) excluído pelo art. 136 do ADCT. |
| AM | FMPES | Lei 2.826/2003 e alterações | Existência confirmada; condicionalidade da contribuição não confirmada; valor verificado no DCA (conta RO1.2.2.x.99). |
| RJ | FOT | Lei 8.645/2019 | Já contabilizado dentro do ICMS: não somar (a confirmar em fonte oficial). |

**Risco de dupla contagem em GO (não resolvido).** O FECOP de GO no DCA (R$ mi) foi 1.043 (2019), 1.523 (2020), 2.148 (2021), 1.235 (2022), 414 (2023), 489 (2024) e 484 (2025), enquanto as contribuições condicionais do PROTEGE (valores de documento de terceiros, omitidos) cresceram em 2021-2023. O PROTEGE é também o fundo de combate à pobreza de GO (adicional do art. 82 do ADCT, já incluído no modelo via FECOP). Se a linha FECOP de 2019-2022 incluir parte das contribuições condicionais, somá-las duplicaria. Pergunta à SEFAZ-GO: a conta RO1.1.1.4.50.2.0 inclui essas contribuições?

**Citação.** Enquadramento: art. 115, I, "b" e §3º (LC 227), art. 350, II, "b" (LC 214) e a lei estadual de cada fundo. Valores: DCA/SICONFI (AM); GO e MT dependem de informação oficial, até os valores do CGIBS.

**Efeito estimado na simulação (implementado só para o AM):** coeficiente histórico AM 1,357% para 1,659%; receita de AM em 2033 +R$ 3,6 bi; resultado relativo de 2033 praticamente inalterado; `frac_estado` +0,06 pp; Seguro-Receita de AM 2033 R$ 550 mi para 836 mi. Ver `data/auditoria-fundos-art115/`.

### 7.2 Implementação no modelo (out/2026): somente o Amazonas

**Decisão do autor (03/out/2026):** incluir apenas o Amazonas; GO e MT ficam anotados como dependentes de informação oficial (Secretaria de Fazenda do Estado ou valores que o CGIBS divulgar). Motivo: só o valor do AM é verificável diretamente no SICONFI/STN (DCA Anexo I-C, conta "Outras Contribuições Econômicas": R$ 2.521, 2.456 e 2.414 milhões em 2021-2023). Os valores de GO (PROTEGE) e MT (FUNDES) não são localizáveis no SICONFI; em GO há ainda o risco de dupla contagem com a linha do adicional de ICMS (FECOP), a esclarecer.

**Como está feito.**
- Fonte e método: `data/fundos-art115-b.json` (inclui a seção `pendentes_informacao_oficial` com GO, MT, RJ e as demais UFs).
- Cálculo: `data/build-fundos-art115-b.py`, art. 115, §3º, II da LC 227: média 2021-2023 corrigida pelo ICMS da UF até 2023 e pelo ICMS+ISS nacional depois (aqui até 2025, base do modelo). AM = R$ 3,155 bi a preços de 2025.
- Gravação: chave própria `ajuste_fundos_art115b` em `data/reforma-tributaria.json` (o fluxo `collect-dca-estados.yml` reescreve `dca_fecop_*` por inteiro, então não se mistura ao FECOP; o fluxo agora reexecuta o cálculo).
- Uso: `data/fundos_art115b.py` (`fold`) soma o ajuste ao FECOP em memória em todos os scripts que leem `reforma-tributaria.json` (inclusive os do estudo do Paraná) e a mesma lógica existe em JavaScript nas páginas de estudos que leem o JSON bruto. A contribuição é tratada como o FECOP: receita só do Estado, fora da cota-parte municipal do ICMS.
- Ordem de execução de toda a cadeia: `bash data/rodar-modelo.sh tudo`.

**Efeitos nacionais:** razão bolo/PIB 7,9947% para 8,0193%; parcela estadual do destino (`frac_estado`) 63,8331% (antes 63,7985%); alíquota de referência combinada 12,60% para 12,64%.

**Defasagem anterior:** as saídas publicadas (inclusive as do estudo do Paraná) estavam defasadas em relação aos dados de entrada já presentes no repositório; a regeneração sem o ajuste do AM foi commitada à parte (commit "regenera saídas do painel…") para separar defasagem de efeito do AM.


## 8. Decisões de método, 05/out/2026: φ de destino robusto e 2026 no coeficiente histórico

**Decisão do autor (05/out/2026):** (i) adotar o φ de destino robusto, média de três rotas sobre a base tributável (POF 2017-2018, Censo 2022 e PNAD Contínua), no lugar do consumo bruto da POF vezes domicílios; (ii) incluir 2026 no coeficiente histórico (art. 115 da LC 227/2026, exercícios de 2019 a 2026), estimado por nowcast do RREO de janeiro a agosto para o ICMS e repetindo 2025 para o ISS. Em backtest (20 UFs, anos terminais 2020 a 2025), omitir 2026 erra 0,90% da participação, repetir 2025 erra 0,45% e o nowcast erra 0,24%. Para os municípios não há nowcast próprio (cota-parte pelo fator da UF, ISS repetindo 2025). Código: `data/estima-phi-destino-robusto.py`, `data/cpt2026.py`, `data/parametros-cpt-2026.json`. Detalhes e resultados: `materiais/phi-destino-robusto.md`. Não alterado: a fração estadual/municipal do destino (art. 361) segue a média de 2024-2025 (2026 ainda fica de fora desse cálculo). Os campos `*_obs_2019_2025` guardam a média dos sete exercícios observados.


## 9. Atualização de 30/nov/2026: φ de destino com a POF 2024-25 (base monetária) e verificação do SICONFI

**Decisão do autor (30/nov/2026):** atualizar a base com a POF 2024-2025 (primeiros resultados e microdados de 27/nov/2026) e usar **somente aquisições monetárias** na base do φ de destino, por se tratar de tributo (LC 214/2025, art. 4º: o IBS incide sobre operações onerosas; art. 4º, §1º e art. 5º: as não onerosas só nas hipóteses expressas, relativas a contribuintes e partes relacionadas, que não alcançam doação recebida, produção própria nem aluguel imputado das famílias).

**O que foi feito.** Scripts e método em `data/pof2425/` (README). O pipeline reproduz a versão anterior (POF 2017-18, consumo total) com diferença < 1e-13 p.p.; a despesa por UF reconstruída dos microdados bate com as tabelas do IBGE (≤ R$ 0,005). Entradas novas: `data/pof-2024-2025-despesa-uf.json`, PNAD Contínua 2024 e 2025 em `data/renda-uf-censo-pnadc.json`. A versão anterior do φ robusto ficou em `data/phi-dest-robusto-pof1718.json`. Toda a cadeia foi regenerada com `bash data/rodar-modelo.sh modelo`, em dois commits: primeiro a regeneração pura (as saídas estavam levemente defasadas em relação a `reforma-tributaria.json`; ES 2033: R$ 18,4308 bi → R$ 18,4316 bi), depois a atualização do φ.

**Efeitos.** ES: φ composto 1,854% → 1,908%; coeficiente de destino estadual 1,205% → 1,237% e municipal 0,694% → 0,709%; receita estadual em 2033 R$ 18,432 bi → R$ 18,468 bi (−7,60% → −7,41% frente ao cenário sem reforma) e, em 2077, −20,96% → −20,05%. Entre as UFs: SP −2,6%, PR −6,2%, BA −9,6%, GO −11,9%, DF −10,2%; PA +14,6%, PB +13,5%, RO +16,3%, TO +22,7% (variação do coeficiente de destino total). Significância (`data/pof2425-checagem-significancia.json`): 12 UFs a 95% e 2 (RO, TO) com correção de Bonferroni; ES z = 0,33.

**Verificação do SICONFI (30/nov/2026).**
- DCA Anexo I-C dos 27 estados, 2024 e 2025 (ICMS, FECOP e cota-parte): 54 consultas, 0 divergências em relação a `reforma-tributaria.json` (sem retificação).
- ISS municipal do ES em 2025 (DCA, 78 municípios): 0 divergências em relação a `dca_detalhes`.
- DCA 2026: ainda não existe (esperada em abr/2027). O coeficiente histórico continua com 2026 estimado pelo RREO.
- RREO 2026: o repositório já usa o 4º bimestre (`2026:4`, janela set/2025 a ago/2026, `data/rreo-municipios/2026-p4.json`, coletado em 16/out). Em 30/nov, 11 dos 26 estados já tinham entregue o 5º bimestre (prazo vence em 30/nov): ainda incompleto. Dos 2.718 entes "ausentes" em 2026-p4, uma amostra de 40 mostrou 1 entrega posterior. Recomendação: esperar o 5º bimestre fechar (início de dez/2026) e reexecutar `collect-rreo-municipios.py` (2026:5 e reconsulta dos ausentes de 2026:4) numa só atualização do tratamento de 2026; misturar janelas distintas entre entes não é recomendável. `collect-2026.py` (período 2) é coletor antigo e não alimenta o coeficiente histórico.

**Elasticidade do rateio municipal (decisão do autor, 30/nov/2026, “pode avançar”):** 0,80 → 0,86, pela mesma regra do ponto médio dos limites (domiciliar 0,79 e entre estratos 0,93 na base monetária da POF 2024-25; antes 0,75 e 0,87). O θ das compras não depende da elasticidade (`calibra-peso-compras.py` usa só as frações estadual/municipal). Efeito: ES, φ de destino municipal −0,2% a +1,7% por município (média absoluta 0,41%), total da UF inalterado; textos de `municipios-na-reforma/` e de `build-rateio-destino-municipios.py` atualizados; `simula-rateio-compras-consumo.py` e `build-compras-es-exemplo.py` com e = 0,86 e sensibilidade 0,79-0,93.

**Tabelas do artigo do Paraná:** regeneradas com `rodar-modelo.sh artigo-pr` num commit à parte.

**Pendências, não alteradas:** IV da elasticidade (o layout dos moradores da POF 2024-25 não traz anos de estudo); texto do artigo em Word (repositório `privado`).
