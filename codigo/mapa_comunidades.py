"""Mapa das comunidades do conectoma da mosca-da-fruta (fêmea × macho).

Entrada (pasta ../dados):
  femea_neuronios.csv.gz, macho_neuronios.csv.gz
      um neurônio por linha: id, super_class, community (comunidade Leiden, resolução 0,5),
      x, y (posição do corpo celular em µm, vista frontal; direita da mosca à esquerda do leitor)
  comunidades.csv
      tamanho de cada comunidade e, no macho, a comunidade da fêmea correspondente

Saída: ../mapa_comunidades.png

Uso:  python codigo/mapa_comunidades.py      (precisa de pandas, numpy, scipy e matplotlib)
"""
import textwrap
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Rectangle
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parent.parent
DADOS = ROOT / "dados"

# ---------------------------------------------------------------- estilo
BG, INK, INK2, CONTEXT = "#fcfcfb", "#0b0b0b", "#52514e", "#dcdbd3"
# usa só as fontes instaladas (evita dezenas de avisos "findfont" quando a Inter não existe)
_instaladas = {f.name for f in font_manager.fontManager.ttflist}
FONTES = [f for f in ("Inter", "Segoe UI", "DejaVu Sans") if f in _instaladas] or ["sans-serif"]
plt.rcParams.update({"font.family": FONTES, "font.size": 11,
                     "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})

# comunidades da fêmea (0–6), na ordem em que aparecem na legenda.
# Cores escolhidas para que comunidades que se tocam no cérebro fiquem distintas também para
# daltônicos (protanopia/deuteranopia simuladas). Os dois lobos ópticos (azul e violeta) são
# parecidos entre si, mas ficam em lados opostos e nunca se misturam.
COMUNIDADES = {
    0: ("Lobo óptico direito", "#2a78d6"),
    1: ("Lobo óptico esquerdo", "#6250d6"),
    2: ("Corpo cogumelar", "#1baf7a"),
    6: ("Complexo central", "#e87ba4"),
    3: ("Cérebro central 1", "#eda100"),
    4: ("Cérebro central 2", "#008300"),
    5: ("Mecanossensorial", "#e34948"),
}
CINZA = "#b8b7ae"            # comunidades pequenas (< 1% dos neurônios)
Y_CORTE = -440               # macho: abaixo disso estão corpos celulares no cordão ventral, fora do cérebro
K_VIZINHOS = 10              # vizinhos mais próximos (na imagem) usados na medida de concentração espacial

# ---------------------------------------------------------------- dados
leg = pd.read_csv(DADOS / "comunidades.csv")
m2f = (leg[leg.sex == "male"].set_index("community")["matches female"].dropna().astype(int).to_dict())

fem = pd.read_csv(DADOS / "femea_neuronios.csv.gz")
mac = pd.read_csv(DADOS / "macho_neuronios.csv.gz")
fem["com"] = fem.community.where(fem.community.isin(COMUNIDADES.keys()), -1)
mac["com"] = mac.community.map(m2f).fillna(-1).astype(int)          # comunidade da fêmea correspondente

# macho: neurônios sem posição medida receberam a posição média do seu neurópilo (várias linhas com o mesmo
# x, y); eles são omitidos. Também se cortam os ~1.200 neurônios ascendentes com corpo no cordão ventral.
sem_pos = mac.duplicated(["x", "y"], keep=False)
n_sem_pos, n_vnc = int(sem_pos.sum()), int(((~sem_pos) & (mac.y < Y_CORTE)).sum())
mac = mac[~sem_pos & (mac.y >= Y_CORTE)]

# mesma escala (µm) e mesmo enquadramento para os dois cérebros, cada um centrado em x
for d in (fem, mac):
    d["x"] = d.x - d.x.median()
    d["y"] = d.y - d.y.median()
XLIM = (-430, 430)
YLIM = (min(fem.y.min(), mac.y.min()) - 10, max(fem.y.max(), mac.y.max()) + 10)


def vizinhos_iguais(d):
    """Para cada comunidade: % dos K vizinhos mais próximos (na imagem) de cada neurônio que estão na
    mesma comunidade, e o % esperado ao acaso (a fração de neurônios do cérebro naquela comunidade).
    Como as comunidades vêm só das conexões, um valor muito acima do acaso mostra que elas também
    são agrupadas no espaço."""
    xy, com = d[["x", "y"]].to_numpy(), d.com.to_numpy()
    _, idx = cKDTree(xy).query(xy, k=K_VIZINHOS + 1)            # o 1º vizinho é o próprio neurônio
    iguais = (com[idx[:, 1:]] == com[:, None]).mean(axis=1)
    return {c: (iguais[com == c].mean(), (com == c).mean()) for c in np.unique(com)}


viz = {"fem": vizinhos_iguais(fem), "mac": vizinhos_iguais(mac)}

rng = np.random.default_rng(0)
fem = fem.iloc[rng.permutation(len(fem))]          # ordem aleatória: nenhuma cor fica sempre por cima
mac = mac.iloc[rng.permutation(len(mac))]


def cor(c):
    return COMUNIDADES[c][1] if c in COMUNIDADES else CINZA


def pt(n):
    """Número com separador de milhar brasileiro."""
    return f"{n:,}".replace(",", ".")


def cerebro(ax, d, destaque=None, s=0.35, alpha=0.55):
    """Desenha um cérebro. Sem destaque: todas as cores. Com destaque: só aquela comunidade colorida."""
    if destaque is None:
        ax.scatter(d.x, d.y, c=[cor(c) for c in d.com], s=s, alpha=alpha, lw=0, rasterized=True)
    else:
        sel = (d.com == destaque).values
        ax.scatter(d.x[~sel], d.y[~sel], c=CONTEXT, s=s, alpha=0.5, lw=0, rasterized=True)
        ax.scatter(d.x[sel], d.y[sel], c=cor(destaque), s=s * 1.6, alpha=0.8, lw=0, rasterized=True)
    ax.set_xlim(XLIM); ax.set_ylim(YLIM); ax.set_aspect("equal"); ax.axis("off")


# ---------------------------------------------------------------- figura
fig = plt.figure(figsize=(16, 10.4))
gs = GridSpec(3, 7, figure=fig, height_ratios=[2.9, 1, 1], hspace=0.2, wspace=0.04,
              left=0.07, right=0.99, top=0.88, bottom=0.115)

# título
fig.text(0.07, 0.958, "Comunidades da rede de neurônios, desenhadas na posição real de cada neurônio",
         fontsize=19, fontweight="bold", color=INK)
fig.text(0.07, 0.925, "Cérebro da mosca-da-fruta visto de frente · cada ponto é um neurônio · "
         "cada cor é um grupo encontrado só pelas conexões (Leiden), sem usar a posição",
         fontsize=12, color=INK2)

# linha 1: visão geral
for j, (d, titulo, n) in enumerate([(fem, "Fêmea · FlyWire v783", len(fem)), (mac, "Macho · MaleCNS v1.0", len(mac))]):
    ax = fig.add_subplot(gs[0, j * 3 + (1 if j else 0): j * 3 + 3 + (1 if j else 0)])
    cerebro(ax, d)
    ax.set_title(f"{titulo}  ({pt(n)} neurônios)", fontsize=14, fontweight="bold", color=INK, pad=4)
    # orientação: um rótulo em cada lado (a imagem é vista de frente, então a direita da mosca fica à esquerda)
    ax.text(XLIM[0] + 5, YLIM[1] - 6, "← direita da mosca", fontsize=9, color=INK2, va="top", ha="left")
    ax.text(XLIM[1] - 5, YLIM[1] - 6, "esquerda da mosca →", fontsize=9, color=INK2, va="top", ha="right")
    ax.plot([XLIM[1] - 110, XLIM[1] - 10], [YLIM[0] + 8] * 2, color=INK2, lw=2)
    ax.text(XLIM[1] - 60, YLIM[0] + 20, "100 µm", fontsize=9, color=INK2, ha="center")

# legenda central (entre os dois cérebros)
axl = fig.add_subplot(gs[0, 3]); axl.axis("off"); axl.set_xlim(0, 1); axl.set_ylim(0, 1)
axl.text(0.0, 0.99, "Comunidade", fontsize=11, fontweight="bold", color=INK)
axl.text(0.0, 0.94, "neurônios: fêmea | macho", fontsize=9, color=INK2)
nf = fem.com.value_counts(); nm = mac.com.value_counts()
for i, (c, (nome, col)) in enumerate(COMUNIDADES.items()):
    y = 0.84 - i * 0.11
    axl.add_patch(Rectangle((0.0, y - 0.025), 0.07, 0.05, color=col, transform=axl.transAxes))
    axl.text(0.1, y + 0.012, nome, fontsize=10.5, color=INK, va="center")
    m = pt(nm[c]) if c in nm else "—"
    axl.text(0.1, y - 0.03, f"{pt(nf.get(c, 0))} | {m}", fontsize=9, color=INK2, va="center")
axl.add_patch(Rectangle((0.0, 0.84 - 7 * 0.11 - 0.025), 0.07, 0.05, color=CINZA, transform=axl.transAxes))
axl.text(0.1, 0.84 - 7 * 0.11, "comunidades pequenas", fontsize=10, color=INK2, va="center")

# cabeçalho das linhas 2 e 3
y_cab = gs[1, 0].get_position(fig).y1 + 0.043
cab = fig.text(0.07, y_cab, "Cada comunidade separada", fontsize=12, fontweight="bold", color=INK, va="baseline")
x_cab = cab.get_window_extent(fig.canvas.get_renderer()).transformed(fig.transFigure.inverted()).x1 + 0.008
fig.text(x_cab, y_cab,
         f"·  embaixo de cada cérebro: dos {K_VIZINHOS} neurônios mais próximos de cada neurônio, quantos % são da "
         "mesma comunidade (acaso = % esperado se a posição não tivesse relação com a comunidade)",
         fontsize=10, color=INK2, va="baseline")

# linhas 2 e 3: uma comunidade por coluna
for j, (c, (nome, col)) in enumerate(COMUNIDADES.items()):
    for i, (d, chave) in enumerate([(fem, "fem"), (mac, "mac")]):
        ax = fig.add_subplot(gs[1 + i, j])
        if i == 1 and c not in set(mac.com):
            ax.axis("off")
            ax.text(0.5, 0.5, "sem comunidade\ncorrespondente\nno macho", ha="center", va="center",
                    fontsize=9, color=INK2, transform=ax.transAxes)
            continue
        cerebro(ax, d, destaque=c, s=0.12)
        iguais, acaso = viz[chave][c]
        ax.text(0.5, -0.03, f"vizinhos {iguais:.0%} · acaso {acaso:.0%}",
                ha="center", va="top", fontsize=9, color=INK2, transform=ax.transAxes)
        if i == 0:
            # nome em tinta escura (legível) com o quadrado da cor ao lado
            ax.text(0.5, 1.07, nome, ha="center", va="bottom", fontsize=10.5, fontweight="bold",
                    color=INK, transform=ax.transAxes)
            t = ax.texts[-1]
            fig.canvas.draw_idle()
            bb = t.get_window_extent(fig.canvas.get_renderer()).transformed(ax.transAxes.inverted())
            ax.plot([bb.x0 - 0.05], [(bb.y0 + bb.y1) / 2], marker="s", ms=8, color=col, lw=0,
                    transform=ax.transAxes, clip_on=False)
    if j == 0:
        for i, lab in enumerate(["Fêmea", "Macho"]):
            fig.text(0.062, gs[1 + i, 0].get_position(fig).y0 + 0.5 * gs[1 + i, 0].get_position(fig).height,
                     lab, rotation=90, ha="right", va="center", fontsize=12, fontweight="bold", color=INK)

nota = (f"Macho: {pt(n_sem_pos)} neurônios sem posição medida e {pt(n_vnc)} neurônios com corpo celular no cordão "
        "ventral (abaixo do cérebro) não aparecem. Cores do macho = comunidade da fêmea à qual cada comunidade do "
        "macho corresponde (pelo tipo celular dos neurônios). As coordenadas dos dois conjuntos de dados não foram "
        "alinhadas a um mesmo modelo de cérebro, por isso a forma dos dois cérebros não é diretamente comparável "
        "(a fêmea aparece mais achatada). Vizinhos medidos na imagem (2D), não em 3D.")
fig.text(0.07, 0.022, "\n".join(textwrap.wrap(nota, 205)), fontsize=9, color=INK2, va="bottom", linespacing=1.5)

out = ROOT / "mapa_comunidades.png"
fig.savefig(out, dpi=170)
print(f"salvo em {out}")
