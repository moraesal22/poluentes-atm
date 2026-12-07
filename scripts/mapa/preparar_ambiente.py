"""Cruza os estabelecimentos do mapa com UCs, TIs e biomas e gera a camada de desenho.

Uso: python scripts/mapa/preparar_ambiente.py dados/referencia/camadas_ref.json.gz <pasta_do_painel>

Precisa do core.json já gerado (preparar_ctf.py). Saídas na pasta do painel:
- ambiente.json – para cada CNPJ do core.json: UCs e TI em que o ponto cai e o bioma.
- camadas.json  – geometrias simplificadas para desenhar (UC e TI ~400 m; biomas ~1,5 km).
Pontos sem coordenada ou fora do território ficam sem classificação.
"""
import gzip, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import dentro, simplificar  # noqa: E402

REF, OUT = sys.argv[1], sys.argv[2]
ref = json.load(gzip.open(REF, "rt", encoding="utf-8"))
core = json.load(open(os.path.join(OUT, "core.json"), encoding="utf-8"))
n = core["n"]
lat = np.array(core["lat"]) / 1e4
lon = np.array(core["lon"]) / 1e4
q = np.array(core["f"]) >> 5
ok = (q & 3) == 0
ids = np.nonzero(ok)[0]
px, py = lon[ok], lat[ok]


def cruzar(feats):
    hits = {}
    for k, f in enumerate(feats):
        xs = [p[0] for r in f["g"] for p in r]; ys = [p[1] for r in f["g"] for p in r]
        m = (px >= min(xs)) & (px <= max(xs)) & (py >= min(ys)) & (py <= max(ys))
        if not m.any():
            continue
        cand = np.nonzero(m)[0]
        d = dentro(px[cand], py[cand], f["g"])
        for i in ids[cand[d]]:
            hits.setdefault(int(i), []).append(k)
    return hits


uc = cruzar(ref["uc"]); print(f"em UC: {len(uc):,}")
ti = cruzar(ref["ti"]); print(f"em TI: {len(ti):,}")
bm = cruzar(ref["bioma"])
nomes_bm = sorted({f["a"]["bioma"] for f in ref["bioma"]})
cod_bm = [nomes_bm.index(f["a"]["bioma"]) for f in ref["bioma"]]
bioma = [-1] * n
for i, ks in bm.items():
    bioma[i] = cod_bm[ks[0]]
print(f"com bioma: {sum(1 for b in bioma if b >= 0):,} de {int(ok.sum()):,} pontos no território")


def esparso(h):
    ks = sorted(h)
    return {"i": ks, "v": [h[i][0] if len(h[i]) == 1 else h[i] for i in ks]}


with open(os.path.join(OUT, "ambiente.json"), "w", encoding="utf-8") as fh:
    json.dump({"uc": esparso(uc), "ti": esparso(ti), "bm": bioma, "bmn": nomes_bm,
               "fontes": ref.get("fontes", {})}, fh, ensure_ascii=False, separators=(",", ":"))


def desenho(feats, tol):
    """Anéis como inteiros em milésimos de grau, codificados por diferença."""
    out = []
    for f in feats:
        aneis = []
        for r in f["g"]:
            s = simplificar(r, tol)
            if len(s) < 4:
                s = np.asarray(r)
            v = np.round(np.asarray(s) * 1000).astype(int)
            d = np.vstack([v[:1], np.diff(v, axis=0)]).ravel().tolist()
            if len(d) >= 8:
                aneis.append(d)
        out.append({"a": f["a"], "g": aneis})
    return out


cam = {"uc": desenho(ref["uc"], 0.004), "ti": desenho(ref["ti"], 0.004), "bioma": desenho(ref["bioma"], 0.015),
       "bmn": nomes_bm, "fontes": ref.get("fontes", {})}
with open(os.path.join(OUT, "camadas.json"), "w", encoding="utf-8") as fh:
    json.dump(cam, fh, ensure_ascii=False, separators=(",", ":"))
print("ok:", {k: f"{os.path.getsize(os.path.join(OUT, k))/1e6:.1f} MB" for k in ("ambiente.json", "camadas.json")})
