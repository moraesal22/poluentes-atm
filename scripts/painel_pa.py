"""Agrega a extração do formulário Poluentes Atmosféricos (RAPP) para o painel estatístico.

Entrada: dados_nov_2026.csv (separador ';', UTF-8). Saída: um JSON {rows, meta} por tabela do painel.
Quantidade em t/ano, como declarada; vírgula de milhar ("1,000.00") é removida antes da conversão.
"""
import json, sys, os
import numpy as np
import pandas as pd

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
CODE = open(os.path.abspath(__file__), encoding="utf-8").read()

df = pd.read_csv(SRC, sep=";", dtype=str, encoding="utf-8")
df["q"] = pd.to_numeric(df["Quantidade"].str.replace(",", "", regex=False))
df["ano"] = df["Ano"].astype(int)
POL = {"Material Particulado (MP)": "MP", "Monóxido de carbono (CO)": "CO",
       "Óxidos de nitrogênio (NOx)": "NOx", "Óxidos de enxofre (SOx)": "SOx"}
df["pol"] = df["Poluente emitido"].map(POL).fillna("Outros")
df["met"] = df["Metodologia utilizada"].fillna("(vazio)")
UF = {"ACRE": "AC", "ALAGOAS": "AL", "AMAPA": "AP", "AMAZONAS": "AM", "BAHIA": "BA", "CEARA": "CE",
      "DISTRITO FEDERAL": "DF", "ESPIRITO SANTO": "ES", "GOIAS": "GO", "MARANHAO": "MA", "MATO GROSSO": "MT",
      "MATO GROSSO DO SUL": "MS", "MINAS GERAIS": "MG", "PARA": "PA", "PARAIBA": "PB", "PARANA": "PR",
      "PERNAMBUCO": "PE", "PIAUI": "PI", "RIO DE JANEIRO": "RJ", "RIO GRANDE DO NORTE": "RN",
      "RIO GRANDE DO SUL": "RS", "RONDONIA": "RO", "RORAIMA": "RR", "SANTA CATARINA": "SC",
      "SAO PAULO": "SP", "SERGIPE": "SE", "TOCANTINS": "TO"}
df["uf"] = df["Estado"].map(UF).fillna(df["Estado"])
df["cat"] = df["Código da Categoria"].str.zfill(2) + " – " + df["Categoria de Atividade"]
POLS = ["Todos", "MP", "CO", "NOx", "SOx", "Outros"]


def sub(p):
    return df if p == "Todos" else df[df["pol"] == p]


def r(x, n=4):
    if x is None or (isinstance(x, float) and (np.isnan(x) or np.isinf(x))):
        return None
    return float(round(float(x), n)) if not float(x).is_integer() else int(x) if abs(x) < 2**53 else float(x)


def pct(a, b):
    return r(100 * a / b, 2) if b else None


def save(name, rows):
    meta = [{"label": "painel_pa.py", "value": CODE, "type": "code", "lang": "python"},
            {"label": "Entrada", "value": "dados_nov_2026.csv (extração de 23/11/2026; 236.728 linhas; anos-base 2013–2025)"}]
    with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as f:
        json.dump({"rows": rows, "meta": meta}, f, ensure_ascii=False, separators=(",", ":"))


# ---------- séries e pares de anos (base dos indicadores de qualidade) ----------
SER = ["CNPJ", "Código da Categoria", "Código do Detalhe", "pol"]
sy = df.groupby(SER + ["ano"], as_index=False)["q"].sum()  # várias linhas no mesmo ano são somadas
nxt = sy.copy(); nxt["ano"] -= 1
pairs = sy.merge(nxt, on=SER + ["ano"], suffixes=("_1", "_2"))  # ano e ano+1 da mesma série
pairs["ano_2"] = pairs["ano"] + 1
pos = (pairs["q_1"] > 0) & (pairs["q_2"] > 0)
ratio = np.where(pos, np.maximum(pairs["q_1"], pairs["q_2"]) / np.minimum(pairs["q_1"], pairs["q_2"]).where(pos, 1), np.nan)
pairs["razao"] = ratio
pairs["kgt"] = (pairs["razao"] >= 900) & (pairs["razao"] <= 1100)
pairs["salto"] = pairs["razao"] > 10 ** 3.5
pairs["igual"] = pairs["q_1"] == pairs["q_2"]
ser_n = sy.groupby(SER).agg(anos=("ano", "nunique"), vmin=("q", "min"), vmax=("q", "max")).reset_index()
ser_n["const"] = ser_n["vmin"] == ser_n["vmax"]

