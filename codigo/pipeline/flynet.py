"""Shared helpers for the fruit fly connectome experiments.

Loading (FlyWire female brain, Janelia MaleCNS), graph building, community detection,
scoring, cross-dataset cell-type matching and plot styling. Import from a notebook with:

    import sys; sys.path.insert(0, "..")
    from common import flynet as fn
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import igraph as ig
import leidenalg as la
import numpy as np
import pandas as pd
from sklearn.cluster import MiniBatchKMeans
from sklearn.metrics import adjusted_mutual_info_score

# --------------------------------------------------------------------------- paths

def data_dir() -> Path:
    """Shared data folder: $FLY_DATA_DIR, else ../data relative to the notebook."""
    return Path(os.environ.get("FLY_DATA_DIR", Path("..") / "data"))


# --------------------------------------------------------------------------- style

SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e1e0d9"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]   # fixed categorical order
FEMALE, MALE = SERIES[0], SERIES[1]                                # colour follows the dataset
BLUES = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]


def apply_style():
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
        "text.color": INK, "axes.titlecolor": INK, "axes.titlesize": 12, "axes.titleweight": "bold",
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False,
        "font.size": 10, "legend.frameon": False, "figure.dpi": 110,
    })


def seq_cmap():
    import matplotlib.colors as mcolors
    return mcolors.LinearSegmentedColormap.from_list("seq_blue", [SURFACE] + BLUES)


# --------------------------------------------------------------------------- graphs

def graph_from_edges(pre, post, weight, giant=True) -> ig.Graph:
    """Directed weighted igraph; vertex attribute 'root_id' holds the original neuron id."""
    pre, post = np.asarray(pre), np.asarray(post)
    ids = np.unique(np.r_[pre, post])
    idx = pd.Series(np.arange(len(ids)), index=ids)
    g = ig.Graph(n=len(ids), edges=np.c_[idx[pre].values, idx[post].values].tolist(), directed=True)
    g.es["weight"] = np.asarray(weight, dtype=float)
    g.vs["root_id"] = ids
    if giant:
        g = g.connected_components(mode="weak").giant()
    return g


def load_flywire(min_syn=5, root=None):
    """FlyWire v783 female brain. Returns (graph, meta, xyz_um)."""
    root = Path(root or data_dir())
    e = pd.read_parquet(root / "Drosophila_brain_model/Connectivity_783.parquet",
                        columns=["Presynaptic_ID", "Postsynaptic_ID", "Connectivity"])
    e = e[e.Connectivity >= min_syn]
    g = graph_from_edges(e.Presynaptic_ID.values, e.Postsynaptic_ID.values, e.Connectivity.values)
    a = pd.read_csv(root / "flywire_annotations/supplemental_files/Supplemental_file1_neuron_annotations.tsv",
                    sep="\t", low_memory=False)
    meta = a.set_index("root_id").reindex(np.array(g.vs["root_id"]))
    xyz = meta[["pos_x", "pos_y", "pos_z"]].values * np.array([4, 4, 40]) / 1000   # voxels -> µm
    meta = meta.rename(columns={"ito_lee_hemilineage": "hemilineage"})
    return g, meta, xyz


BRAIN_REGIONS = ["CentralBrain", "Optic(L)", "Optic(R)"]
CROSSING = ["descending_neuron", "ascending_neuron", "sensory_ascending"]


def load_malecns_tables(root=None):
    """MaleCNS neuron table with dominant neuropil + region fractions added (all neurons)."""
    root = Path(root or data_dir()) / "malecns"
    meta = json.loads((root / "meta.json").read_text())
    cols = ["bodyId", "status", "superclass", "class", "subclass", "somaSide", "itoleeHl", "trumanHl",
            "type", "flywireType", "dimorphism", "fruDsx", "consensusNt", "somaLocation", "instance", "rootSide"]
    n = pd.read_parquet(root / "neurons.parquet", columns=cols).set_index("bodyId")
    r = pd.read_parquet(root / "roi_counts.parquet", columns=["bodyId", "roi", "upstream", "downstream"])
    r["syn"] = r.upstream + r.downstream
    top = r[r.roi.isin(BRAIN_REGIONS + ["VNC", "CV"])].pivot_table(
        index="bodyId", columns="roi", values="syn", fill_value=0)
    frac = top.div(top.sum(axis=1).replace(0, np.nan), axis=0).reindex(n.index)
    for c in BRAIN_REGIONS + ["VNC"]:
        n[f"frac_{c}"] = frac.get(c, 0.0)
    n["brain_frac"] = n[[f"frac_{c}" for c in BRAIN_REGIONS]].sum(axis=1)
    reg = frac[BRAIN_REGIONS + ["VNC"]].fillna(0)
    n["region"] = reg.idxmax(axis=1).where(reg.sum(axis=1) > 0)
    prim = r[r.roi.isin(set(meta["primary_rois"]))]
    dom = prim.sort_values("syn", ascending=False).drop_duplicates("bodyId").set_index("bodyId").roi
    n["neuropil"] = dom.reindex(n.index)
    n["neuropil_bilateral"] = n.neuropil.str.replace(r"\((L|R)\)$", "", regex=True)
    loc = n.somaLocation.map(lambda s: json.loads(s) if isinstance(s, str) and s.startswith("[") else None)
    n["soma_x"], n["soma_y"], n["soma_z"] = [loc.map(lambda v, i=i: v[i] * 8 / 1000 if v else np.nan)
                                             for i in range(3)]   # 8 nm voxels -> µm
    n["side_any"] = n.somaSide.fillna(n.rootSide.where(n.rootSide.isin(["L", "R"])))
    n = n.rename(columns={"itoleeHl": "hemilineage", "somaSide": "side", "superclass": "super_class",
                          "class": "cell_class", "type": "cell_type"})
    return n, meta


def malecns_edges(min_syn, root=None):
    root = Path(root or data_dir()) / "malecns"
    c = pd.read_parquet(root / "connections_w3.parquet")
    if min_syn < 3:
        raise ValueError("connections were fetched with >= 3 synapses")
    return c[c.weight >= min_syn]


def malecns_brain_ids(n, min_brain_frac=0.5):
    """Proofread neurons that live mostly in the brain, plus brain<->VNC crossing neurons."""
    ok = n.status.isin(["Traced", "Anchor"])
    brain = (n.brain_frac >= min_brain_frac) | (n.super_class.isin(CROSSING) & (n.brain_frac > 0.05))
    return n.index[ok & brain].values


def build_malecns(min_syn, brain_only=True, n=None, root=None):
    """Returns (graph, meta, xyz_um) for the MaleCNS brain (or whole CNS)."""
    if n is None:
        n, _ = load_malecns_tables(root)
    keep = malecns_brain_ids(n) if brain_only else n.index[n.status.isin(["Traced", "Anchor"])].values
    keep = set(keep)
    e = malecns_edges(min_syn, root)
    e = e[e.bodyId_pre.isin(keep) & e.bodyId_post.isin(keep)]
    g = graph_from_edges(e.bodyId_pre.values, e.bodyId_post.values, e.weight.values)
    meta = n.reindex(np.array(g.vs["root_id"]))
    return g, meta, meta[["soma_x", "soma_y", "soma_z"]].values


def graph_stats(g) -> dict:
    indeg, outdeg = np.array(g.indegree()), np.array(g.outdegree())
    w = np.array(g.es["weight"])
    return {"neurons": g.vcount(), "connections": g.ecount(), "mean degree (out)": g.ecount() / g.vcount(),
            "density": g.density(), "reciprocity": g.reciprocity(),
            "median in-degree": float(np.median(indeg)), "max in-degree": int(indeg.max()),
            "median out-degree": float(np.median(outdeg)), "max out-degree": int(outdeg.max()),
            "median synapses / connection": float(np.median(w))}


# --------------------------------------------------------------------------- communities

def cached(path, fn):
    path = Path(path)
    if path.exists():
        return np.load(path)
    arr = np.asarray(fn())
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, arr)
    return arr


def leiden(g, res, seed=1, n_iterations=2):
    p = la.find_partition(g, la.RBConfigurationVertexPartition, weights="weight",
                          resolution_parameter=res, seed=seed, n_iterations=n_iterations)
    return np.array(p.membership)


def infomap_partition(g, seed=1, trials=3):
    import infomap
    im = infomap.Infomap(f"--directed --two-level --num-trials {trials} --silent --seed {seed}")
    im.add_links([(s, t, w) for (s, t), w in zip(g.get_edgelist(), g.es["weight"])])
    im.run()
    mods = im.get_modules()
    return np.array([mods[i] for i in range(g.vcount())])


def modularity(g, m):
    return g.modularity(list(map(int, m)), weights="weight", directed=True)


def effective_k(m, min_size=10):
    return int((pd.Series(m).value_counts() >= min_size).sum())


def spatial_kmeans(xyz, k, seed=1):
    has = ~np.isnan(xyz).any(axis=1)
    lab = np.full(len(xyz), -1)
    lab[has] = MiniBatchKMeans(n_clusters=k, random_state=seed, n_init=3, batch_size=4096).fit_predict(xyz[has])
    return lab


def ami(a, b):
    return adjusted_mutual_info_score(a, b)


def label_masks(meta, labels, has_pos):
    out = {}
    for L in labels:
        v = meta[L]
        out[L] = v.notna().values & has_pos & ~v.astype(str).isin(["na", "nan", "<NA>", "unknown", "None"]).values
    return out


def score_partition(m, meta, masks):
    return {L: ami(meta[L].values[mask].astype(str), m[mask]) for L, mask in masks.items()}


# --------------------------------------------------------------------------- cross-dataset matching

class _UF:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


def match_types(male_flywire_type: pd.Series, female_cell_type: pd.Series):
    """Group FlyWire cell types that the MaleCNS annotation maps to.

    MaleCNS `flywireType` is either a single FlyWire type or a comma-joined list (e.g. "VS1,VS2").
    Some FlyWire type names themselves contain commas, so a key is first looked up whole.
    Returns (male_group, female_group): Series of a matched group label per neuron (NaN if unmatched).
    """
    fem = set(female_cell_type.dropna().unique())
    uf = _UF()
    key_types = {}
    for key in male_flywire_type.dropna().unique():
        if key in fem:
            toks = [key]
        else:
            toks = [t.strip() for t in key.split(",")]
            if not all(t in fem for t in toks):
                continue
        key_types[key] = toks
        for t in toks[1:]:
            uf.union(toks[0], t)
    groups = {}
    for toks in key_types.values():
        for t in toks:
            groups[t] = uf.find(t)
    male_group = male_flywire_type.map(lambda k: groups[key_types[k][0]] if k in key_types else np.nan)
    female_group = female_cell_type.map(groups)
    return male_group, female_group


def majority(labels: pd.Series, groups: pd.Series, min_n=1):
    """Most common label per group; ties use the smallest label. Ignore missing groups."""
    df = pd.DataFrame({"g": groups.values, "l": labels.values}).dropna()
    counts = df.groupby(["g", "l"]).size().rename("n").reset_index()
    tot = counts.groupby("g").n.sum()
    # Explicit tie-breaking keeps the result independent of unstable sort ordering
    # (which can differ between NumPy versions and platforms).
    top = counts.sort_values(["n", "l"], ascending=[False, True]).drop_duplicates("g").set_index("g")
    top["share"] = top.n / tot.reindex(top.index)
    top["size"] = tot.reindex(top.index)
    return top[top["size"] >= min_n][["l", "share", "size"]]
