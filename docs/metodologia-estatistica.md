# Análise estatística – método e resultados

Script: `scripts/analise_estatistica.py`. Saídas: `dados/processados/estatistica/`. Painel: *Análise estatística – Poluentes Atmosféricos (RAPP, extração nov/2026)*, https://claude.ai/artifact/SX81D5MY6h4vQX3p64mro6 (acesso restrito).

## Escopo e decisões

- **Base:** extração de 23/11/2026, apenas MP, CO, NOx e SOx (os 4 poluentes da lista atual). Poluentes legados ficam fora.
- **Escala:** log10 da quantidade, só para valores > 0. As quantidades cobrem mais de 10 ordens de grandeza; na escala original nenhuma estatística de posição ou dispersão é estável. Zeros são contados à parte.
- **Nenhum registro é corrigido ou excluído.** Onde um valor fica fora de uma soma ("carga robusta"), isso é dito explicitamente.
- **Ano-base dos mapas e da concentração:** 2024, o último completo. O ano de 2025 parece incompleto na extração (a confirmar).

## Métodos

| Análise | Como foi feita | Para que serve |
|---|---|---|
| Normalidade | Assimetria e curtose; Shapiro-Wilk (amostra de 5.000, semente 42); D'Agostino K², Anderson-Darling e Kolmogorov-Smirnov com todos os valores; histograma com normal ajustada; Q-Q normal com percentis 0,5%–99,5% | Decidir entre métodos paramétricos e não paramétricos e escolher a escala dos limites de validação |
| Cercas de Tukey | Q1 − k·IQR e Q3 + k·IQR, k = 1,5 (interna) e 3 (externa), em log10; por poluente e por grupo (categoria, metodologia, ano, UF). Categorias com < 20 valores usam a cerca do poluente | Identificar valores atípicos; candidatas a limite de alerta no formulário |
| Boxplots | Quartis, bigodes até o valor mais extremo dentro da cerca interna do grupo, contagem de valores acima da cerca | Comparar distribuições entre grupos |
| Kruskal-Wallis | Por metodologia, categoria, ano e UF; grupos com ≥ 20 valores; ε² = (H − k + 1)/(n − k) | Medir quanto cada dimensão explica a variação (tamanho de efeito, já que p ≈ 0 com n grande) |
| Mann-Whitney | Pares de metodologias, correção de Bonferroni, δ de Cliff = 2U/(n₁n₂) − 1 | Comparar Medição, Cálculo e Estimativa |
| Lei de Benford | 1º dígito significativo dos valores > 0; χ² e MAD; classes de Nigrini (0,006 / 0,012 / 0,015) | Sinal de valores inventados, arredondados ou estimados |
| Arredondamento | % de valores ≥ 1 inteiros; % de inteiros ≥ 10 múltiplos de 10 (esperado ≈ 10%) | Sinal de estimativa grosseira |
| Variação anual | Δlog10 entre anos seguidos da mesma série (CNPJ + categoria + detalhe + poluente), os dois > 0; linhas do mesmo ano somadas | Detectar cópia (Δ = 0) e troca kg↔t (Δ ≈ ±3) |
| Concentração | Curva de Lorenz, Gini e participação do 1% maior por CNPJ, bruta e robusta | Medir o quanto poucos valores dominam a carga |
| Espacialização | Carga, CNPJs e registros acima da cerca por município e UF; coordenadas das sedes municipais (kelvins/municipios-brasileiros, MIT, commit 503e2f7) casadas por UF + nome normalizado (100% casados, 13 por alias de grafia) | Ver onde a carga se concentra e onde estão os valores suspeitos |

**Carga robusta:** soma das quantidades sem os registros acima da cerca superior interna de Tukey (Q3 + 1,5·IQR, em log10) do grupo poluente × categoria. A cerca externa (3·IQR) foi testada e não excluía praticamente nada: o IQR em log10 passa de 2 ordens de grandeza, então Q3 + 3·IQR fica acima de 100 milhões de t.

## Resultados por poluente