# ---------- kpis ----------
rows = []
tot_all = df["q"].sum()
for p in POLS:
    d = sub(p); q = d["q"]; n = len(d)
    mc = d["met"].value_counts()
    big = q >= 1e6
    rows.append({"pol": p, "registros": n, "cnpjs": d["CNPJ"].nunique(),
                 "mediana": r(q.median()), "p90": r(q.quantile(.9)), "p99": r(q.quantile(.99)), "max": r(q.max()),
                 "zeros": int((q == 0).sum()), "piso001": int((q == 0.01).sum()),
                 "pct_zero_ou_piso": pct(((q == 0) | (q == 0.01)).sum(), n),
                 "ge1e6": int(big.sum()), "cnpjs_ge1e6": d.loc[big, "CNPJ"].nunique(),
                 "pct_soma_ge1e6": pct(q[big].sum(), q.sum()),
                 "pct_estimativa": pct(mc.get("Estimativa", 0), n), "pct_medicao": pct(mc.get("Medição", 0), n),
                 "pct_calculo": pct(mc.get("Calculo", 0), n)})
save("kpis", rows)

# ---------- por ano ----------
rows = []
for p in POLS:
    for a, d in sub(p).groupby("ano"):
        q = d["q"]
        rows.append({"pol": p, "ano": int(a), "registros": len(d), "cnpjs": d["CNPJ"].nunique(),
                     "soma_bruta": r(q.sum(), 2), "soma_sem_1e6": r(q[q < 1e6].sum(), 2),
                     "soma_sem_1e5": r(q[q < 1e5].sum(), 2),
                     "p25": r(q.quantile(.25)), "mediana": r(q.median()), "p75": r(q.quantile(.75)),
                     "p90": r(q.quantile(.9))})
save("por_ano", rows)

# ---------- faixas de ordem de grandeza ----------
BINS = [("0", lambda q: q == 0), ("0,01 exato", lambda q: q == 0.01),
        ("0 a 0,1 (exceto 0,01)", lambda q: (q > 0) & (q < 0.1) & (q != 0.01)),
        ("0,1 a 1", lambda q: (q >= 0.1) & (q < 1)), ("1 a 10", lambda q: (q >= 1) & (q < 10)),
        ("10 a 100", lambda q: (q >= 10) & (q < 100)), ("100 a 1 mil", lambda q: (q >= 100) & (q < 1e3)),
        ("1 mil a 10 mil", lambda q: (q >= 1e3) & (q < 1e4)), ("10 mil a 100 mil", lambda q: (q >= 1e4) & (q < 1e5)),
        ("100 mil a 1 mi", lambda q: (q >= 1e5) & (q < 1e6)), ("1 mi a 1 bi", lambda q: (q >= 1e6) & (q < 1e9)),
        ("≥ 1 bi", lambda q: q >= 1e9)]
rows = []
for p in POLS:
    q = sub(p)["q"]
    for i, (lab, f) in enumerate(BINS):
        k = int(f(q).sum())
        rows.append({"pol": p, "ordem": i + 1, "faixa": lab, "registros": k, "pct": pct(k, len(q))})
save("faixas", rows)

# ---------- metodologia por ano ----------
rows = []
for p in POLS:
    for a, d in sub(p).groupby("ano"):
        mc = d["met"].value_counts()
        rows.append({"pol": p, "ano": int(a), "Estimativa": int(mc.get("Estimativa", 0)),
                     "Medição": int(mc.get("Medição", 0)), "Calculo": int(mc.get("Calculo", 0)),
                     "vazio": int(mc.get("(vazio)", 0)), "total": len(d)})
save("metodologia", rows)

# ---------- UF ----------
rows = []
for p in POLS:
    for u, d in sub(p).groupby("uf"):
        rows.append({"pol": p, "uf": u, "registros": len(d), "cnpjs": d["CNPJ"].nunique(),
                     "mediana": r(d["q"].median()), "pct_medicao": pct((d["met"] == "Medição").sum(), len(d)),
                     "ge1e6": int((d["q"] >= 1e6).sum())})
save("uf", rows)

# ---------- categoria ----------
rows = []
for p in POLS:
    for c, d in sub(p).groupby("cat"):
        rows.append({"pol": p, "categoria": c, "registros": len(d), "cnpjs": d["CNPJ"].nunique(),
                     "mediana": r(d["q"].median()), "p90": r(d["q"].quantile(.9)),
                     "pct_medicao": pct((d["met"] == "Medição").sum(), len(d)),
                     "ge1e6": int((d["q"] >= 1e6).sum())})
save("categoria", rows)

