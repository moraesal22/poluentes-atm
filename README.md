# RAPP – Revisão do formulário de Poluentes Atmosféricos

Análise dos dados declarados no formulário **Poluentes Atmosféricos** do Relatório Anual de Atividades Potencialmente Poluidoras (RAPP/Ibama), para apoiar a revisão do formulário: diagnóstico, padrões de erro de preenchimento, propostas de validação e requisitos de TI.

> ⚠️ **Repositório de uso interno.** As saídas em `dados/processados/extremos.json` e `dados/processados/kg_t.json` trazem CNPJ e razão social de declarantes. Mantenha o repositório **privado** e restrito à equipe.

## Contexto normativo

| Referência | O que importa para o formulário |
|---|---|
| IN Ibama nº 22/2021, Anexo E | Campos: ano, categoria, detalhe, poluente, quantidade (t/ano) e metodologia. Só preenche quem tem chaminé (fonte fixa). |
| Guia de preenchimento do RAPP 2026, item 5.5 | Restringe a MP, CO, SOx e NOx; define Medição, Cálculo e Estimativa. |
| Resoluções Conama nº 382/2006 e nº 436/2011 | Limites de emissão em concentração (mg/Nm³) por tipologia; definem fator e taxa de emissão, mas não carga anual. |

Formulários relacionados que devem continuar coerentes com este: *Emissões Atmosféricas – Fontes Energéticas* e *Processos Industriais – Emissões de Gases de Efeito Estufa*.

## Estrutura

```
.
├── scripts/
│   └── painel_pa.py          # agrega a extração e gera as tabelas do painel
├── dados/
│   ├── brutos/               # extração do sistema (NÃO versionada; ver README da pasta)
│   └── processados/          # saídas do script (JSON {rows, meta})
├── docs/
│   ├── achados-preliminares-extracao-nov2026.md
│   └── dicionario-saidas.md  # o que cada arquivo e coluna significa
├── requirements.txt
└── .gitignore
```

## Como reproduzir

```bash
python -m pip install -r requirements.txt
# coloque a extração em dados/brutos/dados_nov_2026.csv
python scripts/painel_pa.py dados/brutos/dados_nov_2026.csv dados/processados
```

O script lê o CSV (separador `;`, UTF-8), converte a quantidade (remove a vírgula de milhar, como em `1,000.00`) e grava nove arquivos JSON. Cada arquivo traz em `meta` o código-fonte que o gerou, para conferência. Nenhum registro é corrigido ou excluído: os números são descritivos.

Testado com Python 3, pandas 3.0 e numpy 2.5. Tempo de execução: cerca de 15 s para 236 mil linhas.

## Painel estatístico

As saídas alimentam o painel *Painel estatístico – Poluentes Atmosféricos (RAPP, extração nov/2026)*, no Claude:
https://claude.ai/artifact/V93FQ8MMGK4VtkPZ1MXdwZ (acesso restrito).

## Principais achados (extração de 23/11/2026)

Números do script desta versão; o documento de achados preliminares tem a discussão completa.

- **236.728 registros** de **25.661 CNPJs**, anos-base 2013 a 2025.
- **Valores extremos dominam os totais:** 369 registros ≥ 1 milhão de t (113 CNPJs) somam 99,97% de tudo o que foi declarado. Máximo: 1,67 × 10¹¹ t de SOx em um único registro.
- **Indício de troca kg↔t:** 334 pares de anos seguidos da mesma série com razão entre 900 e 1.100.
- **Piso e zeros:** 12,2% dos registros têm exatamente 0,01 t e 6,9% têm zero.
- **Cópia entre anos:** 36,7% dos pares de anos seguidos repetem o valor; 20,7% das séries com 3+ anos são constantes.
- **Mesmo valor nos 4 poluentes:** 2.171 combinações CNPJ-ano (1.140 acima de zero).
- **Metodologia:** Estimativa 56%, Medição 30%, Cálculo 14%.
- **Queda em 2025:** a extração pode não incluir relatórios em entrega ou retificação (a confirmar).

## Próximos passos

- [ ] Diagnóstico campo a campo (Campo | Situação atual | Problema | Proposta | Justificativa | Fonte)
- [ ] Propor limites e validações cruzadas a partir das distribuições por categoria
- [ ] Redigir requisitos de TI (RF-PA-01…)
- [ ] Textos para o guia de preenchimento
- [ ] Avaliar impacto na série histórica e na comparabilidade entre anos
