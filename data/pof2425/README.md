# φ de destino com a POF 2024-25 (base monetária)

Atualização de 30/nov/2026. Os primeiros resultados e os microdados da POF 2024-2025 saíram em 27/nov/2026 e passaram a
alimentar o φ de destino do modelo no lugar da POF 2017-18. Esta pasta contém os scripts que refazem a estimação; os
resultados estão em `data/phi-dest-robusto.json` e, daí, em toda a cadeia (`bash data/rodar-modelo.sh modelo`).

## O que mudou no método

1. **Base monetária.** Entram só as aquisições monetárias (`V9002` de 1 a 6: dinheiro e cartão, para a unidade de consumo ou
   para outra). Ficam de fora doação, retirada do negócio, troca, produção própria e "outra" (inclui o aluguel imputado).
   Fundamento: LC 214/2025, art. 4º (o IBS incide sobre operações onerosas; as não onerosas só nas hipóteses expressas, art. 5º,
   que tratam de pessoas jurídicas e partes relacionadas). Na POF 2017-18 o não monetário somava 21,9% do consumo (dos quais
   o aluguel imputado era 16,1%); na 2024-25, 27,1% (aluguel imputado 13,1%), com educação 62% e saúde 33% não monetárias.
2. **Salário mínimo das classes de renda (rota C):** R$ 1.518, referência dos valores deflacionados da POF 2024-25.
3. **Rota B:** a intensidade da POF 2024-25 (renda relativa média da PNAD Contínua 2024-25) é alinhada ao ano do Censo (2022):
   A × (renda_rel_2022 / renda_rel_POF)^ε. É o espelho da versão anterior (2018 → 2022). Com só A e C, o ES muda < 0,01 p.p.
4. **ε da rota B:** elasticidade domiciliar do consumo monetário reestimada: 0,785 (2017-18: 0,788); usado 0,79.
5. **Alimentos:** a classificação de alíquota zero por família (antigos quadros 63 a 79) é preservada pelo código da POF
   nova (`3QQxxx`). A família 89 ("outros" cereais, leguminosas, farinhas, massas, tubérculos, açúcar, legumes, verduras) é
   tratada como alíquota zero; como reduzida, o ES não muda.
6. **Comparadores** (`pof_censo_bruto_pct`, `pof_censo_ponderado_pct`, `faixa-phi-dest-estados.json`) passam a usar a
   despesa média por UF da POF 2024-25 (`data/pof-2024-2025-despesa-uf.json`), consumo total.

O que **não** mudou: pesos de tributabilidade (cenário S1 de `teste-base-tributavel-pof.py`), encolhimento regional de 0,5
na rota C, composto = média simples das três rotas, validação leave-one-UF-out, compras governamentais, cota-parte, Seguro-Receita,
coeficiente histórico e compras. A elasticidade do rateio municipal foi alterada de 0,80 para 0,86 (item 7).

7. **Elasticidade do rateio municipal: 0,80 → 0,86** (decisão de 30/nov/2026). A regra do repositório é o ponto médio de dois limites
   estimados nos microdados: o domiciliar (viés de atenuação, limite inferior) e o entre estratos (limite superior, a analogia mais
   próxima de um conjunto de municípios). Na POF 2017-18 (consumo total) eram 0,75 e 0,87, ponto médio 0,80 (arredondado). Na base
   monetária da POF 2024-25 são 0,79 e 0,93, ponto médio 0,86 (`data/pof-elasticidade-consumo-pof2425.json`). Efeito: a distribuição
   dentro das UFs muda pouco (no ES, 0,41% em média por município; Vitória +1,7%); o total de cada UF não muda. A curva deixa de ser
   tão "constante": 0,27 nos 20% mais pobres e 0,96 na faixa de 50% a 80% (2017-18, mesma definição monetária: 0,47 e 0,90).

## Como reproduzir

Pasta de trabalho (fora do git), com `export POF_WORK=/caminho` (padrão: `data/pof2425/trabalho/`):

