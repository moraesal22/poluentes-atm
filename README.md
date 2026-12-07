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
│   ├── mapa/                   # coleta diária e preparo do mapa CTF/APP
│   ├── painel_pa.py            # estatística descritiva e indicadores de qualidade
│   └── analise_estatistica.py  # normalidade, Tukey, testes, Benford, concentração e mapas
├── dados/
│   ├── brutos/                 # extração do sistema (NÃO versionada; ver README da pasta)
│   ├── referencia/             # sedes municipais (kelvins/municipios-brasileiros, MIT) e camadas_ref.json.gz (UC, TI, biomas)
│   └── processados/            # saídas JSON {rows, meta}
│       └── estatistica/        # saídas da análise estatística
├── paineis/
│   ├── descritivo/             # código do painel descritivo
│   ├── analise-estatistica/    # código do painel de análise estatística
│   └── mapa-ctf/               # mapa CTF/APP (atualizado pelo workflow diário)
├── docs/
│   ├── achados-preliminares-extracao-nov2026.md
│   ├── dicionario-saidas.md
│   └── metodologia-estatistica.md
├── .github/workflows/          # atualização diária do mapa
├── requirements.txt
└── .gitignore
```
## Como reproduzir

```bash
python -m pip install -r requirements.txt
# coloque a extração em dados/brutos/dados_nov_2026.csv
python scripts/painel_pa.py dados/brutos/dados_nov_2026.csv dados/processados
python scripts/analise_estatistica.py dados/brutos/dados_nov_2026.csv dados/referencia dados/processados/estatistica
```

Os scripts leem o CSV (separador `;`, UTF-8) e convertem a quantidade (removem a vírgula de milhar, como em `1,000.00`). `painel_pa.py` grava 9 arquivos JSON e `analise_estatistica.py` grava 15. Cada arquivo traz em `meta` o código-fonte que o gerou, para conferência. Nenhum registro é corrigido ou excluído: os números são descritivos.

Testado com Python 3, pandas 3.0, numpy 2.5 e scipy 1.18. Cada script roda em cerca de 15 s para 236 mil linhas.

## Painéis

| Painel | Conteúdo | Link (acesso restrito) |
|---|---|---|
| Painel estatístico – descritivo | Totais e distribuições por ano, UF, categoria e metodologia; indicadores de qualidade; listas de extremos e pares kg↔t | https://claude.ai/artifact/V93FQ8MMGK4VtkPZ1MXdwZ |
| Análise estatística | Conclusões, normalidade (histograma, Q-Q, testes), cercas de Tukey e boxplots, Kruskal-Wallis e Mann-Whitney, Benford, variação anual, Lorenz e mapas por poluente | https://claude.ai/artifact/SX81D5MY6h4vQX3p64mro6 |

O código das páginas está em `paineis/`. Os dados vêm dos JSON de `dados/processados/`.

## Mapa CTF/APP – Poluentes Atmosféricos (atualização diária)

Mapa interativo dos estabelecimentos do CTF/APP obrigados a declarar o formulário (IN 22/2021, Anexos I a XIX), com alertas de coordenada e, quando a base pública estiver disponível, a declaração de cada CNPJ por ano-base e a carga declarada de MP, CO, SOx e NOx.

| Peça | O que faz |
|---|---|
| `.github/workflows/atualizar-mapa.yml` | Roda todo dia às 06:17 (Brasília) e também pelo botão *Run workflow* na aba Actions |
| `scripts/mapa/coletar.py` | Descobre a URL atual de cada base no portal de dados abertos, baixa, compara o SHA-256 com o `manifesto.json` e só segue se algo mudou |
| `scripts/mapa/preparar_ctf.py` | Lê o zip do CTF/APP, aplica o recorte da IN, calcula os alertas de coordenada e grava `base.json`, `core.json` e `nomes.json` |
| `scripts/mapa/preparar_ambiente.py` | Diz em que UC, terra indígena e bioma cai cada estabelecimento e gera a camada de desenho (`ambiente.json`, `camadas.json`) |
| `scripts/mapa/importar_camadas.py` | Roda à mão quando sair versão nova do CNUC, da Funai ou do IBGE: converte os shapefiles em `dados/referencia/camadas_ref.json.gz` |
| `scripts/mapa/preparar_emissoes.py` | Lê o CSV do formulário, reconhece as colunas pelo nome, soma por CNPJ, ano e poluente e grava `emissoes.json`. Registros ≥ 1 milhão de t ficam fora das somas (regra provisória) |
| `paineis/mapa-ctf/` | Página do mapa (`index.html`) e os JSON que ela lê |

Para rodar localmente:

```bash
python -m pip install -r requirements.txt
python scripts/mapa/coletar.py dados/brutos paineis/mapa-ctf/manifesto.json
python scripts/mapa/preparar_ctf.py dados/brutos/ctf_app_csv.zip paineis/mapa-ctf
python scripts/mapa/preparar_ambiente.py dados/referencia/camadas_ref.json.gz paineis/mapa-ctf
python scripts/mapa/preparar_emissoes.py dados/brutos/rapp_poluentes_atmosfericos.csv paineis/mapa-ctf
cd paineis/mapa-ctf && python -m http.server 8000   # abrir http://localhost:8000
```

Se o layout de alguma base mudar, o script falha com a lista de colunas recebidas. A falha nas emissões não impede a atualização do CTF. Cada execução deixa um resumo na aba Actions.

**Uso interno.** O mapa põe alertas ao lado do nome das empresas; não publicar fora do Ibama.

Próximos passos do mapa:

- [ ] Juntar o branch `mapa-ctf-automatico` ao `main` e rodar o workflow pela primeira vez
- [ ] Conferir o layout do CSV público de emissões e ajustar `preparar_emissoes.py`, se preciso
- [ ] Confirmar se a base pública de emissões é atualizada (a ficha do portal indica 2021)
- [ ] Fechar a regra de limpeza (`LIMITE_T` e demais critérios) com o parecer
- [x] Camadas ambientais: UCs (CNUC 2025_08), terras indígenas (Funai) e biomas (IBGE, domínios 2025)
- [ ] Malha municipal do IBGE: limites desenhados e alerta "coordenada fora do município declarado"
- [ ] Definir a hospedagem interna (TI/Cenima) e redigir a demanda no SEI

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

Da análise estatística (detalhes em `docs/metodologia-estatistica.md`):

- **Log-normal aproximada, mas não normal:** a assimetria cai de 90–250 para 0,1–0,7 em log10, mas a normalidade é rejeitada mesmo em log (pico em 0,01 t e caudas).
- **Tukey só funciona em log10:** na escala original a cerca marcaria 17–20% dos registros; em log10, de 132 a 469 por poluente.
- **Mascaramento:** mesmo sem os valores acima da cerca da categoria, um único município responde por 15–50% da carga robusta de 2024 (ex.: Manaus, 49,5% do MP).
- **Metodologia:** a mediana por Medição é de 7,8 a 13,7 vezes a de Estimativa.
- **Benford:** MP, CO e SOx fora de conformidade; até 47% dos inteiros ≥ 10 terminam em zero.

## Próximos passos

- [ ] Diagnóstico campo a campo (Campo | Situação atual | Problema | Proposta | Justificativa | Fonte)
- [x] Análise estatística das distribuições (normalidade, Tukey, testes, Benford, mapas)
- [ ] Propor limites e validações cruzadas a partir das cercas por categoria (considerar limites absolutos por tipologia, por causa do mascaramento)
- [ ] Redigir requisitos de TI (RF-PA-01…)
- [ ] Textos para o guia de preenchimento
- [ ] Avaliar impacto na série histórica e na comparabilidade entre anos
