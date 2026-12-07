"""Importa as camadas ambientais (shapefiles oficiais) para uma referência leve e versionável.

Uso:
  python scripts/mapa/importar_camadas.py --cnuc shp_cnuc_2025_08.zip --ti tis_poligonais.zip \
      --bioma dmRgNtTrBmBr_v2025_vetor_e250K.zip --saida dados/referencia/camadas_ref.json.gz

Fontes (baixar à mão quando houver versão nova; não mudam todo dia):
- UCs: MMA, Cadastro Nacional de Unidades de Conservação (CNUC), polígonos.
- TIs: Funai, GeoServer (tis_poligonais).
- Biomas: IBGE, Domínios e Regiões Naturais Terrestres dos Biomas 2025 (camada de domínios), 1:250.000.

Todas em SIRGAS 2000 geográfico (graus). As geometrias são simplificadas com tolerância de
0,0005° (cerca de 50 m) para UCs e TIs e 0,002° (cerca de 200 m) para os biomas.
"""
import argparse, gzip, json, os, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shp import ler_dbf, ler_shp  # noqa: E402
from geo import simplificar  # noqa: E402

TOL = 0.0005


def extrair(zip_path, contem, destino):
    with zipfile.ZipFile(zip_path) as z:
        base = None
        for n in z.namelist():
            b = os.path.basename(n).lower()
            if b.endswith(".shp") and contem in b and "ponto" not in b:
                base = n[:-4]
        if not base:
            sys.exit(f"ERRO: não achei shapefile com '{contem}' em {zip_path}")
        for ext in (".shp", ".dbf", ".prj", ".cpg", ".cst"):
            for n in z.namelist():
                if n.lower() == (base + ext).lower():
                    z.extract(n, destino)
        prj = os.path.join(destino, base + ".prj")
        if os.path.exists(prj) and "GEOGCS" not in open(prj, encoding="latin-1").read()[:20]:
            sys.exit(f"ERRO: {zip_path} não está em coordenadas geográficas; reprojete para SIRGAS 2000 (EPSG:4674).")
        enc = "utf-8"
        for ext in (".cpg", ".cst"):
            p = os.path.join(destino, base + ext)
            if os.path.exists(p):
                v = open(p, encoding="latin-1").read().strip().lower()
                enc = "latin-1" if ("8859" in v or "latin" in v or "1252" in v) else "utf-8"
        return os.path.join(destino, base), enc


def camada(zip_path, contem, attrs, tol=TOL):
    with tempfile.TemporaryDirectory() as t:
        base, enc = extrair(zip_path, contem, t)
        _, regs = ler_dbf(base + ".dbf", enc)
        feats = []
        for reg, (tipo, partes) in zip(regs, ler_shp(base + ".shp")):
            if tipo != 5:
                continue
            aneis = []
            for anel in partes:
                s = simplificar(anel, tol)
                if len(s) >= 4:
                    aneis.append([[round(x, 5), round(y, 5)] for x, y in s])
            if aneis:
                feats.append({"a": {k: reg.get(v, "") for k, v in attrs.items()}, "g": aneis})
    print(f"{contem}: {len(feats)} feições, {sum(len(r) for f in feats for r in f['g']):,} vértices")
    return feats


ap = argparse.ArgumentParser()
ap.add_argument("--cnuc", required=True); ap.add_argument("--ti", required=True); ap.add_argument("--bioma", required=True)
ap.add_argument("--saida", default="dados/referencia/camadas_ref.json.gz")
a = ap.parse_args()
ref = {
    "fontes": {"uc": os.path.basename(a.cnuc), "ti": os.path.basename(a.ti), "bioma": os.path.basename(a.bioma)},
    "uc": camada(a.cnuc, "cnuc", {"nome": "nome_uc", "grupo": "grupo", "cat": "categoria", "esfera": "esfera", "cod": "cd_cnuc"}),
    "ti": camada(a.ti, "tis", {"nome": "terrai_nom", "etnia": "etnia_nome", "fase": "fase_ti", "mod": "modalidade", "uf": "uf_sigla"}),
    "bioma": camada(a.bioma, "dominios", {"bioma": "nm_bm", "dominio": "nm_dm_nat"}, tol=0.002),
}
os.makedirs(os.path.dirname(a.saida), exist_ok=True)
with gzip.open(a.saida, "wt", encoding="utf-8") as f:
    json.dump(ref, f, ensure_ascii=False, separators=(",", ":"))
print("ok:", a.saida, f"{os.path.getsize(a.saida)/1e6:.1f} MB")
