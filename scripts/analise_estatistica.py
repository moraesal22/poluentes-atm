"""Análise estatística da extração do formulário Poluentes Atmosféricos (RAPP).

Uso: python scripts/analise_estatistica.py <extração.csv> <pasta_referencia> <pasta_saida>

- <extração.csv>: CSV do sistema (separador ';', UTF-8), ex.: dados/brutos/dados_nov_2026.csv
- <pasta_referencia>: municipios.csv e estados.csv (coordenadas IBGE, repositório kelvins/municipios-brasileiros, MIT)
- <pasta_saida>: um JSON {rows, meta} por tabela do painel de análise estatística

Escopo: os 4 poluentes da lista atual (MP, CO, NOx, SOx). Como as quantidades se espalham por
até 13 ordens de grandeza, a análise usa log10 da quantidade (só valores > 0). Zeros são contados à parte.
Nenhum registro é corrigido ou excluído da base; "carga robusta" apenas deixa de somar valores acima
da cerca interna superior de Tukey (Q3 + 1,5·IQR, em log10) do grupo poluente × categoria.
"""
import json, os, re, sys, unicodedata
import numpy as np
import pandas as pd
from scipy import stats

SRC, REF, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
CODE = open(os.path.abspath(__file__), encoding="utf-8").read()
SEED = 42
ANO_MAPA = 2024  # último ano-base completo (2025 ainda parece incompleto na extração)
POLS = ["MP", "CO", "NOx", "SOx"]


def num(x, n=6):
    if x is None:
        return None
    x = float(x)
    if not np.isfinite(x):
        return None
    if x.is_integer() and abs(x) < 2**53:
        return int(x)
    return float(f"{x:.{n}g}")


def save(name, rows, extra_meta=None):
    meta = [{"label": "analise_estatistica.py", "value": CODE, "type": "code", "lang": "python"},
            {"label": "Entrada", "value": "dados_nov_2026.csv (extração de 23/11/2026; 236.728 linhas; anos-base 2013–2025)"}]
    meta += extra_meta or []
    rows = [{k: (num(v) if isinstance(v, (float, np.floating, np.integer)) else v) for k, v in r.items()} for r in rows]
    with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as f:
        json.dump({"rows": rows, "meta": meta}, f, ensure_ascii=False, separators=(",", ":"))


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper()
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 ]", " ", s)).strip()


# ------------------------------------------------------------------ dados
df = pd.read_csv(SRC, sep=";", dtype=str, encoding="utf-8")
df["q"] = pd.to_numeric(df["Quantidade"].str.replace(",", "", regex=False))
df["ano"] = df["Ano"].astype(int)
POLMAP = {"Material Particulado (MP)": "MP", "Monóxido de carbono (CO)": "CO",
          "Óxidos de nitrogênio (NOx)": "NOx", "Óxidos de enxofre (SOx)": "SOx"}
df["pol"] = df["Poluente emitido"].map(POLMAP)
df = df[df["pol"].notna()].copy()
df["met"] = df["Metodologia utilizada"].fillna("(vazio)")
UF = {"ACRE": "AC", "ALAGOAS": "AL", "AMAPA": "AP", "AMAZONAS": "AM", "BAHIA": "BA", "CEARA": "CE",
      "DISTRITO FEDERAL": "DF", "ESPIRITO SANTO": "ES", "GOIAS": "GO", "MARANHAO": "MA", "MATO GROSSO": "MT",
      "MATO GROSSO DO SUL": "MS", "MINAS GERAIS": "MG", "PARA": "PA", "PARAIBA": "PB", "PARANA": "PR",
      "PERNAMBUCO": "PE", "PIAUI": "PI", "RIO DE JANEIRO": "RJ", "RIO GRANDE DO NORTE": "RN",
      "RIO GRANDE DO SUL": "RS", "RONDONIA": "RO", "RORAIMA": "RR", "SANTA CATARINA": "SC",
      "SAO PAULO": "SP", "SERGIPE": "SE", "TOCANTINS": "TO"}
df["uf"] = df["Estado"].map(UF)
df["cat"] = df["Código da Categoria"].str.zfill(2) + " – " + df["Categoria de Atividade"]
df["pos"] = df["q"] > 0
df["lg"] = np.where(df["pos"], np.log10(df["q"].where(df["pos"], 1.0)), np.nan)


