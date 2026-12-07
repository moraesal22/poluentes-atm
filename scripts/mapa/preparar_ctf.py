"""Prepara os dados do mapa a partir do zip do CTF/APP (dados abertos do Ibama).

Uso: python scripts/mapa/preparar_ctf.py <ctf_app_csv.zip> <pasta_saida>

Saídas (na pasta do painel):
- base.json  – grade de 0,1° com TODOS os cadastros com coordenada (silhueta do Brasil e UF majoritária).
- core.json  – um registro por CNPJ do universo obrigado ao formulário Poluentes Atmosféricos.
- nomes.json – CNPJ e razão social, na mesma ordem do core.json (carregado depois, para a busca).

Universo: atividade vigente (sem data de término) que obriga o formulário Poluentes Atmosféricos
(IN Ibama nº 22/2021, Anexos I a XIX) e situação cadastral Ativa ou Suspensa.
"""
import io, json, os, sys, zipfile
import numpy as np
import pandas as pd

ZIP, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

COLS = ["CNPJ", "Razão Social", "Código da categoria", "Descrição da categoria", "Código da atividade",
        "Descrição da atividade", "Data de término da atividade", "Potenc. de Pol. da atividade",
        "Município", "UF", "Latitude", "Longitude", "Situação cadastral",
        "Situação atual do último CR emitido"]

# --- IN 22/2021: atividades que preenchem o formulário Poluentes Atmosféricos (Anexo E) ---
# Anexos I a XVI: todas as atividades das categorias 1 a 16, exceto 1-1 (pesquisa mineral)
# e 3-12 (metais preciosos – Decreto 97.634/1989). Categoria 17: Anexo XVII (17-1),
# Anexo XVIII (17-4, 17-57 a 17-61, 17-63 a 17-66, 17-69; 17-62 não) e Anexo XIX (17-5).
# Categorias 18 em diante (Anexos XXI a XXVII): não preenchem.
EXCLUIR = {(1, 1), (3, 12)}
CAT17 = {1, 4, 5, 57, 58, 59, 60, 61, 63, 64, 65, 66, 69}
SIT = {"Ativa": 0, "Suspenso para Averiguações - dados cadastrais inconsistentes e_ou recadastramento": 1,
       "Suspenso para averiguações": 1}
CR = {"ATIVO": 0, "CANCELADO": 1, "NUNCA EMITIDO": 2}
PP = {"Pequeno": 1, "Médio": 2, "Alto": 3}
BR = dict(lat=(-34.8, 5.3), lon=(-74.1, -28.6))
R = 0.1  # célula da grade de fundo, em graus


def ler_zip(caminho):
    partes = []
    with zipfile.ZipFile(caminho) as z:
        nomes = sorted(n for n in z.namelist() if n.lower().endswith(".csv"))
        if not nomes:
            sys.exit("ERRO: o zip do CTF não tem CSV.")
        for n in nomes:
            with z.open(n) as f:
                d = pd.read_csv(io.TextIOWrapper(f, encoding="utf-8"), sep=";", dtype=str)
            faltam = [c for c in COLS if c not in d.columns]
            if faltam:
                sys.exit(f"ERRO: layout do CTF mudou em {n}; faltam colunas: {faltam}")
            partes.append(d[COLS])
    print(f"{len(nomes)} arquivos lidos")
    return pd.concat(partes, ignore_index=True)


df = ler_zip(ZIP)
df["cat"] = pd.to_numeric(df["Código da categoria"], errors="coerce").astype("Int64")
df["atv"] = pd.to_numeric(df["Código da atividade"], errors="coerce").astype("Int64")
df["lat"] = pd.to_numeric(df["Latitude"], errors="coerce")
df["lon"] = pd.to_numeric(df["Longitude"], errors="coerce")
print(f"{len(df):,} linhas; {df.CNPJ.nunique():,} CNPJs")

# --- grade de fundo: todos os cadastros com coordenada no retângulo do Brasil ---
g = df.dropna(subset=["lat", "lon"]).drop_duplicates("CNPJ")
g = g[g.lat.between(*BR["lat"]) & g.lon.between(*BR["lon"])]
cel = pd.DataFrame({"i": np.floor(g.lon / R).astype(int).values, "j": np.floor(g.lat / R).astype(int).values, "uf": g.UF.values})
cnt = cel.groupby(["i", "j", "uf"]).size().rename("n").reset_index()
tot = cnt.groupby(["i", "j"]).n.sum().rename("t")
top = cnt.sort_values("n", ascending=False).drop_duplicates(["i", "j"]).set_index(["i", "j"]).join(tot)
top["share"] = top.n / top.t
ufs = sorted(df.UF.dropna().unique()); ufi = {u: k for k, u in enumerate(ufs)}

