"""Detecção de comunidades nos dois conectomas e comparação "fiação × posição".

Extraído dos notebooks da minha pesquisa sobre o conectoma da mosca (01_community_detection e
02_male_vs_female), usando as funções de `flynet.py` (copiado do mesmo projeto). Os resultados que
este script produz já estão salvos em `codigo/pipeline/saidas/`; rodar de novo só é preciso para
reproduzi-los do zero (o Infomap leva alguns minutos; o resto fica em cache em `saidas/cache/`).

Dados brutos (~900 MB, fora do repositório), numa pasta indicada pela variável FLY_DATA_DIR:
  Drosophila_brain_model/   git clone https://github.com/philshiu/Drosophila_brain_model
  flywire_annotations/      git clone https://github.com/flyconnectome/flywire_annotations
  malecns/                  baixado do neuPrint (male-cns:v1.0) com token pessoal; ver README da pasta

Saídas (em codigo/pipeline/saidas/):
  partitions_flywire_v783.parquet       fêmea: Leiden (7 resoluções, seed 1) e Infomap por neurônio
  partitions_malecns_brain_w8.parquet   macho: idem (colunas com sufixo _seed1)
  ami_scores.csv, male_ami_scores.csv   concordância (AMI) de cada partição e do k-means espacial com
                                        cada rótulo anatômico

Requisitos:  pip install pandas pyarrow igraph leidenalg infomap scikit-learn

Uso:  FLY_DATA_DIR=/caminho/dos/dados python codigo/pipeline/comunidades.py [--verificar]
      --verificar: só recalcula Leiden γ = 0,5 nos dois sexos e compara com as partições salvas
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flynet as fn  # noqa: E402

SAIDAS = Path(__file__).resolve().parent / "saidas"
CACHE = SAIDAS / "cache"

FEMEA_MIN_SINAPSES = 5    # convenção do FlyWire
MACHO_MIN_SINAPSES = 8    # escolhido no notebook 02 para igualar o grau médio da fêmea (20,6 vs 20,4):
                          # a Janelia detecta mais sinapses por conexão (mediana 13 vs 8 no FlyWire)
RESOLUCOES = [0.1, 0.25, 0.5, 1, 2, 4, 8]
SEED = 1

F_ROTULOS = ["side", "super_class", "cell_class", "hemilineage", "cell_type"]
M_ROTULOS = ["side", "super_class", "cell_class", "hemilineage", "neuropil_bilateral", "cell_type"]


def particoes(g, prefixo, sufixo=""):
    """Leiden em todas as resoluções + Infomap, com cache."""
    out = {}
    for res in RESOLUCOES:
        t = time.time()
        out[f"leiden_{res}{sufixo}"] = fn.cached(CACHE / f"{prefixo}_leiden_res{res}_seed{SEED}.npy",
                                                 lambda res=res: fn.leiden(g, res, seed=SEED))
        print(f"  {prefixo} Leiden γ={res}: {fn.effective_k(out[f'leiden_{res}{sufixo}'])} comunidades "
              f"(≥10 neurônios), {time.time() - t:.0f}s")
    t = time.time()
    out["infomap"] = fn.cached(CACHE / f"{prefixo}_infomap.npy", lambda: fn.infomap_partition(g, seed=SEED))
    print(f"  {prefixo} Infomap: {fn.effective_k(out['infomap'])} módulos (≥10 neurônios), {time.time() - t:.0f}s")
    return out


def pontuar(parts, meta, xyz, rotulos, prefixo):
    """AMI de cada partição da rede e de um k-means nas posições com o mesmo k (baseline espacial)."""
    tem_pos = ~np.isnan(xyz).any(axis=1)
    masks = fn.label_masks(meta, rotulos, tem_pos)
    recs = []
    for nome, m in parts.items():
        metodo = "Infomap" if nome == "infomap" else "Leiden"
        param = np.nan if metodo == "Infomap" else float(nome.split("_")[1])
        recs.append({"method": metodo, "param": param, "k": fn.effective_k(m), **fn.score_partition(m, meta, masks)})
    for k in sorted({r["k"] for r in recs}):
        sp = fn.cached(CACHE / f"{prefixo}_spatial_k{k}.npy", lambda k=k: fn.spatial_kmeans(xyz, k, seed=SEED))
        recs.append({"method": "Spatial k-means", "param": k, "k": k, **fn.score_partition(sp, meta, masks)})
    return pd.DataFrame(recs)


def main():
    verificar = "--verificar" in sys.argv
    SAIDAS.mkdir(exist_ok=True)

    # ---------------------------------------------------------------- fêmea (FlyWire v783)
    print("fêmea: montando o grafo")
    gf, mf, xf = fn.load_flywire(FEMEA_MIN_SINAPSES)
    print(f"  {gf.vcount():,} neurônios, {gf.ecount():,} conexões")
    if verificar:
        salvo = pd.read_parquet(SAIDAS / "partitions_flywire_v783.parquet").set_index("root_id")
        novo = fn.leiden(gf, 0.5, seed=SEED)
        ref = salvo.reindex(np.array(gf.vs["root_id"]))["leiden_0.5"].to_numpy()
        print(f"  fêmea γ=0,5: AMI com a partição salva = {fn.ami(ref, novo):.4f}")
    else:
        pf = particoes(gf, "femea")
        pd.DataFrame({"root_id": gf.vs["root_id"], **pf}).to_parquet(SAIDAS / "partitions_flywire_v783.parquet")
        pontuar(pf, mf, xf, F_ROTULOS, "femea").rename(columns={"hemilineage": "ito_lee_hemilineage"}) \
            .to_csv(SAIDAS / "ami_scores.csv", index=False)
    del gf

    # ---------------------------------------------------------------- macho (MaleCNS v1.0, só cérebro)
    print("macho: montando o grafo")
    gm, mm, xm = fn.build_malecns(MACHO_MIN_SINAPSES)
    print(f"  {gm.vcount():,} neurônios, {gm.ecount():,} conexões")
    if verificar:
        salvo = pd.read_parquet(SAIDAS / "partitions_malecns_brain_w8.parquet").set_index("bodyId")
        novo = fn.leiden(gm, 0.5, seed=SEED)
        ref = salvo.reindex(np.array(gm.vs["root_id"]))["leiden_0.5_seed1"].to_numpy()
        print(f"  macho γ=0,5: AMI com a partição salva = {fn.ami(ref, novo):.4f}")
        return
    pm = particoes(gm, "macho", sufixo="_seed1")
    pd.DataFrame({"bodyId": gm.vs["root_id"], **pm}).to_parquet(SAIDAS / "partitions_malecns_brain_w8.parquet")
    pontuar(pm, mm, xm, M_ROTULOS, "macho").to_csv(SAIDAS / "male_ami_scores.csv", index=False)
    print("pronto")


if __name__ == "__main__":
    main()
