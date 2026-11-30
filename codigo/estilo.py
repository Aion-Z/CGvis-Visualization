"""Cores e tintas compartilhadas pelas visualizações (figura estática e 3D)."""

BG, INK, INK2, CONTEXT, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#dcdbd3", "#e1e0d9"

# Comunidades da fêmea (id da partição Leiden γ = 0,5), na ordem da legenda.
# Cores escolhidas para que comunidades que se tocam no cérebro fiquem distintas também para
# daltônicos (protanopia/deuteranopia simuladas). Os dois lobos ópticos (azul e violeta) são
# parecidos entre si, mas ficam em lados opostos e nunca se misturam.
CORES = {
    0: "#2a78d6",   # lobo óptico direito
    1: "#6250d6",   # lobo óptico esquerdo
    2: "#1baf7a",   # olfato e corpo cogumelar
    6: "#e87ba4",   # complexo central
    3: "#eda100",   # cérebro ventral
    4: "#008300",   # protocérebro ventrolateral
    5: "#e34948",   # mecanossensorial
}
CINZA = "#b8b7ae"   # comunidades pequenas (< 1% dos neurônios)

# painel "fiação × posição": cores fora da paleta das comunidades, para não sugerir relação com elas
FIACAO, POSICAO = "#0b0b0b", "#eb6834"
