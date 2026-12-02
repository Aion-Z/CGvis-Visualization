# Como abrir e reproduzir as visualizações

Os comandos abaixo devem ser executados na raiz do repositório. Ambiente verificado:
Python 3.11; versões das bibliotecas em [`requirements.txt`](../requirements.txt).

## Abrir os resultados

- Figura estática: [`mapa_comunidades.png`](../mapa_comunidades.png).
- Figura interativa: baixe [`visualizacao_3d.html`](../visualizacao_3d.html) e abra o arquivo
  no navegador. O GitHub mostra o código do HTML; use **Download raw file**, ou baixe
  o repositório por **Code → Download ZIP** e extraia os arquivos. O HTML inclui os
  dados e o Plotly e funciona sem internet. O navegador precisa suportar WebGL.

## Regerar as figuras com os dados incluídos

Não é necessário baixar os conectomas brutos, obter token ou executar a detecção
de comunidades. Os cinco arquivos de `dados/` já contêm as entradas das figuras.

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe codigo/mapa_comunidades.py
.\.venv\Scripts\python.exe codigo/visualizacao_3d.py
```

### Linux/macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python codigo/mapa_comunidades.py
.venv/bin/python codigo/visualizacao_3d.py
```

Os comandos atualizam `mapa_comunidades.png` e `visualizacao_3d.html` na raiz.
`codigo/estilo.py` define a paleta compartilhada. Os scripts resolvem os caminhos
a partir da própria localização; as fontes disponíveis no sistema podem alterar
ligeiramente a aparência da figura estática.

Na correspondência entre os sexos, cada tipo celular × lado recebe a comunidade
majoritária. Quando há empate na contagem, `flynet.majority` escolhe o menor
identificador de comunidade, para que a escolha seja reproduzível.

## Reproduzir a preparação dos dados e as comunidades (opcional)

As partições e os escores usados estão em `codigo/pipeline/saidas/`.
`codigo/preparar_dados.py` combina essas partições com as anotações brutas para
regerar `dados/`. `codigo/pipeline/comunidades.py` recalcula as partições e os escores;
esta etapa é mais demorada e inclui Infomap e k-means espacial.

Instale as dependências adicionais com o Python do ambiente virtual:

```text
python -m pip install -r codigo/pipeline/requirements.txt
```

Defina `FLY_DATA_DIR` como o caminho da pasta que contém:

```text
Drosophila_brain_model/Connectivity_783.parquet
flywire_annotations/supplemental_files/Supplemental_file1_neuron_annotations.tsv
malecns/meta.json
malecns/neurons.parquet
malecns/roi_counts.parquet
malecns/connections_w3.parquet
```

As fontes são [Drosophila_brain_model](https://github.com/philshiu/Drosophila_brain_model),
[flywire_annotations](https://github.com/flyconnectome/flywire_annotations) e
[neuPrint, dataset `male-cns:v1.0`](https://neuprint.janelia.org).
Os arquivos de `malecns/` são exportações locais do neuPrint no esquema usado por
`codigo/pipeline/flynet.py`; não estão incluídos neste repositório. O download dessas
exportações exige acesso próprio ao neuPrint. Não coloque tokens no repositório.

No PowerShell, use `$env:FLY_DATA_DIR = 'C:\caminho\dos\dados'`.
No Linux/macOS, use `export FLY_DATA_DIR=/caminho/dos/dados`.
Depois execute, usando o Python do ambiente virtual:

```text
python codigo/pipeline/comunidades.py --verificar
python codigo/preparar_dados.py
python codigo/mapa_comunidades.py
python codigo/visualizacao_3d.py
```

`--verificar` recalcula somente Leiden com resolução 0,5 e seed 1 nos dois sexos e
imprime a concordância com as partições salvas (AMI = 1 indica partições equivalentes).
Para recalcular todas as partições e escores, execute `comunidades.py` sem esse argumento
antes de `preparar_dados.py`. O cache dessa execução fica em `saidas/cache/`, ignorado pelo Git.