# ---------- indicadores de qualidade ----------
rows = []
dup_exact = df.drop(columns=["q", "ano", "pol", "met", "uf", "cat"]).duplicated()
for p in POLS:
    d = sub(p); q = d["q"]; n = len(d)
    pp = pairs if p == "Todos" else pairs[pairs["pol"] == p]
    ss = ser_n if p == "Todos" else ser_n[ser_n["pol"] == p]
    ss3 = ss[ss["anos"] >= 3]
    combos = d.groupby(["CNPJ", "ano", "Poluente emitido"]).size()
    ind = [
        ("Registros com valor zero", int((q == 0).sum()), n, "registros"),
        ("Registros com exatamente 0,01 t (menor valor com 2 casas)", int((q == 0.01).sum()), n, "registros"),
        ("Registros ≥ 1 milhão de t", int((q >= 1e6).sum()), n, "registros"),
        ("Pares de anos seguidos com razão ≈ 1.000 (±10%) – indício de kg↔t", int(pp["kgt"].sum()), int(pp["razao"].notna().sum()), "pares com os 2 anos > 0"),
        ("Pares de anos seguidos que variam mais de 3,5 ordens de grandeza", int(pp["salto"].sum()), int(pp["razao"].notna().sum()), "pares com os 2 anos > 0"),
        ("Pares de anos seguidos com valor idêntico (cópia)", int(pp["igual"].sum()), len(pp), "pares de anos"),
        ("Séries com 3+ anos e o mesmo valor em todos", int(ss3["const"].sum()), len(ss3), "séries com 3+ anos"),
        ("CNPJ + ano + poluente com mais de uma linha", int((combos > 1).sum()), len(combos), "combinações"),
        ("Linhas duplicadas exatas (cópias além da 1ª)", int(dup_exact[d.index].sum()), n, "registros"),
        ("Metodologia vazia", int((d["met"] == "(vazio)").sum()), n, "registros"),
    ]
    if p == "Todos":
        w = df[df["pol"] != "Outros"].pivot_table(index=["CNPJ", "ano"], columns="pol", values="q", aggfunc="sum").dropna()
        same = w.nunique(axis=1) == 1
        ind += [("CNPJ-ano com o mesmo valor nos 4 poluentes (MP, CO, SOx, NOx)", int(same.sum()), len(w), "CNPJ-ano com os 4 declarados"),
                ("…dos quais com valor acima de zero", int((same & (w["MP"] > 0)).sum()), len(w), "CNPJ-ano com os 4 declarados"),
                ("Registros com poluente fora da lista atual (legado)", int((df["pol"] == "Outros").sum()), n, "registros")]
    for i, (lab, k, b, bl) in enumerate(ind):
        rows.append({"pol": p, "id": f"{p}-{i+1:02d}", "ordem": i + 1, "indicador": lab, "n": k, "base": b,
                     "base_desc": bl, "pct": pct(k, b)})
save("qualidade", rows)

# ---------- registros extremos (≥ 1 milhão de t) ----------
big = df[df["q"] >= 1e6].copy()
med_other = []
for _, x in big.iterrows():
    s = sy[(sy["CNPJ"] == x["CNPJ"]) & (sy["Código da Categoria"] == x["Código da Categoria"]) &
           (sy["Código do Detalhe"] == x["Código do Detalhe"]) & (sy["pol"] == x["pol"]) & (sy["ano"] != x["ano"])]
    med_other.append(s["q"].median() if len(s) else np.nan)
big["med_outros"] = med_other
big = big.sort_values("q", ascending=False)
rows = []
for i, (_, x) in enumerate(big.iterrows()):
    mo = x["med_outros"]
    rows.append({"id": f"X{i+1:03d}", "pol": x["pol"], "cnpj": x["CNPJ"], "razao_social": x["Razão Social"],
                 "uf": x["uf"], "categoria": x["cat"], "detalhe": x["Detalhe"], "ano": int(x["ano"]),
                 "quantidade": r(x["q"], 2), "metodologia": x["met"], "situacao": x["Situação Cadastral"],
                 "mediana_outros_anos": r(mo, 2) if not np.isnan(mo) else None,
                 "vezes_mediana": r(x["q"] / mo, 1) if (not np.isnan(mo) and mo > 0) else None})
save("extremos", rows)

# ---------- pares kg↔t ----------
names = df.drop_duplicates("CNPJ").set_index("CNPJ")["Razão Social"]
ufs = df.drop_duplicates("CNPJ").set_index("CNPJ")["uf"]
k = pairs[pairs["kgt"]].sort_values("razao", key=lambda s: (s - 1000).abs())
k = k.assign(maior=np.maximum(k["q_1"], k["q_2"])).sort_values("maior", ascending=False)
rows = []
for i, (_, x) in enumerate(k.iterrows()):
    rows.append({"id": f"K{i+1:03d}", "pol": x["pol"], "cnpj": x["CNPJ"], "razao_social": names.get(x["CNPJ"], ""),
                 "uf": ufs.get(x["CNPJ"], ""), "categoria": int(x["Código da Categoria"]), "ano_1": int(x["ano"]),
                 "valor_1": r(x["q_1"], 2), "ano_2": int(x["ano_2"]), "valor_2": r(x["q_2"], 2),
                 "razao": r(x["razao"], 1), "sentido": "subiu ×1000" if x["q_2"] > x["q_1"] else "caiu ÷1000"})
save("kg_t", rows)
print("ok")