def tukey(lg):
    q1, q3 = np.percentile(lg, [25, 75])
    iqr = q3 - q1
    return q1, q3, iqr, q1 - 1.5 * iqr, q3 + 1.5 * iqr, q1 - 3 * iqr, q3 + 3 * iqr


# cercas de Tukey por poluente × categoria (base da soma robusta e da marcação de extremos)
fence = {}
for (p, c), d in df[df["pos"]].groupby(["pol", "cat"]):
    if len(d) >= 20:
        fence[(p, c)] = tukey(d["lg"].values)
pol_fence = {p: tukey(df.loc[df["pos"] & (df["pol"] == p), "lg"].values) for p in POLS}


def fences_for(row_pol, row_cat):
    return fence.get((row_pol, row_cat), pol_fence[row_pol])


f = np.array([fences_for(p, c) for p, c in zip(df["pol"], df["cat"])])
df["ls15"], df["ls3"], df["li15"] = f[:, 4], f[:, 6], f[:, 3]
df["alto15"] = df["pos"] & (df["lg"] > df["ls15"])
df["alto3"] = df["pos"] & (df["lg"] > df["ls3"])
df["baixo15"] = df["pos"] & (df["lg"] < df["li15"])
df["q_rob"] = np.where(df["alto15"], 0.0, df["q"])

rng = np.random.default_rng(SEED)

# ------------------------------------------------------------------ 1. normalidade
rows_norm, rows_hist, rows_qq, resumo = [], [], [], {p: {"pol": p} for p in POLS}
for p in POLS:
    d = df[df["pol"] == p]
    pos = d[d["pos"]]
    variants = {"Bruto (t/ano)": d["q"].values,
                "log10 (valores > 0)": pos["lg"].values,
                "log10 sem o piso de 0,01 t": pos.loc[pos["q"] != 0.01, "lg"].values}
    for nome, x in variants.items():
        samp = rng.choice(x, size=min(5000, len(x)), replace=False)
        w, pw = stats.shapiro(samp)
        k2, pk2 = stats.normaltest(x)
        ad = stats.anderson(x, dist="norm", method="interpolate")
        ks = stats.kstest((x - x.mean()) / x.std(ddof=1), "norm").statistic
        rows_norm.append({"pol": p, "id": f"{p}|{nome}", "transformacao": nome, "n": len(x),
                          "media": x.mean(), "mediana": np.median(x), "dp": x.std(ddof=1),
                          "assimetria": stats.skew(x), "curtose": stats.kurtosis(x),
                          "shapiro_w": w, "shapiro_p": pw, "dagostino_k2": k2, "dagostino_p": pk2,
                          "anderson_a2": ad.statistic, "anderson_p": ad.pvalue, "ks_d": ks})
    lg = pos["lg"].values
    mu, sd = lg.mean(), lg.std(ddof=1)
    edges = np.arange(-2.25, 12.01, 0.25)
    cnt, _ = np.histogram(lg, bins=edges)
    exp = len(lg) * (stats.norm.cdf(edges[1:], mu, sd) - stats.norm.cdf(edges[:-1], mu, sd))
    for a, b, c, e in zip(edges[:-1], edges[1:], cnt, exp):
        if c > 0 or e >= 0.5:
            rows_hist.append({"pol": p, "id": f"{p}|{a:.2f}", "x0": a, "x1": b, "registros": int(c), "esperado_normal": e})
    probs = np.arange(0.005, 1, 0.01)
    zq = np.quantile((lg - mu) / sd, probs)
    vq = np.quantile(lg, probs)
    for pr, zt, za, v in zip(probs, stats.norm.ppf(probs), zq, vq):
        rows_qq.append({"pol": p, "id": f"{p}|{pr:.3f}", "prob": pr, "z_teorico": zt, "z_amostral": za, "log10_t": v})
    r = resumo[p]
    r.update({"registros": len(d), "positivos": len(pos), "zeros": int((d["q"] == 0).sum()),
              "piso": int((d["q"] == 0.01).sum()), "pct_piso": 100 * (d["q"] == 0.01).mean(),
              "assim_bruto": stats.skew(d["q"].values), "assim_log": stats.skew(lg),
              "media_log": mu, "dp_log": sd, "media_geo": 10 ** mu,
              "shapiro_w_log": next(x["shapiro_w"] for x in rows_norm if x["id"] == f"{p}|log10 (valores > 0)"),
              "shapiro_w_sem_piso": next(x["shapiro_w"] for x in rows_norm if x["id"] == f"{p}|log10 sem o piso de 0,01 t")})