# --- universo obrigado ---
c, a = df.cat, df.atv
par = list(zip(c.fillna(0), a.fillna(0)))
obr = (((c >= 1) & (c <= 16)) | ((c == 17) & a.isin(CAT17))).fillna(False) & ~pd.Series([p in EXCLUIR for p in par], index=df.index)
o = df[obr & df["Situação cadastral"].isin(SIT) & df["Data de término da atividade"].isna()].copy()
o["akey"] = o.cat.astype(str) + "-" + o.atv.astype(str)
o["pp"] = o["Potenc. de Pol. da atividade"].map(PP).fillna(0).astype(int)
acts = o.drop_duplicates("akey").set_index("akey")["Descrição da atividade"].to_dict()
akeys = sorted(acts, key=lambda k: tuple(int(x) for x in k.split("-")))
aidx = {k: n for n, k in enumerate(akeys)}
cats = o.drop_duplicates("cat").set_index("cat")["Descrição da categoria"].to_dict()

agg = (o.sort_values(["CNPJ", "pp"], ascending=[True, False]).groupby("CNPJ", sort=True)
       .agg(nome=("Razão Social", "first"), mun=("Município", "first"), uf=("UF", "first"),
            lat=("lat", "first"), lon=("lon", "first"), sit=("Situação cadastral", "first"),
            cr=("Situação atual do último CR emitido", "first"), pp=("pp", "max"),
            acts=("akey", lambda s: sorted({aidx[x] for x in s}))))
print(f"universo: {len(agg):,} CNPJs")

# --- alertas de coordenada (bits) ---
q = np.zeros(len(agg), dtype=int)
sem = (agg.lat.isna() | agg.lon.isna()).values
q[sem] |= 1                                                     # sem coordenada
fora = ~sem & ~(agg.lat.between(*BR["lat"]) & agg.lon.between(*BR["lon"])).values
q[fora] |= 2                                                    # fora do território
chave = pd.MultiIndex.from_arrays([np.floor(agg.lon.fillna(-9999) / R).astype(int), np.floor(agg.lat.fillna(-9999) / R).astype(int)])
m = top.reindex(chave)
q[~sem & ~fora & (m.t.values >= 10) & (m.share.values >= 0.9) & (m.uf.values != agg.uf.values)] |= 4  # UF divergente
cc = agg.lat.round(5).astype(str) + "," + agg.lon.round(5).astype(str)
q[(~sem) & (cc.map(cc.value_counts()) >= 5).values] |= 8       # coordenada em 5+ CNPJs


def casas(x):
    return x.astype(str).str.split(".").str[1].fillna("").str.rstrip("0").str.len()


q[(~sem) & ((casas(agg.lat) <= 2) & (casas(agg.lon) <= 2)).values] |= 16  # baixa precisão
for b, n in [(1, "sem coordenada"), (2, "fora do território"), (4, "UF divergente"), (8, "compartilhada"), (16, "baixa precisão")]:
    print(f"  {n}: {int((q & b > 0).sum()):,}")

muns = sorted(set(zip(agg.uf, agg.mun)))
midx = {mm: k for k, mm in enumerate(muns)}
f = agg.sit.map(SIT).astype(int).values | (agg.cr.map(CR).fillna(2).astype(int).values << 1) | (agg.pp.values << 3) | (q << 5)
lat = [0 if pd.isna(x) else int(round(x * 1e4)) for x in agg.lat]
lon = [0 if pd.isna(x) else int(round(x * 1e4)) for x in agg.lon]
core = {"ufs": ufs, "muns": [[ufi[u], mm] for u, mm in muns], "acts": [[k, acts[k]] for k in akeys],
        "cats": {str(int(k)): v for k, v in cats.items()}, "n": len(agg),
        "mun": [midx[(u, mm)] for u, mm in zip(agg.uf, agg.mun)], "lat": lat, "lon": lon,
        "f": [int(x) for x in f], "a": [x[0] if len(x) == 1 else x for x in agg.acts]}


def salvar(nome, obj):
    with open(os.path.join(OUT, nome), "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, separators=(",", ":"))


salvar("core.json", core)
salvar("nomes.json", {"cnpj": agg.index.tolist(), "nome": agg.nome.fillna("").tolist()})
lab = g.groupby("UF")[["lon", "lat"]].median().round(2)
salvar("base.json", {"r": R, "cells": [[int(i), int(j), ufi[r.uf], int(r.t)] for (i, j), r in top.iterrows()],
                     "lab": {u: [float(lab.loc[u, "lon"]), float(lab.loc[u, "lat"])] for u in lab.index}})
print("ok:", OUT)
