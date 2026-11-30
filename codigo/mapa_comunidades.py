"""Mapa das comunidades do conectoma da mosca-da-fruta (fêmea × macho) e comparação fiação × posição.

Entrada (pasta ../dados, gerada por codigo/preparar_dados.py):
  femea_neuronios.csv.gz, macho_neuronios.csv.gz   um neurônio por linha, com comunidade (Leiden γ = 0,5)
                                                   e posição do corpo celular (µm, vista frontal)
  comunidades.csv                                  nome e composição de cada comunidade
  ami_femea.csv, ami_macho.csv                     concordância (AMI) de partições com rótulos anatômicos

Saída: ../mapa_comunidades.png

Uso:  python codigo/mapa_comunidades.py      (precisa de pandas, numpy e matplotlib)
"""
import sys
import textwrap
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parent.parent
DADOS = ROOT / "dados"
sys.path.insert(0, str(ROOT / "codigo"))
from estilo import BG, INK, INK2, CONTEXT, GRID, CORES, CINZA, FIACAO, POSICAO  # noqa: E402

# usa só as fontes instaladas (evita avisos "findfont" quando a Inter não existe)
_instaladas = {f.name for f in font_manager.fontManager.ttflist}
FONTES = [f for f in ("Inter", "Segoe UI", "DejaVu Sans") if f in _instaladas] or ["sans-serif"]
plt.rcParams.update({"font.family": FONTES, "font.size": 11,
                     "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})

Y_CORTE = -440     # macho: abaixo disso estão corpos celulares no cordão ventral, fora do cérebro

# ---------------------------------------------------------------- dados
com = pd.read_csv(DADOS / "comunidades.csv").set_index("community")
NOMES = com.nome.to_dict()
ORDEM = list(CORES)                                   # ordem da legenda e das colunas

fem = pd.read_csv(DADOS / "femea_neuronios.csv.gz")
mac = pd.read_csv(DADOS / "macho_neuronios.csv.gz")
fem["com"] = fem.community.where(fem.community.isin(ORDEM), -1)
mac["com"] = mac.com_femea                            # cor do macho = comunidade da fêmea correspondente

# só neurônios com corpo celular dentro do volume; no macho, também se cortam os do cordão ventral
f_sem_soma, m_sem_soma = int(fem.x.isna().sum()), int(mac.x.isna().sum())
fem = fem.dropna(subset=["x", "y"])
mac = mac.dropna(subset=["x", "y"])
m_vnc = int((mac.y < Y_CORTE).sum())
mac = mac[mac.y >= Y_CORTE]

# mesma escala (µm) e mesmo enquadramento para os dois cérebros, cada um centrado
for d in (fem, mac):
    d["x"] = d.x - d.x.median()
    d["y"] = d.y - d.y.median()
XLIM = (-430, 430)
YLIM = (min(fem.y.min(), mac.y.min()) - 10, max(fem.y.max(), mac.y.max()) + 10)

rng = np.random.default_rng(0)
fem = fem.iloc[rng.permutation(len(fem))]             # ordem aleatória: nenhuma cor fica sempre por cima
mac = mac.iloc[rng.permutation(len(mac))]

# comunidade mecanossensorial da fêmea: para onde vão os mesmos tipos celulares no macho
MECANO = 5
dest = com.loc[MECANO]
mac_mecano = mac.com_tipo_femea == MECANO


def cor(c):
    return CORES.get(c, CINZA)


def pt(n):
    """Número com separador de milhar brasileiro."""
    return f"{n:,}".replace(",", ".")


def cerebro(ax, d, destaque=None, sel=None, s=0.35, alpha=0.55):
    """Sem destaque: todas as cores. Com destaque: só os neurônios `sel` (ou da comunidade) coloridos."""
    if destaque is None:
        ax.scatter(d.x, d.y, c=[cor(c) for c in d.com], s=s, alpha=alpha, lw=0, rasterized=True)
    else:
        sel = (d.com == destaque).to_numpy() if sel is None else np.asarray(sel)
        ax.scatter(d.x[~sel], d.y[~sel], c=CONTEXT, s=s, alpha=0.5, lw=0, rasterized=True)
        ax.scatter(d.x[sel], d.y[sel], c=cor(destaque), s=s * 1.6, alpha=0.8, lw=0, rasterized=True)
    ax.set_xlim(XLIM); ax.set_ylim(YLIM); ax.set_aspect("equal"); ax.axis("off")


def texto_largo(fig, x, y, partes, **kw):
    """Escreve pedaços de texto lado a lado (cada um com seu estilo) e devolve o x final."""
    r = fig.canvas.get_renderer()
    for txt, estilo in partes:
        t = fig.text(x, y, txt, **{**kw, **estilo})
        x = t.get_window_extent(r).transformed(fig.transFigure.inverted()).x1
    return x


# ---------------------------------------------------------------- figura
fig = plt.figure(figsize=(16, 14.2))
gs = fig.add_gridspec(3, 7, height_ratios=[2.9, 1, 1], hspace=0.36, wspace=0.04,
                      left=0.07, right=0.99, top=0.885, bottom=0.375)
gs_ami = fig.add_gridspec(1, 4, wspace=0.12, left=0.07, right=0.94, top=0.262, bottom=0.122)

fig.text(0.07, 0.962, "Comunidades da rede de neurônios, desenhadas na posição real de cada neurônio",
         fontsize=19, fontweight="bold", color=INK)
fig.text(0.07, 0.938, "Cérebro da mosca-da-fruta visto de frente · cada ponto é o corpo celular de um neurônio · "
         "cada cor é um grupo encontrado só pelas conexões (Leiden), sem usar a posição",
         fontsize=12, color=INK2)

# linha 1: visão geral
for j, (d, titulo) in enumerate([(fem, "Fêmea · FlyWire v783"), (mac, "Macho · MaleCNS v1.0")]):
    ax = fig.add_subplot(gs[0, j * 3 + (1 if j else 0): j * 3 + 3 + (1 if j else 0)])
    cerebro(ax, d)
    ax.set_title(f"{titulo}  ({pt(len(d))} neurônios)", fontsize=14, fontweight="bold", color=INK, pad=4)
    ax.text(XLIM[0] + 5, YLIM[1] - 6, "← direita da mosca", fontsize=9, color=INK2, va="top", ha="left")
    ax.text(XLIM[1] - 5, YLIM[1] - 6, "esquerda da mosca →", fontsize=9, color=INK2, va="top", ha="right")
    ax.plot([XLIM[1] - 110, XLIM[1] - 10], [YLIM[0] + 8] * 2, color=INK2, lw=2)
    ax.text(XLIM[1] - 60, YLIM[0] + 20, "100 µm", fontsize=9, color=INK2, ha="center")

# legenda central
axl = fig.add_subplot(gs[0, 3]); axl.axis("off"); axl.set_xlim(0, 1); axl.set_ylim(0, 1)
axl.text(0.0, 0.99, "Comunidade", fontsize=11, fontweight="bold", color=INK)
axl.text(0.0, 0.94, "neurônios: fêmea | macho", fontsize=9, color=INK2)
nf, nm = fem.com.value_counts(), mac.com.value_counts()
for i, c in enumerate(ORDEM):
    y = 0.84 - i * 0.11
    axl.add_patch(Rectangle((0.0, y - 0.025), 0.07, 0.05, color=cor(c), transform=axl.transAxes))
    axl.text(0.1, y + 0.012, NOMES[c], fontsize=10.5, color=INK, va="center")
    axl.text(0.1, y - 0.03, f"{pt(nf.get(c, 0))} | {pt(nm[c]) if c in nm else '—'}", fontsize=9,
             color=INK2, va="center")
axl.add_patch(Rectangle((0.0, 0.84 - 7 * 0.11 - 0.025), 0.07, 0.05, color=CINZA, transform=axl.transAxes))
axl.text(0.1, 0.84 - 7 * 0.11, "comunidades pequenas", fontsize=10, color=INK2, va="center")

# linhas 2 e 3: uma comunidade por coluna
y_cab = gs[1, 0].get_position(fig).y1 + 0.038
texto_largo(fig, 0.07, y_cab, [
    ("Cada comunidade separada", {"fontsize": 12, "fontweight": "bold", "color": INK}),
    ("   ·   embaixo de cada cérebro, o que justifica o nome: na fêmea, a classe dos neurônios (anotação do "
     "FlyWire); no macho, as regiões onde estão as sinapses (neurópilos)", {"fontsize": 10, "color": INK2})],
    va="baseline")

for j, c in enumerate(ORDEM):
    for i, d in enumerate([fem, mac]):
        ax = fig.add_subplot(gs[1 + i, j])
        if i == 1 and c == MECANO:
            cerebro(ax, d, destaque=c, sel=mac_mecano.loc[d.index], s=0.12)
            legenda = (f"mesmos tipos no macho:\n{dest.destino_no_macho_frac:.0%} em "
                       f"{NOMES[int(dest.destino_no_macho)]}")
        else:
            cerebro(ax, d, destaque=c, s=0.12)
            legenda = com.loc[c, "composicao_femea"] if i == 0 else com.loc[c, "neuropilos_macho"]
        ax.text(0.5, -0.04, legenda, ha="center", va="top", fontsize=9, color=INK2, transform=ax.transAxes,
                linespacing=1.3)
        if i == 0:
            nome = "\n".join(textwrap.wrap(NOMES[c], 22))
            t = ax.text(0.55, 1.06, nome, ha="center", va="bottom", fontsize=10.5, fontweight="bold",
                        color=INK, transform=ax.transAxes, linespacing=1.1)
            bb = t.get_window_extent(fig.canvas.get_renderer()).transformed(ax.transAxes.inverted())
            ax.plot([bb.x0 - 0.05], [bb.y1 - 0.06], marker="s", ms=8, color=cor(c), lw=0,
                    transform=ax.transAxes, clip_on=False)
    if j == 0:
        for i, lab in enumerate(["Fêmea", "Macho"]):
            p = gs[1 + i, 0].get_position(fig)
            fig.text(0.062, p.y0 + 0.5 * p.height, lab, rotation=90, ha="right", va="center",
                     fontsize=12, fontweight="bold", color=INK)

# ---------------------------------------------------------------- fiação × posição
texto_largo(fig, 0.07, 0.31, [
    ("A fiação não é só proximidade", {"fontsize": 12, "fontweight": "bold", "color": INK}),
    ("   ·   agrupar os neurônios pelas conexões (comunidades) ou pela posição no cérebro (k-means com o mesmo "
     "nº de grupos): qual recupera melhor cada rótulo?", {"fontsize": 10, "color": INK2})], va="baseline")
fig.text(0.07, 0.29, "AMI = concordância (0 = igual ao acaso, 1 = perfeita) · área cinza: a fiação ganha · "
         "área laranja: a posição ganha · hemilinhagem = linhagem de células-tronco de onde o neurônio nasceu",
         fontsize=10, color=INK2, va="baseline")

ami = {"Fêmea": pd.read_csv(DADOS / "ami_femea.csv"), "Macho": pd.read_csv(DADOS / "ami_macho.csv")}
ROTULOS = [("cell_type", "Tipo celular"), ("hemilineage", "Hemilinhagem (origem no desenvolvimento)")]
eixos = []
for j, ((rot, rot_nome), sexo) in enumerate([(r, s) for r in ROTULOS for s in ami]):
    ax = fig.add_subplot(gs_ami[0, j], sharey=eixos[0] if eixos else None)
    eixos.append(ax)
    a = ami[sexo]
    fia = a[a.method != "Spatial k-means"].sort_values("k").drop_duplicates("k")
    pos = a[a.method == "Spatial k-means"].set_index("k").reindex(fia.k)[rot].to_numpy()
    k, v = fia.k.to_numpy(), fia[rot].to_numpy()
    ax.fill_between(k, v, pos, where=v >= pos, interpolate=True, color=FIACAO, alpha=0.08, lw=0)
    ax.fill_between(k, v, pos, where=v < pos, interpolate=True, color=POSICAO, alpha=0.16, lw=0)
    ax.plot(k, pos, color=POSICAO, lw=2, marker="s", ms=5, mec=BG, mew=1)
    ax.plot(k, v, color=FIACAO, lw=2, marker="o", ms=5, mec=BG, mew=1)
    acima = v[-1] >= pos[-1]
    ax.annotate("fiação", (k[-1], v[-1]), xytext=(6, 6 if acima else -6), textcoords="offset points",
                va="center", fontsize=9.5, color=INK, fontweight="bold")
    ax.annotate("posição", (k[-1], pos[-1]), xytext=(6, -6 if acima else 6), textcoords="offset points",
                va="center", fontsize=9.5, color=INK, fontweight="bold")
    ax.set_xscale("log"); ax.set_xlim(2.5, 1500)
    ax.set_xticks([3, 10, 30, 100, 300]); ax.set_xticklabels(["3", "10", "30", "100", "300"])
    ax.set_ylim(0, 0.62); ax.set_yticks([0, 0.2, 0.4, 0.6])
    ax.set_title(f"{rot_nome.split(' (')[0]} · {sexo}", fontsize=11, fontweight="bold", color=INK, pad=6,
                 loc="left")
    ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#c3c2b7")
    ax.tick_params(colors=INK2, labelsize=9)
    ax.set_xlabel("número de grupos (escala log)", fontsize=9.5, color=INK2)
    if j == 0:
        ax.set_ylabel("concordância (AMI)", fontsize=9.5, color=INK2)
    else:
        plt.setp(ax.get_yticklabels(), visible=False)

nota = (f"Neurônios sem corpo celular dentro do volume (sobretudo sensoriais, cujo corpo fica na antena, no olho etc.) "
        f"não aparecem: {pt(f_sem_soma)} na fêmea e {pt(m_sem_soma)} no macho; no macho também ficam de fora "
        f"{pt(m_vnc)} neurônios com corpo no cordão ventral (abaixo do cérebro). Cores do macho = comunidade da fêmea "
        "à qual cada comunidade do macho corresponde (pelo tipo celular dos neurônios). As coordenadas dos dois "
        "conjuntos de dados não foram alinhadas a um mesmo modelo de cérebro, por isso a forma dos dois cérebros não "
        "é diretamente comparável (a fêmea aparece mais achatada). Painéis de baixo: posição = um ponto do neurônio "
        "na fêmea e o corpo celular no macho; parte dos tipos celulares foi definida usando a própria conectividade, "
        "a hemilinhagem não.")
fig.text(0.07, 0.012, "\n".join(textwrap.wrap(nota, 215)), fontsize=9, color=INK2, va="bottom", linespacing=1.5)

out = ROOT / "mapa_comunidades.png"
fig.savefig(out, dpi=170)
print(f"salvo em {out}")
