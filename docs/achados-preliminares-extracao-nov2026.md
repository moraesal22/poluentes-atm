# Achados preliminares – extração de 23/11/2026 (Poluentes Atmosféricos)

Fonte: dados_nov_2026.csv (236.728 linhas; 25.661 CNPJs; anos-base 2013–2025). Perfilamento feito em 25/11/2026. Números descritivos, sem limpeza.

> Os números deste documento vêm do perfilamento de 25/11/2026. O script `scripts/painel_pa.py` usa definições um pouco diferentes em alguns indicadores (ver `docs/dicionario-saidas.md`), por isso há pequenas diferenças, por exemplo 334 pares kg↔t no script contra 327 aqui.

## Base normativa conferida
- IN Ibama 22/2021, Anexo E (p. 8 do PDF): campos ano, categoria, detalhe, poluente, quantidade em t/ano, metodologia. A IN não lista os poluentes ("principais poluentes"). Regra 2: só preenche quem tem chaminé.
- Guia RAPP 2026, item 5.5: restringe a MP, CO, SOx e NOx; define Medição, Cálculo e Estimativa ("estimativas não normalizadas... conjecturas").
- Conama 382/2006 e 436/2011: limites de emissão em concentração (mg/Nm³, base seca, O₂ de referência por tipologia). Definem fator de emissão (massa/unidade de produção) e taxa de emissão (massa/tempo), mas não carga anual. Os anexos setoriais regulam também poluentes fora da lista do formulário, como ERT, fluoretos, chumbo e amônia (436, Anexo XIV, itens 9.1 e 9.2: conteúdo dos relatórios de monitoramento).

## Achados nos dados
1. **Valores absurdos dominam os totais.** Em cada poluente, os 10 maiores registros somam mais de 99% do total da série. Máximo: 1,67×10¹¹ t de SOx. 369 registros ≥ 10⁶ t, de 113 CNPJs, tanto Ativos quanto Encerrados. Em 2024, a soma de MP cai de 85,2 Mt (bruta) para 5,6 Mt sem os registros ≥ 10⁶ t e para 1,9 Mt sem os ≥ 10⁵ t.
2. **Indício de troca kg↔t.** Há 327 pares de anos consecutivos (mesma série CNPJ + atividade + poluente) com razão ≈ 1000 (±10%). Outros 891 pares variam mais de 3,5 ordens de grandeza.
3. **Piso de 0,01 e zeros.** O valor mais frequente é 0,01 t (28.738 registros, 12%). Há ainda 16.198 zeros (6,9%). 39% dos registros ficam entre 0 e 1 t. Com duas casas decimais, a menor emissão declarável é 10 kg.
4. **Cópia entre anos.** 33,8% dos pares de anos consecutivos repetem o mesmo valor. Em 20,7% das séries com 3 anos ou mais, o valor é idêntico em todos os anos.
5. **Mesmo valor para os 4 poluentes.** 2.196 combinações CNPJ-ano trazem valor idêntico para MP, CO, SOx e NOx, sendo 1.165 delas acima de zero. Isso não tem plausibilidade física.
6. **Várias linhas para o mesmo poluente.** 6.288 combinações CNPJ + ano + poluente têm mais de uma linha. Pode ser uma linha por chaminé (o formulário não tem campo de fonte) ou duplicata: 3.285 linhas são duplicatas exatas.
7. **Metodologia.** Estimativa 56%, Medição 30%, Cálculo 14%. Há 106 registros vazios, todos legados.
8. **Poluentes fora da lista.** Aparecem 1.106 registros com outros poluentes, concentrados em 2013–2016 (legado).
9. **Categorias fora do Anexo VIII.** Há declarações em categorias 21–24, 98 e 100. Falta verificar a obrigatoriedade nos anexos da IN.
10. **Queda no ano-base 2025.** São 8.986 CNPJs, contra 13.211 em 2024. Falta confirmar se a extração inclui relatórios não entregues ou em retificação.
11. **Formato da extração.** 11.635 valores ≥ 1000 vêm com vírgula de milhar ("1,000.00"), misturados ao ponto decimal.

## Telas (prints de 25/11/2026)
- Unidade fixa "Toneladas/Ano", em combo desabilitado. O campo aceita até 999.999.999.999,99 e vem preenchido com 0,00 por padrão.
- Lista de poluentes: MP, CO, SOx, NOx. Lista de metodologias: Calculo (sem acento), Estimativa, Medição.
- Não há campos de fonte/chaminé, combustível, horas de operação, concentração, vazão ou referência ao laudo.