save("normalidade", rows_norm, [{"label": "Amostra do Shapiro-Wilk", "value": f"5.000 valores sorteados (semente {SEED}); demais testes usam todos os valores"}])
save("histograma_log", rows_hist)
save("qq", rows_qq)

# ------------------------------------------------------------------ 2. Tukey por poluente (log e escala bruta)
rows_tk = []
for p in POLS:
    d = df[df["pol"] == p]
    lg = d.loc[d["pos"], "lg"].values
    q1, q3, iqr, li15, ls15, li3, ls3 = tukey(lg)
    rq1, rq3 = np.percentile(d["q"], [25, 75])
    rls15 = rq3 + 1.5 * (rq3 - rq1)
    row = {"pol": p, "q1_t": 10 ** q1, "mediana_t": 10 ** np.median(lg), "q3_t": 10 ** q3, "iqr_log": iqr,
           "li15_t": 10 ** li15, "ls15_t": 10 ** ls15, "li3_t": 10 ** li3, "ls3_t": 10 ** ls3,
           "abaixo_li15": int((lg < li15).sum()), "acima_ls15": int((lg > ls15).sum()),
           "abaixo_li3": int((lg < li3).sum()), "acima_ls3": int((lg > ls3).sum()),
           "pct_acima_ls15": 100 * (lg > ls15).mean(), "pct_acima_ls3": 100 * (lg > ls3).mean(),
           "bruto_ls15_t": rls15, "bruto_pct_acima_ls15": 100 * (d["q"] > rls15).mean(),
           "cat_acima_ls3": int(d["alto3"].sum()), "cat_pct_acima_ls3": 100 * d["alto3"].mean(),
           "cat_acima_ls15": int(d["alto15"].sum())}
    rows_tk.append(row)
    resumo[p].update({k: row[k] for k in ["ls15_t", "ls3_t", "acima_ls3", "pct_acima_ls3", "acima_ls15",
                                          "bruto_ls15_t", "bruto_pct_acima_ls15", "cat_acima_ls3", "cat_pct_acima_ls3"]})
save("tukey", rows_tk)

# ------------------------------------------------------------------ 3. boxplots por grupo (cercas de Tukey de cada grupo, em log10)
rows_box = []
DIMS = {"metodologia": "met", "categoria": "cat", "ano": "ano", "uf": "uf"}
for p in POLS:
    d = df[(df["pol"] == p) & df["pos"]]
    for dim, col in DIMS.items():
        for g, x in d.groupby(col):
            lg = x["lg"].values
            if len(lg) < 5:
                continue
            q1, q3, iqr, li15, ls15, li3, ls3 = tukey(lg)
            inside = lg[(lg >= li15) & (lg <= ls15)]
            rows_box.append({"pol": p, "dim": dim, "grupo": str(g), "id": f"{p}|{dim}|{g}", "n": len(lg),
                             "w_lo": 10 ** inside.min(), "q1": 10 ** q1, "mediana": 10 ** np.median(lg), "q3": 10 ** q3,
                             "w_hi": 10 ** inside.max(), "ls15": 10 ** ls15, "ls3": 10 ** ls3,
                             "out_baixo": int((lg < li15).sum()), "out_alto": int((lg > ls15).sum()),
                             "ext_alto": int((lg > ls3).sum()), "pct_out_alto": 100 * (lg > ls15).mean()})
save("boxplot", rows_box, [{"label": "Mínimo por grupo", "value": "grupos com menos de 5 valores positivos ficam de fora"}])

