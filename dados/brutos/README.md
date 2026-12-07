# Dados brutos (não versionados)

Coloque aqui a extração do formulário de Poluentes Atmosféricos, por exemplo `dados_nov_2026.csv` (extração de 23/11/2026).

Os arquivos desta pasta ficam fora do git (ver `.gitignore`): têm cerca de 59 MB e trazem todos os declarantes identificados.

Formato esperado: CSV separado por `;`, UTF-8, com as colunas
`CNPJ; Razão Social; Estado; Município; Código da Categoria; Categoria de Atividade; Código do Detalhe; Detalhe; Ano; Poluente emitido; Quantidade; Metodologia utilizada; Situação Cadastral`.
