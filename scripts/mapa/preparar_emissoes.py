"""Liga as declarações do formulário Poluentes Atmosféricos (RAPP) aos CNPJs do mapa.

Uso: python scripts/mapa/preparar_emissoes.py <emissoes.csv> <pasta_do_painel>

Lê o CSV de emissões (dados abertos ou extração interna), acha as colunas pelo nome, soma por
CNPJ, ano e poluente (MP, CO, SOx, NOx) e grava emissoes.json alinhado à ordem do nomes.json.

Regra de limpeza (provisória, a confirmar no parecer): registros com quantidade >= LIMITE_T
toneladas são tratados como erro de preenchimento: ficam fora das somas e o CNPJ recebe um alerta.
Nenhum valor é corrigido.

Códigos de saída: 0 = ok; 3 = colunas não reconhecidas (a mensagem lista as que vieram).
"""
import json, os, re, sys, unicodedata
import numpy as np
import pandas as pd

SRC, OUT = sys.argv[1], sys.argv[2]
LIMITE_T = 1e6   # t/ano por registro; ver docs/achados-preliminares-extracao-nov2026.md
N_ANOS = 5       # anos-base mais recentes levados ao mapa
POLS = ["MP", "CO", "SOx", "NOx"]


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


CANDIDATAS = {  # nome normalizado da coluna -> papel
    "cnpj": ["cnpj", "cpf cnpj", "cnpj cpf"],
    "ano": ["ano", "ano base", "ano do relatorio", "ano de referencia"],
    "pol": ["poluente emitido", "poluente", "poluentes emitidos"],
    "qtd": ["quantidade", "quantidade emitida", "quantidade t ano", "quantidade toneladas ano"],
    "met": ["metodologia utilizada", "metodologia"],
}


def ler(caminho):
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            with open(caminho, encoding=enc) as f:
                cab = f.readline()
            sep = ";" if cab.count(";") >= cab.count(",") else ","
            return pd.read_csv(caminho, sep=sep, dtype=str, encoding=enc)
        except UnicodeDecodeError:
            continue
    sys.exit("ERRO: não consegui ler o CSV de emissões (codificação).")


def numero(s):
    """Aceita 1,000.00 (vírgula de milhar), 1.000,00 (padrão BR) e 1000.5."""
    s = s.fillna("").str.strip()
    br = s.str.contains(r",\d{1,2}$") & ~s.str.contains(r"\.\d+$")
    s = s.where(~br, s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False))
    s = s.where(br, s.str.replace(",", "", regex=False))
    return pd.to_numeric(s, errors="coerce")


def poluente(p):
    t = norm(p)
    if "partic" in t or t == "mp":
        return "MP"
    if "monoxido" in t or t == "co":
        return "CO"
    if "enxofre" in t or t.startswith("sox") or t.startswith("so2"):
        return "SOx"
    if "nitrog" in t or t.startswith("nox") or t.startswith("no2"):
        return "NOx"
    return None


df = ler(SRC)
mapa = {}
for col in df.columns:
    for papel, nomes in CANDIDATAS.items():
        if papel not in mapa and norm(col) in nomes:
            mapa[papel] = col
faltam = [p for p in ("cnpj", "ano", "pol", "qtd") if p not in mapa]
if faltam:
    print(f"ERRO: não reconheci as colunas {faltam}. Colunas recebidas: {list(df.columns)}")
    sys.exit(3)
print("colunas:", mapa)

e = pd.DataFrame({
    "cnpj": df[mapa["cnpj"]].str.replace(r"\D", "", regex=True).str.zfill(14),
    "ano": pd.to_numeric(df[mapa["ano"]], errors="coerce"),
    "pol": df[mapa["pol"]].map(poluente),
    "q": numero(df[mapa["qtd"]]),
    "met": df[mapa["met"]].map(norm) if "met" in mapa else "",
})
print(f"{len(e):,} registros; poluente fora da lista: {e.pol.isna().sum():,}; quantidade ilegível: {e.q.isna().sum():,}")
e = e.dropna(subset=["ano", "pol", "q"])
e["ano"] = e.ano.astype(int)
e["ext"] = e.q >= LIMITE_T

nomes = json.load(open(os.path.join(OUT, "nomes.json"), encoding="utf-8"))
pos = {c: i for i, c in enumerate(nomes["cnpj"])}
anos = sorted(e.ano.unique())[-N_ANOS:]
saida = {"limite_t": LIMITE_T, "anos": [int(a) for a in anos], "poluentes": POLS, "por_ano": {}, "resumo": {}}

for ano in anos:
    x = e[e.ano == ano]
    soma = x[~x.ext].pivot_table(index="cnpj", columns="pol", values="q", aggfunc="sum").reindex(columns=POLS)
    g = x.groupby("cnpj")
    # bits: 1 = registro >= LIMITE_T; 2 = mesmo valor nos 4 poluentes; 4 = só Estimativa; 8 = há Medição
    flags = (g.ext.any().astype(int)
             + g.met.agg(lambda m: (m == "estimativa").all()).astype(int) * 4
             + g.met.agg(lambda m: (m == "medicao").any()).astype(int) * 8)
    # mesmo valor (> 0) nos 4 poluentes: sem plausibilidade física
    largo = x.pivot_table(index="cnpj", columns="pol", values="q", aggfunc="sum").reindex(columns=POLS)
    igual = largo.notna().all(axis=1) & (largo.nunique(axis=1) == 1) & (largo["MP"] > 0)
    flags = (flags + igual.reindex(flags.index, fill_value=False).astype(int) * 2).astype(int)
    idx, val = [], []
    for c in flags.index:
        if c not in pos:
            continue
        s = soma.loc[c] if c in soma.index else pd.Series([np.nan] * 4, index=POLS)
        idx.append(pos[c])
        val.append([None if pd.isna(v) else round(float(v), 3) for v in s] + [int(flags[c])])
    ordem = np.argsort(idx)
    saida["por_ano"][str(ano)] = {"i": [idx[k] for k in ordem], "v": [val[k] for k in ordem]}
    saida["resumo"][str(ano)] = {"declarantes": int(flags.size), "no_universo": len(idx),
                                 "fora_do_universo": int(flags.size - len(idx)),
                                 "registros_extremos": int(x.ext.sum())}
    print(ano, saida["resumo"][str(ano)])

with open(os.path.join(OUT, "emissoes.json"), "w", encoding="utf-8") as fh:
    json.dump(saida, fh, ensure_ascii=False, separators=(",", ":"))
print("ok")
