# Renderware 3.9 · Radiância adaptativa

**Casa** é a cena de teste do compilador Blender → WebGL 2. Esta versão mantém a imagem da [3.8](https://github.com/hubdev-breaker/Renderware/commit/9598c6988f9052b2e0a7ecc475b1e6e4d0039bb9) e permite escolher entre acesso direto e armazenamento compacto da visibilidade solar. O compilador ainda depende desta cena. [Roadmap e limites](ROADMAP.md) · [Experiências](research.json) · [Tempos](performance.json)

[![Casa · Sala em Maximum](preview/room.jpg)](preview/room.jpg)

## Como abrir

Na cópia local do repositório, abre [index.html](index.html) ou [player/index.html](player/index.html). Conserva os cinco ficheiros JavaScript na pasta player. A edição portátil Casa.html é autónoma e funciona offline. O botão **Quarto** leva à cama. Também é possível atravessar a porta à direita da estante.

## O que muda na 3.9

**Compacto** é opcional e começa desligado. Podes alternar durante o percurso, sem sair da posição atual. Só é substituída a textura de visibilidade solar se mantiveres o mesmo perfil. A iluminação difusa, a resolução do ecrã e as sondas permanecem iguais. O visualizador inclui as duas representações e mantém na GPU apenas a selecionada após a troca.

| Perfil | Mapa solar direto | Mapa solar compacto | Redução |
|---|---:|---:|---:|
| Light | 4 MiB | 1 MiB | 75% |
| Medium e Maximum | 16 MiB | 2 MiB | 87,5% |

Estes números medem os texels R8 alocados para **uma textura**, incluindo a tabela de endereços. O controlador pode alocar memória adicional. O HTML portátil cresceu cerca de 0,42 MB para conter as duas opções. A 3.9 não garante mais FPS.

O [compilador de visibilidade](adaptive.py) testa blocos de 8, 16 e 32 texels e guarda uma cópia de cada bloco distinto, incluindo os vizinhos necessários para a interpolação. Seleciona a menor alocação que cabe na textura. Mantém o mapa denso se a representação não compensar. As páginas constantes têm um código curto. A colocação limita a perda de precisão das coordenadas. O teste reconstrói e valida todos os blocos e margens após a leitura do PNG. A compilação adicional demorou cerca de 1,3 s nesta máquina.

### Custo de desenho

Mediana em ms por fotograma. Medição em GLES 3 por software com Mesa llvmpipe, sem MSAA, com sincronização e sem leitura dos píxeis. A referência é o caminho direto da 3.8. Cada par foi medido na ordem compacto, referência, referência, compacto, com 40 desenhos por condição nas dez câmaras comuns e 16 no quarto.

| Modo | Casa direta | Casa compacta | Quarto direto | Quarto compacto |
|---|---:|---:|---:|---:|
| Light · 720p | 48,83 | 58,63 | 63,99 | 72,65 |
| Medium · 1080p | 176,21 | 167,87 | 190,06 | 210,50 |
| Maximum · 1080p | 296,85 | 333,58 | 313,00 | 369,39 |

A leitura indireta pode aumentar o custo de desenho. A variação entre execuções impede concluir que Medium acelera. Para priorizar desempenho, começa com Compacto desligado. A validação em Chrome para Android e a medição de tempo e consumo em GPU física continuam pendentes.

### Ensaio das sondas

O [ensaio angular](angular.py) compara a grelha completa de 19 sondas e 9 faixas de rugosidade com uma redução uniforme e uma escolha por faixa e sonda. A decisão usa o erro no campo de radiância logarítmica, sem consultar câmaras. O limite experimental foi de oito níveis por canal e média de 0,50. A reconstrução é feita offline para estudar o impacto na imagem.

| Representação | Bytes brutos sem margens | Erro médio nos códigos | Erro máximo |
|---|---:|---:|---:|
| Completa | 9 455 616 | 0 | 0 |
| Metade em cada eixo | 2 364 075 | 0,532 | 21 |
| Adaptativa | 6 303 915 | 0,185 | 8 |

A experiência manteve 95 faixas na resolução original e reduziu 76. A poupança de 33,3% refere-se à representação bruta. A imagem mudou em todas as dez vistas comparadas com Cycles, apesar de o erro médio ter descido ligeiramente. A versão distribuída conserva todas as sondas à resolução original. Não se reivindica originalidade científica nem vantagem universal.

## Validação de imagem

Verificámos 16 câmaras em três perfis com Compacto ligado e desligado. Os 96 resultados em 1080 × 720 coincidiram píxel a píxel com os renders da 3.8 no mesmo ambiente. As câmaras adicionais de leitura e da manta ficam em [holdout.json](holdout.json) e não participam na compilação. O resultado não prova igualdade em todas as posições ou dispositivos. A comparação histórica tem diferenças locais, por exemplo na sala em Medium e Maximum face à 3.7.

[![Leitura · Cycles à esquerda e Maximum à direita](preview/reading-cycles-pair.jpg)](preview/reading-cycles-pair.jpg)

Cada perfil compacto passou 480 ângulos sem falhas de cobertura e repetiu 72 fotogramas exatamente. O teste de visibilidade comparou 94 posições com e sem descarte em Light. O teste Node simula o DOM e o WebGL, incluindo falha de troca, reutilização de mapas e contador FPS. [Light](stability-light.json) · [Medium](stability-medium.json) · [Maximum](stability-maximum.json)

## Fidelidade ao Cycles

Erro absoluto médio por canal RGB, entre 0 e 255, a 1080 × 720. Quanto menor, mais próximo da referência. Cada versão usa os seus próprios renders Cycles nas mesmas poses de câmara. A geometria, a iluminação e a distribuição dos texels mudaram. A média não garante melhoria de todas as superfícies, nem mede a nitidez à resolução final do dispositivo.

| Vista | Light | Medium | Maximum |
|---|---:|---:|---:|
| [Corredor](preview/hall-cycles-pair.jpg) | 7,785 | 6,520 | 6,494 |
| [Sala](preview/room-cycles-pair.jpg) | 7,598 | 6,009 | 6,048 |
| [Poltrona](preview/chair-cycles-pair.jpg) | 5,752 | 4,735 | 4,576 |
| [Puxador](preview/handle-cycles-pair.jpg) | 6,169 | 5,291 | 5,294 |
| [Entrada](preview/threshold-cycles-pair.jpg) | 6,012 | 5,210 | 5,061 |
| [Janela](preview/window-cycles-pair.jpg) | 5,779 | 5,203 | 5,089 |
| [Quarto](preview/bedroom-cycles-pair.jpg) | 4,631 | 4,563 | 4,547 |
| [Cama](preview/bed-cycles-pair.jpg) | 5,277 | 5,123 | 5,147 |
| [Leitura · nova](preview/reading-cycles-pair.jpg) | 6,545 | 5,407 | 4,963 |
| [Manta · nova](preview/linen-cycles-pair.jpg) | 4,739 | 4,893 | 4,881 |
| **3.7 · seis vistas comuns** | 6,659 | 5,592 | 5,563 |
| **3.8 e 3.9 · seis vistas comuns** | 6,516 | 5,495 | 5,427 |

Na 3.5, o erro médio nas seis poses foi 5,682 e na 3.6 foi 5,563. A 3.4 dispõe de quatro referências com tratamento de ruído diferente, o que limita a comparação. [Métricas e recortes](comparison.json) · [Ruído](noise.json) · [Enquadramento](framing.json).

## Escolher o modo

O seletor no topo muda a qualidade sem reiniciar a cena, perder a posição da câmara ou sair do comparador. **Medium** é a escolha inicial. O navegador guarda a última escolha quando permite armazenamento local. A preferência antiga `max` abre em Maximum.

| Modo | Referência de desempenho | Atlas de luz e sol | Limite de imagem | Reflexos e oclusão local |
|---|---|---|---|---|
| **1 · Light** | [3.4](https://github.com/hubdev-breaker/Renderware/commit/09b2c0dc014b0be3be584c9bc4beb59dd4961694) | 2048² | 0,92 MP · escala 1,5× | Projeção das janelas e painéis como na 3.4. Até 2 sondas e 2 passos de oclusão nos materiais mais refletivos. |
| **2 · Medium** | [3.5](https://github.com/hubdev-breaker/Renderware/commit/9983fd3268ac2dcbc3b2a8b658a938c33cebe4d0) | 4096² | 2,9 MP · escala 2× | Até 4 sondas vizinhas e 4 passos de oclusão. |
| **3 · Maximum** | [3.6](https://github.com/hubdev-breaker/Renderware/commit/1b283abdf93181de4b26f1550ee33b396070b138) | 4096² | 8,29 MP · escala 3× | Ponderação espacial de até 13 das 19 sondas e até 7 passos de oclusão. |


Os limites de resolução, densidade de píxeis, atlas e amostras de [profiles.json](profiles.json) mantêm os valores da 3.7. Num ecrã 16∶9, o Light chega a 1280 × 720, o Medium a cerca de 2271 × 1277 e o Maximum a 3840 × 2160. A 3.4 original permitia até 2,9 MP. A redução do Light favorece a fluidez e pode perder detalhe fino em ecrãs grandes.

**FPS** ou **P** mantém a leitura visível até desativares o indicador. A média é atualizada a cada 750 ms de movimento. Após 900 ms em repouso passa a 0.0 fps e conserva a resolução. O contador mede desenhos por segundo e não força trabalho adicional à GPU quando a câmara está parada.

- **1 / 2 / 3** selecionam o modo. **L** percorre os três.
- **T** inicia ou interrompe o percurso. **R** volta ao corredor. WASD ou o comando tátil deslocam a câmara. Arrasta para olhar. Q e E ou os botões ↑ e ↓ ajustam a altura.
- **Comparar** fixa a lente e ativa reflexos. Arrasta o divisor para ver o Cycles à esquerda e o render em direto à direita. Ao sair, o visualizador repõe o estado de **Só bake**. Os PNG não entram nos cálculos da iluminação.


## Cena e compilação

O modelo enviado da cama mantém os 98 594 triângulos e as coordenadas UV originais. As três texturas de execução foram reduzidas para 1024². A rugosidade controla o brilho e seleciona a faixa GGX aproximada. O shader reconstrói a base das normais a partir das derivadas. O GLB original permanece disponível para novas compilações.

A cena tem 310 846 triângulos. A aplicação descarta grupos fora da câmara, testa a visibilidade da cama pela porta e desenha os móveis antes das paredes. A luz é estática, com visibilidade solar, iluminação difusa pré-calculada pelo Cycles, reflexos locais e transformação de cor AgX. As portas ficam abertas. A compilação pressupõe três divisões iluminadas, uma grelha regular de sondas, ilhas retangulares da casa e um bloco de 1024² para as ilhas da cama. Ao alterar a planta, revê as colisões, os limites das divisões e o cálculo da luz. Requer WebGL 2 com texturas 2D de 4096 px e volume 3D de 140 × 488 × 72.

No GitHub, o GLB e o ficheiro Blender estão divididos em três partes cada. Executa `make restore` para os reunir. A compilação normal já inclui este passo. O ZIP do projeto contém os ficheiros inteiros.

Para compilar a cena completa usa Linux, Git, Make, Blender 4.3.2 com Cycles, Python 3 com NumPy, SciPy e Pillow, g++ com C++17 e OpenMP, Node.js e Mesa com EGL e GLES 3. Para reconstruir a geometria procedural, usa também ImageMagick.

```sh
make release
```

Para alterações de código com os dados da cena intactos, extrai a malha e copia os mapas. O comando Node recupera os PNG do comparador incluído no repositório. Omite esse comando se alteraste a cena ou as câmaras e gera novamente as referências com `make references` após o bake.

```sh
make restore
mkdir -p out
blender -b assets/Casa.blend --python-exit-code 1 -P export.py
cp assets/*.png assets/*.json out/
node -e "const fs=require('node:fs'),refs=JSON.parse(fs.readFileSync('player/refs.js','utf8').split('refsData=')[1].slice(0,-1));for(const [k,v] of Object.entries(refs))fs.writeFileSync('out/'+k+'-cycles.png',Buffer.from(v.split(',')[1],'base64'))"
make web
make check
```

O resultado autónomo fica em `out/Casa.html`. Com a cena e as referências preparadas, usa `make research` para regenerar as duas vistas independentes e executar as comparações. Em seguida, `python3 regression.py` verifica os 96 renders contra as assinaturas RGB registadas na 3.8. Uma GPU ou um driver diferente pode produzir pequenos desvios de arredondamento.

Para medir o caminho direto ou o compacto, usa `PROFILE=medium SIZE=1920x1080 python3 bench.py` com `TRIAL=dense` ou `TRIAL=compact`. Para reconstruir a geometria procedural, executa `make master` e depois `make release BLEND=out/Casa.blend`.
