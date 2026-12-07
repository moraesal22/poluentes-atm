# Dicionário das saídas (`dados/processados/`)

Todos os arquivos têm o formato `{"rows": [...], "meta": [...]}`. `meta` guarda o código do script e a identificação da entrada. Quantidades em **t/ano**, como declaradas.

A coluna `pol` vale `Todos`, `MP`, `CO`, `NOx`, `SOx` ou `Outros`. `Outros` reúne poluentes fora da lista atual (legado), inclusive variantes como "Dióxido de enxofre" e "Monóxido de carbono" sem sigla.

## Definições

- **Série:** mesmo CNPJ + código da categoria + código do detalhe + poluente. Linhas da mesma série no mesmo ano são **somadas** antes de comparar anos.
- **Par de anos:** a mesma série no ano *a* e no ano *a+1*.
- **Razão ≈ 1.000:** razão entre o maior e o menor valor do par entre 900 e 1.100, com os dois anos > 0.
- **Salto > 3,5 ordens:** razão > 10^3,5 (≈ 3.162), com os dois anos > 0.
- **Cópia:** valor idêntico nos dois anos do par (inclui zeros).
- **Duplicata exata:** linha idêntica a outra em todas as colunas originais; conta só as cópias além da primeira.
- **Percentis:** calculados sobre os registros, incluindo zeros (interpolação linear do pandas).

## Arquivos

| Arquivo | Uma linha por | Colunas |
|---|---|---|
| `kpis.json` | poluente | registros, cnpjs, mediana, p90, p99, max, zeros, piso001, pct_zero_ou_piso, ge1e6, cnpjs_ge1e6, pct_soma_ge1e6, pct_estimativa, pct_medicao, pct_calculo |
| `por_ano.json` | poluente × ano | registros, cnpjs, soma_bruta, soma_sem_1e6, soma_sem_1e5, p25, mediana, p75, p90 |
| `faixas.json` | poluente × faixa de ordem de grandeza | ordem, faixa, registros, pct |
| `metodologia.json` | poluente × ano | Estimativa, Medição, Calculo, vazio, total |
| `uf.json` | poluente × UF | registros, cnpjs, mediana, pct_medicao, ge1e6 |
| `categoria.json` | poluente × categoria | registros, cnpjs, mediana, p90, pct_medicao, ge1e6 |
| `qualidade.json` | poluente × indicador | id, ordem, indicador, n, base, base_desc, pct |
| `extremos.json` ⚠️ | registro ≥ 1 milhão de t | id, pol, cnpj, razao_social, uf, categoria, detalhe, ano, quantidade, metodologia, situacao, mediana_outros_anos, vezes_mediana |
| `kg_t.json` ⚠️ | par de anos com razão ≈ 1.000 | id, pol, cnpj, razao_social, uf, categoria, ano_1, valor_1, ano_2, valor_2, razao, sentido |

⚠️ = contém declarantes identificados (CNPJ e razão social).

## Diferenças em relação ao perfilamento de 25/11/2026

| Indicador | Perfilamento | Script | Motivo provável |
|---|---|---|---|
| Pares kg↔t | 327 | 334 | linhas do mesmo ano somadas antes do par |
| Pares com salto > 3,5 ordens | 891 | 893 | idem |
| Cópia entre anos | 33,8% | 36,7% | idem; zeros contam como cópia |
| CNPJ-ano com mesmo valor nos 4 poluentes | 2.196 | 2.171 | soma por poluente antes de comparar |
| Duplicatas exatas | 3.285 linhas | 2.032 cópias | o script não conta a primeira ocorrência |
| Poluentes fora da lista | 1.106 | 956 | a conferir: o script conta as linhas cujo nome difere dos 4 nomes exatos da lista atual |

## Análise estatística (`dados/processados/estatistica/`)

Gerados por `scripts/analise_estatistica.py`. Só MP, CO, NOx e SOx. Método em `docs/metodologia-estatistica.md`.

| Arquivo | Uma linha por | Conteúdo |
|---|---|---|
| `resumo.json` | poluente | números das conclusões do painel |
| `normalidade.json` | poluente × transformação | n, média, mediana, dp, assimetria, curtose, Shapiro-Wilk, D'Agostino, Anderson-Darling, KS |
| `histograma_log.json` | poluente × faixa de 0,25 em log10 | registros e esperado pela normal |
| `qq.json` | poluente × percentil | z teórico, z observado, log10 do valor |
| `tukey.json` | poluente | quartis, cercas (1,5 e 3·IQR) em t, contagens acima/abaixo, comparação com a escala bruta |
| `boxplot.json` | poluente × dimensão × grupo | n, bigodes, quartis, cercas, outliers |
| `kruskal.json` | poluente × dimensão | H, p, ε² |
| `metodologia_pares.json` | poluente × par de metodologias | medianas, U, p (Bonferroni), δ de Cliff |
| `benford.json` / `benford_resumo.json` | poluente × dígito / versão | % observado e esperado; χ², MAD, classe |
| `variacao_anual.json` | poluente × faixa de 0,1 em Δlog10 | pares de anos |
| `lorenz.json` | poluente × versão × percentil | % acumulado de CNPJs e de carga (2024) |
| `mapa_municipios.json` | poluente × município (2024) | código IBGE, coordenadas, CNPJs, carga robusta e bruta, mediana, registros acima da cerca |
| `mapa_uf.json` | poluente × UF (2024) | idem, com centroide da UF e % da carga robusta nacional |
| `municipios_base.json` | município | coordenadas de todas as sedes (fundo do mapa) |