```
POF_WORK/pof2425/Dados/            # Dados_20261127.zip (microdados 2024-25, inclui PESOS_REPLICACAO.txt)
POF_WORK/pof1718/Dados/            # Dados_20230713.zip (2017-18; só para --validar-2017 e para a checagem de significância)
POF_WORK/pof1718/Programas_de_Leitura/R/Leitura dos Microdados - R.R   # Programas_de_Leitura_20230713.zip
POF_WORK/conv/trad2425.xlsx        # Tradutor_Despesa_Geral.xls da POF 2024-25 (Tradutores_das_Tabelas.zip), convertido
POF_WORK/conv/trad17.xlsx          # Tradutor_Despesa_Geral.xls de 2017-18 (Tradutores_20230713.zip), convertido
POF_WORK/conv/cad17.xlsx           # Cadastro de Produtos.xls de 2017-18 (Documentacao_20230713.zip), convertido
```

Os `.xls` são convertidos com `soffice --headless --convert-to xlsx` (LibreOffice). Origem dos arquivos:
`https://ftp.ibge.gov.br/Orcamentos_Familiares/Pesquisa_de_Orcamentos_Familiares_2024_2025/Microdados/` e
`.../Pesquisa_de_Orcamentos_Familiares_2017_2018/Microdados/`. As tabelas por UF (`Unidades_da_Federacao_XLSX.zip`, em
`Primeiros_Resultados/xlsx/`) deram `data/pof-2024-2025-despesa-uf.json`.

```
python3 data/collect-renda-uf-censo-pnadc.py                       # PNAD Contínua 2018-2025 (SIDRA 7395)
python3 data/pof2425/estima-phi-destino-robusto-pof2425.py [--validar-2017] [--sem-bootstrap]   # -> data/phi-dest-robusto.json
python3 data/pof2425/estima-elasticidade-pof2425.py               # -> data/pof-elasticidade-consumo-pof2425.json
bash data/rodar-modelo.sh modelo                                   # cadeia inteira
python3 data/pof2425/checagem-significancia-pof2425.py            # -> data/pof2425-checagem-significancia.json
```

## Validações feitas

- O pipeline reproduz `data/phi-dest-robusto-pof1718.json` (versão anterior, POF 2017-18, consumo total) com diferença
  < 1e-13 p.p. nas rotas A, B e C, nas 21 variantes, na validação leave-one-UF-out e na elasticidade (0,7517).
- A despesa de consumo por UF reconstruída dos microdados bate com as tabelas do IBGE (máx. R$ 0,005, arredondamento) nas
  duas POFs; a composição das 17 categorias de 2017-18 bate com `teste-base-tributavel-pof.json` até a 4ª casa.
- Erro-padrão: bootstrap com os 200 pesos de replicação do IBGE (2024-25) e Rao-Wu (2017-18, que não os tem); razão
  mediana Rao-Wu/IBGE em 2024-25: 1,01.
- A cadeia do modelo reexecutada sobre o estado anterior do repositório reproduz as saídas de forma idêntica.

## Resultado

| ES | antes | depois |
|---|---|---|
| φ composto (%) | 1,854 | 1,908 |
| coeficiente de destino, estadual (%) | 1,205 | 1,237 |
| coeficiente de destino, municipal (%) | 0,694 | 0,709 |
| receita estadual 2033 vs. sem reforma | −7,60% | −7,41% |
| receita estadual 2077 vs. sem reforma | −20,96% | −20,05% |

A mudança do φ do ES entre as POFs (1,878 → 1,908, com a base monetária nas duas) não é estatisticamente distinguível de zero
(z = 0,33); 12 das 27 UFs mudam de forma significativa a 95% e 2 (RO e TO) após a correção para 27 testes. Detalhe em
`data/pof2425-checagem-significancia.json`. Dentro do IC95 do coeficiente, a receita estadual do ES em 2033 fica entre −R$ 48 mi e +R$ 91 mi do valor com o coeficiente anterior (R$ constantes de 2025).

## Pendências e limites

- **Elasticidade do rateio municipal (0,86).** Limites e regra no item 7. A elasticidade "entre UF×situação" (0,97 em 2024-25) não entra na regra; com ela como limite superior o ponto médio seria 0,88.
- O estimador por variável instrumental não foi refeito (o layout do registro de moradores da POF 2024-25 não traz anos de estudo).
- A família 89 de alimentos e o alinhamento da rota B ao Censo são escolhas deste trabalho (itens 3 e 5 acima).
- A medida de incerteza é só amostral; não inclui o erro do Censo, escolhas de método nem mudanças de questionário entre as POFs.
- O artigo do Paraná em si (documento Word, repositório `privado`) não foi alterado; ver as saídas regeneradas em `data/auditoria-pr-validacao/`.
