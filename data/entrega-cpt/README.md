# Entrega do cálculo do CPT: planilha e roteiro de atualização

Esta pasta guarda a planilha entregue à Secretaria da Fazenda em dezembro de 2026 e o roteiro para refazê-la quando o DCA de 2026 estiver disponível. O arquivo `CPT_IBS_base_e_memoria_de_calculo.xlsx` traz os dados do DCA por UF e por município, o agregado nacional, o deflator, a estimativa de 2026 e o coeficiente de cada ente, tudo em fórmulas do Excel. A aba "Leia-me" explica a metodologia (LC 227/2026, arts. 114, 115 e 129) e a aba "Conferencia" compara o resultado com `data/coeficientes-uf.json` e `data/coeficientes-municipios.json`, com diferença zero e soma de 100% no momento da entrega.

A planilha é gerada por `data/build-planilha-cpt.py`, a partir dos mesmos JSONs que alimentam o portal. Os números de 2019 a 2025 são observados (DCA, Anexo I-C). O termo de 2026 é estimativa: o parâmetro mu de cada UF vem de `data/sensibilidade-nowcast-2026.json` e o termo de cada município vem do RREO municipal (`data/collect-rreo-municipios.py` e `data/cpt2026.py`). Esses dois insumos entram na planilha como valores, não como fórmulas.

## Como atualizar com o DCA de 2026

Quando o DCA de 2026 fechar, o roteiro é este. Primeiro, rodar os coletores do DCA (`collect-dca-estados.yml` e `collect-dca-municipios.yml` no GitHub Actions, ou os scripts correspondentes) para que `data/reforma-tributaria.json` passe a ter 2026. Segundo, ajustar `ANOS_OBS` em `data/cpt2026.py` e `ANOS` nos dois `build-coeficientes-*.py` para incluir 2026, e definir em `data/parametros-cpt-2026.json` o tratamento `omitir`, porque 2026 deixa de ser estimado e a média passa a ser de oito anos observados. Terceiro, rodar `build-coeficientes-uf.py` e `build-coeficientes-municipios.py`. Quarto, em `data/build-planilha-cpt.py`, incluir 2026 na lista `ANOS`, nos intervalos de linhas (hoje 7 anos × 27 UFs = 189 linhas em `UF_Ano`) e nas referências de coluna da aba `Municipios`, e remover o termo estimado, e então rodar `python3 data/build-planilha-cpt.py`. Por fim, abrir o arquivo no Excel, ou recalculá-lo no LibreOffice, e conferir na aba "Conferencia" que as diferenças são zero e que a soma dos coeficientes é 100%.

Na entrega, a planilha foi recalculada no LibreOffice, não no Excel. Vale abrir no Excel uma vez e conferir a aba "Conferencia".

## Cuidados

Mato Grosso segue com divergência conhecida entre DCA e RREO, ainda não investigada (`data/reconciliacao-dca-rreo.json`). A transferência declarada pelo Estado é descartada quando a razão entre o declarado e a soma municipal fica fora de 0,5 a 1,5 (no cálculo atual, só AM em 2023), e vale então a cota-parte teórica de 25% do ICMS bruto.