# ------------------------------------------------------------------ 4. testes entre grupos (não paramétricos)
rows_kw, rows_pair = [], []
for p in POLS:
    d = df[(df["pol"] == p) & df["pos"] & (df["met"] != "(vazio)")]
    for dim, col in DIMS.items():
        gs = [x["lg"].values for _, x in d.groupby(col) if len(x) >= 20]
        h, pv = stats.kruskal(*gs)
        n, k = sum(len(g) for g in gs), len(gs)
        rows_kw.append({"pol": p, "id": f"{p}|{dim}", "dim": dim, "grupos": k, "n": n, "h": h, "p": pv,
                        "epsilon2": (h - k + 1) / (n - k)})
    groups = {m: x["lg"].values for m, x in d.groupby("met")}
    pares = [("Medição", "Estimativa"), ("Medição", "Calculo"), ("Calculo", "Estimativa")]
    for a, b in pares:
        u, pv = stats.mannwhitneyu(groups[a], groups[b], alternative="two-sided")
        delta = 2 * u / (len(groups[a]) * len(groups[b])) - 1
        rows_pair.append({"pol": p, "id": f"{p}|{a} × {b}", "comparacao": f"{a} × {b}", "n1": len(groups[a]), "n2": len(groups[b]),
                          "mediana1_t": 10 ** np.median(groups[a]), "mediana2_t": 10 ** np.median(groups[b]),
                          "razao_medianas": 10 ** (np.median(groups[a]) - np.median(groups[b])),
                          "u": u, "p_bonferroni": min(1.0, pv * len(pares)), "delta_cliff": delta})
    med = {m: 10 ** np.median(g) for m, g in groups.items()}
    resumo[p].update({"mediana_medicao": med["Medição"], "mediana_estimativa": med["Estimativa"], "mediana_calculo": med["Calculo"],
                      "razao_med_est": med["Medição"] / med["Estimativa"],
                      "eps2_metodologia": next(r["epsilon2"] for r in rows_kw if r["id"] == f"{p}|metodologia"),
                      "eps2_categoria": next(r["epsilon2"] for r in rows_kw if r["id"] == f"{p}|categoria")})
save("kruskal", rows_kw, [{"label": "Grupos", "value": "grupos com ao menos 20 valores positivos; metodologia vazia excluída"}])
save("metodologia_pares", rows_pair)

# ------------------------------------------------------------------ 5. Benford (1º dígito) e arredondamento
rows_bf, rows_bfr = [], []
esp = np.log10(1 + 1 / np.arange(1, 10))
for p in POLS:
    for versao, x in [("Todos os valores > 0", df.loc[(df["pol"] == p) & df["pos"], "q"].values),
                      ("Sem o piso de 0,01 t", df.loc[(df["pol"] == p) & df["pos"] & (df["q"] != 0.01), "q"].values)]:
        dig = np.floor(x / 10 ** np.floor(np.log10(x))).astype(int)
        dig = np.clip(dig, 1, 9)
        obs = np.bincount(dig, minlength=10)[1:]
        n = obs.sum()
        chi2, pv = stats.chisquare(obs, n * esp)
        mad = np.mean(np.abs(obs / n - esp))
        conf = ("conformidade próxima" if mad <= 0.006 else "conformidade aceitável" if mad <= 0.012
                else "conformidade marginal" if mad <= 0.015 else "não conformidade")
        rows_bfr.append({"pol": p, "id": f"{p}|{versao}", "versao": versao, "n": int(n), "chi2": chi2, "p": pv, "mad": mad, "classe": conf})
        if versao.startswith("Todos"):
            resumo[p].update({"benford_mad": mad, "benford_classe": conf, "benford_d1_obs": 100 * obs[0] / n})
        for i in range(9):
            rows_bf.append({"pol": p, "id": f"{p}|{versao}|{i+1}", "versao": versao, "digito": i + 1,
                            "obs_pct": 100 * obs[i] / n, "esp_pct": 100 * esp[i]})
    x = df.loc[(df["pol"] == p) & (df["q"] >= 1), "q"].values
    inteiro = np.isclose(x, np.round(x))
    xi = np.round(x[inteiro & (x >= 10)])
    resumo[p].update({"pct_inteiros": 100 * inteiro.mean(), "pct_mult10": 100 * (xi % 10 == 0).mean(),
                      "pct_mult100": 100 * (np.round(x[inteiro & (x >= 100)]) % 100 == 0).mean()})
save("benford", rows_bf)
save("benford_resumo", rows_bfr, [{"label": "Classes (MAD, 1º dígito)", "value": "Nigrini: ≤ 0,006 próxima; ≤ 0,012 aceitável; ≤ 0,015 marginal; acima, não conformidade"}])