| Indicador | MP | CO | NOx | SOx |
|---|---|---|---|---|
| Registros | 110.290 | 59.099 | 41.208 | 25.175 |
| Assimetria (bruto) | 252,1 | 121,8 | 89,1 | 158,6 |
| Assimetria (log10) | 0,50 | 0,24 | 0,11 | 0,68 |
| Média geométrica (t/ano) | 1,12 | 4,70 | 6,72 | 1,51 |
| Shapiro-Wilk W (log10) | 0,954 | 0,976 | 0,981 | 0,953 |
| % exatamente 0,01 t | 15,7 | 10,0 | 6,5 | 11,3 |
| Cerca de Tukey na escala bruta (t) | 26,2 | 141,1 | 199,5 | 22,9 |
| % acima dela (bruto) | 18,9 | 17,6 | 16,9 | 19,7 |
| Cerca superior em log10 (t) | 42.748 | 240.680 | 186.340 | 45.255 |
| Registros acima dela | 469 | 270 | 156 | 132 |
| Mediana Medição (t) | 5,21 | 13,62 | 17,09 | 3,65 |
| Mediana Estimativa (t) | 0,38 | 1,75 | 2,00 | 0,40 |
| ε² metodologia | 0,116 | 0,059 | 0,062 | 0,062 |
| ε² categoria | 0,067 | 0,030 | 0,059 | 0,045 |
| % pares de anos idênticos | 39,8 | 33,3 | 21,6 | 28,4 |
| Pares ×1.000 | 74 | 58 | 32 | 14 |
| Pares ÷1.000 | 76 | 60 | 42 | 10 |
| Benford MAD | 0,031 | 0,020 | 0,012 | 0,016 |
| Benford (classe) | não conformidade | não conformidade | conformidade aceitável | não conformidade |
| % inteiros ≥ 10 terminados em 0 | 46,8 | 43,2 | 24,0 | 21,4 |
| Top 1% CNPJs – carga bruta 2024 (%) | 99,3 | 97,7 | 94,7 | 84,8 |
| Top 1% CNPJs – carga robusta 2024 (%) | 81,6 | 74,5 | 61,1 | 72,2 |
| Gini robusto 2024 | 0,97 | 0,97 | 0,94 | 0,97 |
| UF líder (carga robusta 2024) | AM | MG | SP | SP |
| % da UF líder | 49,8 | 22,5 | 30,0 | 36,9 |
| Município líder | Manaus (AM) | Piranga (MG) | Manaus (AM) | Porto Ferreira (SP) |
| % do município líder | 49,5 | 15,5 | 16,7 | 33,8 |

## Leitura

1. **Log-normal aproximada, mas não normal.** A assimetria cai de 90–250 para 0,1–0,7 em log10, mas os testes rejeitam a normalidade mesmo em log. Isso vem do pico em 0,01 t (o menor valor com duas casas decimais) e das caudas. Médias e testes paramétricos não servem; usar mediana, percentis e testes de postos.
2. **Tukey só faz sentido em log.** Na escala original, a cerca marcaria 17–20% dos registros. Em log10, marca de 132 a 469 registros por poluente.
3. **Mascaramento.** Em categorias com muitos erros, o IQR se alarga e a cerca sobe. Mesmo após excluir os valores acima da cerca da categoria, um único município responde por 15–50% da carga robusta de 2024, conforme o poluente (ex.: Manaus, 49,5% do MP). Isso pede verificação caso a caso e sugere limites absolutos por tipologia, além das cercas estatísticas.
4. **Metodologia importa.** A mediana declarada por Medição é de 7,8 a 13,7 vezes a de Estimativa, com efeito (ε²) maior que o da categoria de atividade em todos os poluentes. Estimativas tendem a subdeclarar ou a usar o piso.
5. **Cópia e kg↔t.** De 22% a 40% dos pares de anos repetem o valor exato. Os picos em Δlog10 = ±3 confirmam a troca kg↔t.
6. **Benford e arredondamento.** MP, CO e SOx não se conformam a Benford (NOx fica "aceitável"). Até 47% dos inteiros ≥ 10 terminam em zero.

## Diferenças em relação a outras contagens

- Pares kg↔t: aqui |Δlog10 − 3| ≤ 0,05 (razão 891–1.122), somando ×1.000 e ÷1.000 = 366 pares nos 4 poluentes. O script `painel_pa.py` usa razão 900–1.100 e conta 334.
