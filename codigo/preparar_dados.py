"""Gera os arquivos de `dados/` a partir das partições da pesquisa e dos dados brutos.

Entrada:
  codigo/pipeline/saidas/      partições (Leiden γ = 0,5, seed 1) e scores AMI, de pipeline/comunidades.py
  $FLY_DATA_DIR/               dados brutos (ver o cabeçalho de pipeline/comunidades.py)

Saída (pasta dados/):
  femea_neuronios.csv.gz, macho_neuronios.csv.gz
      um neurônio por linha: id, classes, tipo, comunidade e posição do CORPO CELULAR (soma) em µm,
      em vista frontal (x: direita da mosca à esquerda do leitor; y: dorsal para cima; z: profundidade).
      Sem soma dentro do volume (sobretudo neurônios sensoriais, cujo corpo fica na antena, no olho
      etc.): x, y, z vazios.
      No macho, x, y, z também ficam vazios quando o corpo está no cordão ventral (soma_no_cordao).
      No macho: com_femea = comunidade da fêmea que corresponde à comunidade do macho;
                com_tipo_femea = comunidade da fêmea onde está o tipo celular (× lado) do neurônio.
  comunidades.csv     nome de cada comunidade da fêmea e a evidência usada para dar o nome
  ami_femea.csv, ami_macho.csv   concordância de cada partição com tipo celular e hemilinhagem

Requisitos: os mesmos de pipeline/comunidades.py.

Uso:  FLY_DATA_DIR=/caminho/dos/dados python codigo/preparar_dados.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "codigo" / "pipeline"))
import flynet as fn  # noqa: E402

SAIDAS = ROOT / "codigo" / "pipeline" / "saidas"
DADOS = ROOT / "dados"
RES = "0.5"                       # resolução grossa usada na figura
MIN_FRAC = 0.01                   # comunidades com < 1% dos neurônios = "pequenas"
VISUAIS = ["optic", "visual_projection", "visual_centrifugal"]
PARTES_MB = {"CA", "PED", "aL", "a'L", "bL", "b'L", "gL"}     # cálice, pedúnculo e lobos do corpo cogumelar
Y_CORDAO, Z_CORDAO = -440, 400    # macho (µm, vista frontal): corpos abaixo ou atrás disso estão no cordão ventral

# Nomes dados por mim depois de olhar a composição de cada comunidade (impressa ao rodar o script).
# O algoritmo não viu nenhum rótulo: os nomes são só descrições.
NOMES = {
    0: "Lobo óptico direito",
    1: "Lobo óptico esquerdo",
    2: "Olfato e corpo cogumelar",
    6: "Complexo central",
    3: "Cérebro ventral",
    4: "Protocérebro ventrolateral",
    5: "Mecanossensorial",
}


def vista_frontal(x, y, z, lado):
    """Vista de frente: direita da mosca à esquerda do leitor, dorsal para cima."""
    xy = pd.DataFrame({"x": x, "y": -y, "z": z})
    med = xy.x.groupby(np.asarray(lado)).median()
    if med.get("L", 0) < med.get("R", 0):
        xy["x"] = -xy.x
    return xy


def grandes(m):
    vc = pd.Series(m).value_counts()
    return [c for c, v in vc.items() if v >= MIN_FRAC * len(m)]


def pct(v):
    return f"{100 * v:.0f}%"


def main():
    D = fn.data_dir()
    DADOS.mkdir(exist_ok=True)

    # ---------------------------------------------------------------- fêmea
    pf = pd.read_parquet(SAIDAS / "partitions_flywire_v783.parquet", columns=["root_id", f"leiden_{RES}"])
    a = pd.read_csv(D / "flywire_annotations/supplemental_files/Supplemental_file1_neuron_annotations.tsv",
                    sep="\t", low_memory=False,
                    usecols=["root_id", "super_class", "cell_class", "cell_type", "side", "soma_x", "soma_y", "soma_z"])
    fem = pf.merge(a, on="root_id", how="left").rename(columns={"root_id": "id", f"leiden_{RES}": "community"})
    fem["lado"] = fem.side.map({"left": "L", "right": "R", "center": "M"})
    soma = fem[["soma_x", "soma_y", "soma_z"]].to_numpy() * np.array([4, 4, 40]) / 1000     # voxels -> µm
    fem[["x", "y", "z"]] = vista_frontal(soma[:, 0], soma[:, 1], soma[:, 2], fem.lado).to_numpy()

    # ---------------------------------------------------------------- macho
    mt, meta = fn.load_malecns_tables()
    pm = pd.read_parquet(SAIDAS / "partitions_malecns_brain_w8.parquet", columns=["bodyId", f"leiden_{RES}_seed1"])
    mac = pm.join(mt, on="bodyId").rename(columns={"bodyId": "id", f"leiden_{RES}_seed1": "community"})
    mac["lado"] = mac.side_any
    mac[["x", "y", "z"]] = vista_frontal(mac.soma_x, mac.soma_y, mac.soma_z, mac.lado).to_numpy()
    # neurônios ascendentes com corpo no cordão ventral (abaixo ou atrás do cérebro): sem posição no cérebro
    mac["soma_no_cordao"] = (mac.y < Y_CORDAO) | (mac.z > Z_CORDAO)
    mac.loc[mac.soma_no_cordao, ["x", "y", "z"]] = np.nan

    # ---------------------------------------------------------------- tipos casados entre os sexos
    # unidade = tipo celular × lado, como no notebook 02 da pesquisa
    mg, fg = fn.match_types(mac.flywireType.reset_index(drop=True), fem.cell_type.reset_index(drop=True))
    fem["unidade"] = (fg + "|" + fem.lado.reset_index(drop=True)).to_numpy()
    mac["unidade"] = (mg + "|" + mac.lado.reset_index(drop=True)).to_numpy()
    tp_f = fn.majority(fem.community, fem.unidade).l          # unidade -> comunidade majoritária na fêmea
    tp_m = fn.majority(mac.community, mac.unidade).l          # unidade -> comunidade majoritária no macho

    big_f, big_m = grandes(fem.community), grandes(mac.community)
    mac["com_tipo_femea"] = mac.unidade.map(tp_f).where(lambda s: s.isin(big_f)).fillna(-1).astype(int)
    m2f = {}
    for c in big_m:          # comunidade do macho -> comunidade da fêmea de onde vêm seus tipos (≥ 40%)
        dest = mac.loc[(mac.community == c) & (mac.com_tipo_femea >= 0), "com_tipo_femea"].value_counts(normalize=True)
        if len(dest) and dest.iloc[0] >= 0.4:
            m2f[c] = int(dest.index[0])
    f2m = {f: m for m, f in m2f.items()}
    mac["com_femea"] = mac.community.map(m2f).fillna(-1).astype(int)

    # para onde vão, no macho, os tipos de cada comunidade da fêmea (como na fig_community_correspondence)
    fd = fem[["community", "unidade"]].dropna().assign(m=lambda d: d.unidade.map(tp_m)).dropna()
    destino = pd.crosstab(fd.community, fd.m, normalize="index")

    # ---------------------------------------------------------------- evidência para os nomes
    r = pd.read_parquet(D / "malecns/roi_counts.parquet", columns=["bodyId", "roi", "upstream", "downstream"])
    r = r[r.roi.isin(set(meta["primary_rois"])) & ~r.roi.str.contains("unspecified")]
    r["np"] = r.roi.str.replace(r"\((L|R)\)$", "", regex=True).replace({p: "MB" for p in PARTES_MB})
    r["syn"] = r.upstream + r.downstream
    r = r.merge(mac[["id", "community"]], left_on="bodyId", right_on="id")
    neuropilos = {c: (s / s.sum()).sort_values(ascending=False)
                  for c, s in r.groupby(["community", "np"]).syn.sum().groupby(level=0)}

    linhas = []
    for c in big_f:
        s = fem[fem.community == c]
        cls = s.cell_class.value_counts(normalize=False) / len(s)
        sup = s.super_class.value_counts() / len(s)
        lado = s.side.value_counts(normalize=True)
        if s.super_class.isin(VISUAIS).mean() > 0.5:
            nome_lado = {"right": "direito", "left": "esquerdo"}.get(lado.index[0], lado.index[0])
            comp = f"{pct(s.super_class.isin(VISUAIS).mean())} visuais · {pct(lado.iloc[0])} lado {nome_lado}"
        elif c == 2:
            comp = f"{pct(cls.get('Kenyon_Cell', 0))} Kenyon · {pct(cls.get('olfactory', 0))} olfativos"
        elif c == 6:
            comp = f"{pct(cls.get('CX', 0))} do complexo central"
        elif c == 5:
            comp = f"{pct(cls.get('mechanosensory', 0))} mecanossens. · {pct(cls.get('gustatory', 0))} gustat."
        else:
            comp = f"{pct(sup.get('central', 0))} centrais · {pct(sup.get('descending', 0) + sup.get('ascending', 0))} asc./desc."
        mcom = f2m.get(c)
        if mcom is not None:
            top = neuropilos[mcom].droplevel(0).head(3)
            npl = " · ".join(f"{k} {pct(v)}" for k, v in top.items())
        else:
            npl = ""
        d = destino.loc[c].sort_values(ascending=False)
        linhas.append({"community": c, "nome": NOMES.get(c, f"Comunidade {c}"),
                       "neuronios_femea": len(s), "comunidade_macho": mcom if mcom is not None else "",
                       "neuronios_macho": int((mac.community == mcom).sum()) if mcom is not None else 0,
                       "composicao_femea": comp, "neuropilos_macho": npl,
                       "destino_no_macho": int(m2f.get(d.index[0], -1)), "destino_no_macho_frac": round(d.iloc[0], 3)})
        print(f"F{c} {NOMES.get(c)}: {comp} | macho M{mcom}: {npl} | tipos no macho: "
              f"{pct(d.iloc[0])} em M{d.index[0]}")
    com = pd.DataFrame(linhas)
    com.to_csv(DADOS / "comunidades.csv", index=False)

    # ---------------------------------------------------------------- neurônios
    def salvar(df, nome, extra):
        out = df[["id", "super_class", "cell_class", "cell_type", "community", *extra, "x", "y", "z"]].copy()
        out[["x", "y", "z"]] = out[["x", "y", "z"]].round(2)
        out.to_csv(DADOS / nome, index=False, compression={"method": "gzip", "mtime": 0})
        print(f"{nome}: {len(out):,} neurônios, {out.x.notna().sum():,} com soma")

    salvar(fem, "femea_neuronios.csv.gz", [])
    salvar(mac, "macho_neuronios.csv.gz", ["dimorphism", "com_femea", "com_tipo_femea", "soma_no_cordao"])

    # ---------------------------------------------------------------- fiação × posição
    af = pd.read_csv(SAIDAS / "ami_scores.csv").rename(columns={"ito_lee_hemilineage": "hemilineage"})
    am = pd.read_csv(SAIDAS / "male_ami_scores.csv")
    for df, nome in [(af, "ami_femea.csv"), (am, "ami_macho.csv")]:
        df[["method", "param", "k", "cell_type", "hemilineage"]].round(4).to_csv(DADOS / nome, index=False)


if __name__ == "__main__":
    main()
