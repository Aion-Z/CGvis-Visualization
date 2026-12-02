"""Versão 3D interativa do mapa de comunidades (fêmea e macho lado a lado), em HTML.

Entrada: ../dados (gerada por codigo/preparar_dados.py)
Saída:   ../visualizacao_3d.html   (arquivo completo, abre no navegador sem internet)

Uso:  python codigo/visualizacao_3d.py      (precisa de pandas, numpy e plotly)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parent.parent
DADOS = ROOT / "dados"
sys.path.insert(0, str(ROOT / "codigo"))
from estilo import BG, INK, INK2, CORES, CINZA  # noqa: E402

MECANO = 5
FONTE = "Segoe UI, Inter, system-ui, -apple-system, sans-serif"

com = pd.read_csv(DADOS / "comunidades.csv").set_index("community")
NOMES = com.nome.to_dict()
ORDEM = list(CORES)


def carregar(nome):
    d = pd.read_csv(DADOS / f"{nome}_neuronios.csv.gz").dropna(subset=["x", "y", "z"])
    if nome == "macho":
        d["com"] = d.com_femea
    else:
        d["com"] = d.community.where(d.community.isin(ORDEM), -1)
    for c in ("x", "y", "z"):
        d[c] = d[c] - d[c].median()
    d["tipo"] = d.cell_type.fillna("sem tipo anotado").astype(str)
    return d


fem, mac = carregar("femea"), carregar("macho")

# eixos do gráfico: X = esquerda/direita (direita da mosca à esquerda de quem olha de frente),
# Y = profundidade (z dos dados; cresce para trás: o lobo antenal tem z menor que as células de Kenyon),
# Z = dorsal para cima (y dos dados)
faixa = {e: (min(fem[c].min(), mac[c].min()), max(fem[c].max(), mac[c].max())) for e, c in
         [("x", "x"), ("y", "z"), ("z", "y")]}
tam = {e: hi - lo for e, (lo, hi) in faixa.items()}
proporcao = {e: v / max(tam.values()) for e, v in tam.items()}

fig = make_subplots(rows=1, cols=2, specs=[[{"type": "scene"}, {"type": "scene"}]], horizontal_spacing=0.0,
                    subplot_titles=[f"Fêmea · FlyWire v783 ({len(fem):,} neurônios)".replace(",", "."),
                                    f"Macho · MaleCNS v1.0 ({len(mac):,} neurônios)".replace(",", ".")])


def pontos(d, sel, nome, cor_, grupo, legenda, col, tamanho=1.5, opacidade=0.5, visivel=True):
    s = d[sel]
    fig.add_trace(go.Scatter3d(
        x=s.x.to_numpy(np.float32), y=s.z.to_numpy(np.float32), z=s.y.to_numpy(np.float32),
        mode="markers", marker=dict(size=tamanho, color=cor_, opacity=opacidade, line=dict(width=0)),
        name=nome, legendgroup=grupo, showlegend=legenda, visible=visivel,
        text=s.tipo, hovertemplate="tipo: %{text}<extra>" + nome + "</extra>"), row=1, col=col)


for col, d in [(1, fem), (2, mac)]:
    for c in ORDEM + [-1]:
        sel = (d.com == c).to_numpy()
        if not sel.any():
            continue
        nome = NOMES[c] if c in NOMES else "comunidades pequenas"
        pontos(d, sel, nome, CORES.get(c, CINZA), str(c), legenda=(col == 1 or c not in fem.com.values), col=col)
# macho: neurônios com os mesmos tipos da comunidade mecanossensorial da fêmea (desligado no início)
pontos(mac, (mac.com_tipo_femea == MECANO).to_numpy(), "Macho: tipos mecanossensoriais da fêmea",
       CORES[MECANO], "mecano_macho", legenda=True, col=2, tamanho=2.4, opacidade=0.9, visivel="legendonly")

eixo = dict(visible=False, showbackground=False)
camera = dict(eye=dict(x=0, y=-1.25, z=0.1), up=dict(x=0, y=0, z=1), center=dict(x=0, y=0, z=0))
for cena in ("scene", "scene2"):
    fig.update_layout({cena: dict(
        xaxis=dict(eixo, range=faixa["x"]), yaxis=dict(eixo, range=faixa["y"]), zaxis=dict(eixo, range=faixa["z"]),
        aspectmode="manual", aspectratio=proporcao, camera=camera, bgcolor=BG, dragmode="turntable")})

fig.update_annotations(font=dict(size=16, color=INK, family=FONTE), y=1.0)
fig.update_layout(
    paper_bgcolor=BG, plot_bgcolor=BG, font=dict(family=FONTE, color=INK),
    margin=dict(l=10, r=10, t=45, b=165),
    legend=dict(title=dict(text="<b>Comunidade</b> (clique para ligar/desligar,<br>duplo clique para isolar)",
                           font=dict(size=12)),
                itemsizing="constant", font=dict(size=13), bgcolor="rgba(252,252,251,0.85)",
                x=0.5, xanchor="center", y=-0.06, yanchor="top", orientation="h"),
    hoverlabel=dict(font=dict(family=FONTE, size=13), bgcolor="white"),
)

# gira as duas cenas juntas
SINCRONIA = """
var gd = document.getElementById('{plot_id}');
var ocupado = false;
gd.on('plotly_relayout', function (e) {
  if (ocupado) return;
  var origem = e['scene.camera'] ? 'scene' : (e['scene2.camera'] ? 'scene2' : null);
  if (!origem) return;
  var destino = origem === 'scene' ? 'scene2' : 'scene';
  var upd = {}; upd[destino + '.camera'] = e[origem + '.camera'];
  ocupado = true;
  Plotly.relayout(gd, upd).then(function () { ocupado = false; }, function () { ocupado = false; });
});
"""

out = ROOT / "visualizacao_3d.html"
grafico = fig.to_html(include_plotlyjs=True, full_html=False, post_script=SINCRONIA,
                     div_id="comunidades-3d", default_width="100%", default_height="78vh",
                     config={"displaylogo": False, "responsive": True,
                             "modeBarButtonsToRemove": ["resetCameraLastSave3d"]})
pagina = """<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Comunidades da mosca-da-fruta · visualização 3D</title>
  <style>
    body { margin: 0; padding: 24px; background: #fcfcfb; color: #0b0b0b;
           font-family: "Segoe UI", system-ui, sans-serif; }
    main { max-width: 1600px; margin: 0 auto; }
    h1 { margin: 0 0 12px; font-size: clamp(20px, 2.2vw, 30px); line-height: 1.25; }
    p { color: #52514e; line-height: 1.5; margin: 8px 0; }
    #comunidades-3d { min-height: 640px; }
    footer { border-top: 1px solid #e1e0d9; padding-top: 10px; font-size: 14px; }
    @media (max-width: 600px) { body { padding: 12px; } }
  </style>
</head>
<body>
<main>
  <h1>Comunidades da rede de neurônios da mosca-da-fruta, em 3D</h1>
  <p>Cada ponto é o corpo celular de um neurônio. Cada cor é um grupo encontrado só pelas
     conexões (Leiden), sem usar a posição. Cores do macho = comunidade correspondente na fêmea.</p>
  <p>Arraste para girar os dois cérebros juntos; role para aproximar. Passe o mouse em um ponto
     para ver o tipo celular. Na legenda, clique para ligar/desligar ou dê dois cliques para isolar.</p>
  <noscript>Ative JavaScript no navegador para usar a visualização interativa.</noscript>
  <!-- GRAFICO -->
  <footer>
    <p>Neurônios sem corpo celular dentro do cérebro não aparecem. As coordenadas dos dois
       conjuntos não foram alinhadas ao mesmo modelo de cérebro: as formas não são diretamente
       comparáveis. A camada mecanossensorial do macho destaca os mesmos tipos celulares da
       comunidade da fêmea; ela começa desligada.</p>
    <p>Arquivo completo: os dados e o Plotly estão incluídos; não é necessária conexão com a internet.</p>
  </footer>
</main>
</body>
</html>
"""
out.write_text(pagina.replace("<!-- GRAFICO -->", grafico), encoding="utf-8")
print(f"salvo em {out} ({out.stat().st_size / 1e6:.1f} MB)")