# ------------------------------------------------------------------ 6. variação ano a ano (Δlog10)
SER = ["CNPJ", "Código da Categoria", "Código do Detalhe", "pol"]
sy = df.groupby(SER + ["ano"], as_index=False)["q"].sum()
nx = sy.copy(); nx["ano"] -= 1
pr = sy.merge(nx, on=SER + ["ano"], suffixes=("_1", "_2"))
pr = pr[(pr["q_1"] > 0) & (pr["q_2"] > 0)].copy()
pr["dl"] = np.log10(pr["q_2"]) - np.log10(pr["q_1"])
rows_dl = []
edges = np.round(np.arange(-6.05, 6.06, 0.1), 2)
for p in POLS:
    x = pr.loc[pr["pol"] == p, "dl"].values
    c, _ = np.histogram(np.clip(x, -6.0, 6.0), bins=edges)
    for a, b, k in zip(edges[:-1], edges[1:], c):
        rows_dl.append({"pol": p, "id": f"{p}|{a:.2f}", "centro": round((a + b) / 2, 2), "pares": int(k)})
    resumo[p].update({"pares": len(x), "pct_pares_iguais": 100 * (np.abs(x) < 1e-9).mean(),
                      "pct_pares_fator2": 100 * (np.abs(x) <= np.log10(2)).mean(),
                      "pares_mais3": int((np.abs(x - 3) <= 0.05).sum()), "pares_menos3": int((np.abs(x + 3) <= 0.05).sum()),
                      "pct_pares_salto2": 100 * (np.abs(x) >= 2).mean()})
save("variacao_anual", rows_dl, [{"label": "Pares", "value": "mesma série (CNPJ, categoria, detalhe, poluente) em anos seguidos, os dois > 0; linhas do mesmo ano somadas; valores fora de ±6 entram nas pontas"}])

# ------------------------------------------------------------------ 7. concentração por CNPJ (ano-base do mapa)
rows_lz = []
for p in POLS:
    d = df[(df["pol"] == p) & (df["ano"] == ANO_MAPA)]
    for versao, col in [("Bruta", "q"), ("Robusta (sem valores acima da cerca de Tukey)", "q_rob")]:
        s = np.sort(d.groupby("CNPJ")[col].sum().values)
        cum = np.concatenate([[0], np.cumsum(s)]) / s.sum()
        pts = np.linspace(0, 1, 101)
        lor = np.interp(pts, np.arange(len(cum)) / (len(cum) - 1), cum)
        gini = 1 - 2 * np.trapezoid(lor, pts)
        top1 = s[::-1][: max(1, int(round(len(s) * 0.01)))].sum() / s.sum()
        for x, y in zip(pts, lor):
            rows_lz.append({"pol": p, "id": f"{p}|{versao}|{x:.2f}", "versao": versao, "pct_cnpjs": 100 * x, "pct_carga": 100 * y})
        key = "bruta" if versao == "Bruta" else "rob"
        resumo[p].update({f"gini_{key}": gini, f"top1_{key}": 100 * top1})
save("lorenz", rows_lz, [{"label": "Ano-base", "value": str(ANO_MAPA)}])

# ------------------------------------------------------------------ 8. espacialização (ano-base do mapa)
mun = pd.read_csv(os.path.join(REF, "municipios.csv"))
est = pd.read_csv(os.path.join(REF, "estados.csv"), encoding="utf-8-sig")
mun = mun.merge(est[["codigo_uf", "uf"]], on="codigo_uf")
mun["k"] = mun["uf"] + "|" + mun["nome"].map(norm)
ALIAS = {"MG|BRASOPOLIS": "MG|BRAZOPOLIS", "SP|EMBU": "SP|EMBU DAS ARTES", "SP|MOJI MIRIM": "SP|MOGI MIRIM",
         "RN|ASSU": "RN|ACU", "PA|SANTA ISABEL DO PARA": "PA|SANTA IZABEL DO PARA",
         "PE|LAGOA DO ITAENGA": "PE|LAGOA DE ITAENGA", "PA|ELDORADO DOS CARAJAS": "PA|ELDORADO DO CARAJAS",
         "RS|SANTANA DO LIVRAMENTO": "RS|SANT ANA DO LIVRAMENTO", "SP|SAO LUIS DO PARAITINGA": "SP|SAO LUIZ DO PARAITINGA",
         "PE|SAO CAITANO": "PE|SAO CAETANO", "PB|SAO DOMINGOS DE POMBAL": "PB|SAO DOMINGOS",
         "TO|SAO VALERIO DA NATIVIDADE": "TO|SAO VALERIO", "MT|POXOREO": "MT|POXOREU"}
