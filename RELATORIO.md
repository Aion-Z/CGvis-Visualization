# Relatório

> [!CAUTION]
>
> - Você <ins>**não**</ins> **pode utilizar ferramentas de IA para escrever este relatório**.

## Identificação

- **Nome**: <mark>`Alisson Oliveira de Siqueira`</mark>
- **Cartão UFRGS:** <mark>`577351`</mark>

## Dados utilizados

> [!IMPORTANT]
>
> - Os dados utilizados devem ser informados como **links** para as fontes originais.
> - Se houver mais de um conjunto de dados, liste todos separadamente.
> - Para cada conjunto de dados, inclua também uma **descrição curta** explicando os dados.

1. **Dataset 1**: <mark>[neuPrint – MaleCNS v1.0 (`male-cns:v1.0`)](https://neuprint.janelia.org)</mark>
    * **Descrição curta**: <mark>`Conectoma da Mosca-da-Fruta (Drosófila) macho. Cada nodo representa um neurônio, e cada aresta representa uma conexão dirigida entre dois neurônios, com peso correspondente ao número de sinapses entre eles.`</mark>
2. **Dataset 2**: <mark>[FlyWire v783 – conexões (Shiu et al. 2024)](https://github.com/philshiu/Drosophila_brain_model) e [FlyWire v783 – anotações e posições dos neurônios (Schlegel et al. 2024)](https://github.com/flyconnectome/flywire_annotations)</mark>
    * **Descrição curta**: <mark>`Conectoma da Mosca-da-Fruta fêmea. Cada nodo representa um neurônio, e cada aresta representa uma conexão dirigida entre dois neurônios, com peso correspondente ao número de sinapses entre eles.`</mark>

## Código-fonte da visualização

> [!IMPORTANT]
>
> - Indique abaixo onde está, dentro deste repositório, o código-fonte usado para gerar a visualização.

- **Arquivo principal**: <mark>[`codigo/mapa_comunidades.py`](codigo/mapa_comunidades.py)</mark>
- **Arquivos complementares (se houver)**: <mark>[`codigo/visualizacao_3d.py`](codigo/visualizacao_3d.py), [`codigo/estilo.py`](codigo/estilo.py), [`dados/femea_neuronios.csv.gz`](dados/femea_neuronios.csv.gz), [`dados/macho_neuronios.csv.gz`](dados/macho_neuronios.csv.gz), [`dados/comunidades.csv`](dados/comunidades.csv), [`dados/ami_femea.csv`](dados/ami_femea.csv), [`dados/ami_macho.csv`](dados/ami_macho.csv)</mark>

## Imagem da visualização gerada

> [!IMPORTANT]
>
> - Insira aqui uma imagem da visualização criada por você. Troque `imagem-da-visualizacao.png` pelo caminho correto do arquivo no repositório. 
> - Se você criou alguma visualização interativa, então descreva aqui como acessá-la. Por exemplo, se for uma página HTML, coloque o link, ou se for uma visualização 3D, descreva como compilar e executar o código. 

<mark>Imagem estática gerada por `python codigo/mapa_comunidades.py` (requer pandas, numpy e matplotlib).</mark>

![Visualização resultante](mapa_comunidades.png)

Visualização interativa: [`visualizacao_3d.html`](visualizacao_3d.html). No GitHub, abra o link e use **Download raw file** para baixar o HTML; depois, abra o arquivo no navegador. Os dados e o Plotly estão incluídos no HTML, que funciona sem internet em um navegador com suporte a WebGL. As instruções para reproduzir as figuras estão em [`codigo/EXECUTAR.md`](codigo/EXECUTAR.md).

## Descrição da visualização

### Legenda (*caption*)

> [!IMPORTANT]
>
> - Escreva um texto curto explicando como interpretar a visualização. Descreva os elementos visuais, eixos, cores, símbolos ou interações relevantes.
> - Este texto seria a legenda (*caption*) que acompanharia a figura em uma publicação, por exemplo.

<mark> Superior: É uma reconstrução frontal dos cérebros de uma Drosófila fêmea (esquerda) e um macho (direita), com barras de escala de 100 micrômetros. Cada ponto representa o corpo celular de um neurônio posicionado em suas coordenadas anatômicas reais. As cores identificam comunidades detectadas exclusivamente pelo padrão de conexões de sinapse usando o algoritmo de detecção de comunidades de Leiden, sem nenhum tipo de informação espacial. As cores representam, respectivamente: lobo óptico direito (azul), lobo óptico esquerdo (roxo), olfato e corpo cogumelar (verde-água), complexo central (rosa), cérebro ventral (amarelo), protocérebro ventrolateral (verde-escuro) e mecanossensorial (vermelho). Neurônios de agrupamentos menores aparecem em cinza. Essas informações foram extraídas verificando a prevalência do tipo de neurônio de cada comunidade; logo, se uma comunidade tem prevalência de 90% de neurônios do tipo óptico, é uma boa evidência de que se trata de um lobo óptico.</mark>

<mark> Meio: Isolamento dos nodos de cada uma das sete principais comunidades na fêmea (linha superior) e no macho (linha inferior), destacando os neurópilos e classes celulares predominantes em cada grupo. A comunidade "mecanossensorial" (vermelho) não é detectada como um grupo isolado no macho, onde tais neurônios integram em sua maioria o cérebro ventral.</mark>

<mark> Inferior: Reúne os resultados de Leiden e Infomap. Curvas de concordância usando o Índice de Informação Mútua Ajustada (AMI) no eixo vertical variando de 0 a 0,6. Essas curvas são em função do número de grupos (eixo horizontal em escala log, de 3 a cerca de 480 grupos). Comparam-se agrupamentos baseados na conectividade (linha preta) versus proximidade física (linha laranja, feita usando k-means) para ver a concordância com o tipo celular e a hemilinhagem. As áreas sombreadas em cinza e laranja indicam, respectivamente, onde a fiação (linha preta) ganha da posição (linha laranja) e vice-versa. </mark>

### Conclusão demonstrada pela visualização

> [!IMPORTANT]
>
> - Escreva uma conclusão curta sobre os dados com base na visualização.
> - Explique qual insight, padrão ou tendência pode ser observado.

<mark>Olhando as curvas da parte inferior do gráfico, podemos ver que, no geral, enquanto a conectividade recupera melhor o tipo celular, a proximidade espacial reflete melhor a hemilinhagem de desenvolvimento, evidenciando que a proximidade espacial e a conectividade capturam aspectos diferentes do conectoma. Tais tendências se repetem tanto na fêmea quanto no macho analisados. Ademais, é interessante ver que, com somente a informação da conectividade de um cérebro, somos capazes de recuperar comunidades interpretáveis, mostrando o quanto as sinapses importam para a composição cerebral. Vale apontar também a não uniformidade da distribuição de corpos celulares na visualização, com regiões visualmente mais densas (como os lobos ópticos laterais) e outras menos densas (como partes da região central).</mark>
