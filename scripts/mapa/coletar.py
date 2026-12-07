"""Baixa as duas bases de dados abertos do Ibama usadas no mapa e registra se mudaram.

Uso: python scripts/mapa/coletar.py [pasta_brutos] [manifesto.json]

- CTF/APP (pessoas jurídicas): zip com um CSV por UF.
- RAPP – Emissões de Poluentes Atmosféricos: CSV.

Para cada base, o script descobre a URL atual pela API do portal (CKAN, package_show) e,
se a API falhar, usa a URL conhecida. Baixa o arquivo, calcula o SHA-256 e compara com o
manifesto da execução anterior (versionado no git). Escreve `mudou=true|false` em
$GITHUB_OUTPUT, para o workflow pular o resto quando nada mudou.
Códigos de saída: 0 = ok; 2 = falha ao baixar a base do CTF (obrigatória).
A base de emissões é opcional: se falhar, o mapa sai só com o CTF e o motivo fica no manifesto.
"""
import hashlib, json, os, sys, time
from datetime import datetime, timezone
import requests

BRUTOS = sys.argv[1] if len(sys.argv) > 1 else "dados/brutos"
MANIF = sys.argv[2] if len(sys.argv) > 2 else "paineis/mapa-ctf/manifesto.json"
PORTAL = "https://dadosabertos.ibama.gov.br"
BASES = {
    "ctf": {
        "dataset": "pessoas-juridicas-inscritas-no-ctf-app",
        "formato": "CSV", "pista": "_csv.zip",
        "fallback": "https://stibamadadosabertosprd.blob.core.windows.net/dados-abertos/dados/CTF/APP/pessoas-juridicas-inscritas-no-ctf-app1_csv.zip",
        "arquivo": "ctf_app_csv.zip", "obrigatoria": True,
    },
    "emissoes": {
        "dataset": "emissoes-de-poluentes-atmosfericos",
        "formato": "CSV", "pista": ".csv",
        "fallback": "https://dadosabertos.ibama.gov.br/dados/RAPP/emissoesPoluentesAtmosfericos/relatorio.csv",
        "arquivo": "rapp_poluentes_atmosfericos.csv", "obrigatoria": False,
    },
}
HDR = {"User-Agent": "poluentes-atm/1.0 (Ibama/Dirapp; atualizacao do mapa CTF/APP)"}


def url_atual(b):
    try:
        r = requests.get(f"{PORTAL}/api/3/action/package_show", params={"id": b["dataset"]}, headers=HDR, timeout=60)
        r.raise_for_status()
        for res in r.json()["result"]["resources"]:
            u = res.get("url") or ""
            if (res.get("format") or "").upper() == b["formato"] and b["pista"] in u:
                return u, "api"
    except Exception as e:  # noqa: BLE001 — qualquer falha da API cai na URL conhecida
        print(f"  API do portal indisponível para {b['dataset']}: {e}")
    return b["fallback"], "fallback"


def baixar(url, destino):
    for tentativa in range(3):
        try:
            with requests.get(url, headers=HDR, timeout=600, stream=True) as r:
                r.raise_for_status()
                h = hashlib.sha256(); n = 0
                with open(destino, "wb") as f:
                    for bloco in r.iter_content(1 << 20):
                        f.write(bloco); h.update(bloco); n += len(bloco)
                return h.hexdigest(), n, r.headers.get("Last-Modified")
        except Exception as e:  # noqa: BLE001
            print(f"  tentativa {tentativa + 1} falhou: {e}")
            time.sleep(10 * (tentativa + 1))
    raise RuntimeError(f"não consegui baixar {url}")


def main():
    os.makedirs(BRUTOS, exist_ok=True)
    antigo = json.load(open(MANIF, encoding="utf-8")) if os.path.exists(MANIF) else {}
    novo = {"verificado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "bases": {}}
    mudou = False
    for nome, b in BASES.items():
        url, origem = url_atual(b)
        print(f"{nome}: {url} ({origem})")
        destino = os.path.join(BRUTOS, b["arquivo"])
        try:
            sha, tam, lm = baixar(url, destino)
        except RuntimeError as e:
            if b["obrigatoria"]:
                print(f"ERRO: {e}"); sys.exit(2)
            print(f"AVISO: {e}. O mapa segue só com o CTF.")
            novo["bases"][nome] = {"url": url, "erro": str(e)}
            if os.path.exists(destino):
                os.remove(destino)
            continue
        ant = antigo.get("bases", {}).get(nome, {})
        alterada = ant.get("sha256") != sha
        mudou |= alterada
        novo["bases"][nome] = {"url": url, "origem_url": origem, "sha256": sha, "bytes": tam,
                               "last_modified": lm,
                               "baixado_em": novo["verificado_em"] if alterada else ant.get("baixado_em")}
        print(f"  {tam/1e6:.1f} MB · {'MUDOU' if alterada else 'sem mudança'}")
    os.makedirs(os.path.dirname(MANIF), exist_ok=True)
    json.dump(novo, open(MANIF, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"mudou={'true' if mudou else 'false'}\n")
    print("mudou =", mudou)


if __name__ == "__main__":
    main()