df["k"] = (df["uf"] + "|" + df["Município"].map(norm)).replace(ALIAS)
df = df.merge(mun[["k", "codigo_ibge", "nome", "latitude", "longitude"]], on="k", how="left")
sem_coord = df.loc[df["codigo_ibge"].isna(), "k"].unique().tolist()

dm = df[df["ano"] == ANO_MAPA]
rows_mun, rows_uf = [], []
for (p, cod), x in dm[dm["codigo_ibge"].notna()].groupby(["pol", "codigo_ibge"]):
    rows_mun.append({"pol": p, "id": f"{p}|{int(cod)}", "cod_ibge": int(cod), "municipio": x["nome"].iloc[0], "uf": x["uf"].iloc[0],
                     "lat": x["latitude"].iloc[0], "lon": x["longitude"].iloc[0], "cnpjs": x["CNPJ"].nunique(),
                     "carga_robusta_t": x["q_rob"].sum(), "carga_bruta_t": x["q"].sum(),
                     "mediana_t": x["q"].median(), "acima_cerca": int(x["alto15"].sum())})
tot_rob = {p: dm.loc[dm["pol"] == p, "q_rob"].sum() for p in POLS}
cent = est.set_index("uf")[["latitude", "longitude"]]
for (p, u), x in dm.groupby(["pol", "uf"]):
    rows_uf.append({"pol": p, "id": f"{p}|{u}", "uf": u, "lat": cent.loc[u, "latitude"], "lon": cent.loc[u, "longitude"],
                    "cnpjs": x["CNPJ"].nunique(), "registros": len(x), "acima_cerca": int(x["alto15"].sum()),
                    "carga_robusta_t": x["q_rob"].sum(), "pct_carga_robusta": 100 * x["q_rob"].sum() / tot_rob[p],
                    "carga_bruta_t": x["q"].sum(), "mediana_t": x["q"].median(),
                    "pct_acima_cerca": 100 * x["alto15"].mean(), "pct_medicao": 100 * (x["met"] == "Medição").mean()})
for p in POLS:
    m = max((r for r in rows_mun if r["pol"] == p), key=lambda r: r["carga_robusta_t"])
    resumo[p].update({"mun_lider": f'{m["municipio"]} ({m["uf"]})', "mun_lider_pct": 100 * m["carga_robusta_t"] / tot_rob[p]})
    u = sorted([r for r in rows_uf if r["pol"] == p], key=lambda r: -r["carga_robusta_t"])
    resumo[p].update({"uf_lider": u[0]["uf"], "uf_lider_pct": u[0]["pct_carga_robusta"],
                      "top3_uf_pct": sum(r["pct_carga_robusta"] for r in u[:3]),
                      "carga_rob_ano": tot_rob[p], "carga_bruta_ano": dm.loc[dm["pol"] == p, "q"].sum(),
                      "municipios_ano": dm.loc[(dm["pol"] == p) & dm["codigo_ibge"].notna(), "codigo_ibge"].nunique()})
geo_meta = [{"label": "Ano-base", "value": str(ANO_MAPA)},
            {"label": "Coordenadas", "value": "kelvins/municipios-brasileiros (MIT), commit 503e2f7; município casado por UF + nome normalizado"},
            {"label": "Sem coordenada", "value": ", ".join(sem_coord) if sem_coord else "nenhum"}]
save("mapa_municipios", rows_mun, geo_meta)
save("mapa_uf", rows_uf, geo_meta)
save("municipios_base", [{"id": int(r.codigo_ibge), "lat": r.latitude, "lon": r.longitude} for r in mun.itertuples()],
     [{"label": "Fonte", "value": "kelvins/municipios-brasileiros (MIT), commit 503e2f7: sede de todos os municípios, usada como fundo do mapa"}])

# ------------------------------------------------------------------ 9. resumo por poluente (números das conclusões)
save("resumo", [resumo[p] for p in POLS])
print("ok; municípios sem coordenada:", sem_coord)
