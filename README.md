# Renderware · Casa 3.8

Abre [player/index.html](player/index.html) na cópia local do repositório com os cinco ficheiros JavaScript na mesma pasta. A edição portátil Casa.html contém os mesmos dados num único ficheiro. Ambas funcionam offline.

**Quarto** leva a câmara até à nova divisão. No percurso de 54 segundos ou em movimento livre, passa pela porta à direita da estante. Experimenta **Comparar → Quarto** para ver a luz lateral e **Comparar → Cama** para observar o tecido de perto. A poltrona tem agora um volume contínuo de couro em cada braço.

[![Quarto, Cycles à esquerda e Maximum à direita](preview/bedroom-cycles-pair.jpg)](preview/bedroom-cycles-pair.jpg)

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


## Desempenho

Tempo mediano por fotograma em milissegundos. Valores menores indicam menos tempo de renderização. A coluna da casa usa dez câmaras comuns, a do quarto usa duas câmaras adicionais.

| Modo e resolução | Referência · ms | 3.7 · ms | 3.8 casa · ms | 3.8 quarto · ms |
|---|---:|---:|---:|---:|
| Light · 1080p | 3.4 · 81,91 | 91,44 | 79,65 | 102,69 |
| Medium · 1080p | 3.5 · 360,24 | 211,54 | 186,10 | 204,78 |
| Maximum · 1080p | 3.6 · 323,33 | 313,54 | 311,61 | 280,75 |
| Light · 720p | 3.7 · 60,22 | — | 54,13 | 70,68 |
| Maximum · 2160p | 3.6 · 1175,94 | — | 1041,59 | 940,49 |

[Dados brutos](performance.json) · [Teste](bench.py). Mesa llvmpipe em GLES 3 por software, sem MSAA. Três vistas de aquecimento e duas passagens pelas dez câmaras, com sincronização após cada desenho. Para 720p agregámos três execuções devido à variação dos tempos. No quarto são quatro passagens pelas duas câmaras após aquecimento. A linha Light a 1080p força a mesma resolução para comparar o custo dos shaders. No visualizador aplica-se o limite de 720p. A cena 3.4 foi reconstruída com os scripts originais e 16 amostras.

Diferenças pequenas podem resultar da variação entre execuções. Estes tempos excluem o arranque, a compilação, a leitura da imagem, a interface e o custo de transferência. O ficheiro portátil cresceu com as novas malhas, mapas e referências. O Chrome em hardware Android ainda precisa de validação.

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
| **3.7 · seis vistas comuns** | 6,659 | 5,592 | 5,563 |
| **3.8 · seis vistas comuns** | 6,516 | 5,495 | 5,427 |

Na 3.5, o erro médio nas seis poses foi 5,682 e na 3.6 foi 5,563. A 3.4 dispõe de quatro referências com tratamento de ruído diferente, o que limita a comparação. [Métricas e recortes](comparison.json) · [Ruído](noise.json) · [Enquadramento](framing.json).

Cada perfil passou 480 ângulos sem falhas de cobertura e repetiu 72 fotogramas de ida e volta exatamente. A comparação de 94 vistas em Light com e sem descarte de objetos deu imagens idênticas. Os testes de Node simulam o DOM e WebGL e verificam as duas distribuições, o contador, os controlos, as mudanças de modo, o percurso e as colisões. Os shaders são executados à parte em GLES 3. [Light](stability-light.json) · [Medium](stability-medium.json) · [Maximum](stability-maximum.json).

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

O resultado autónomo fica em `out/Casa.html`. Para repetir as medições, usa `PROFILE=light SIZE=1280x720 python3 bench.py` ou altera o perfil para `medium` ou `maximum` e a resolução para `1920x1080`. Para repetir a comparação histórica, executa o mesmo script a partir de cada versão preparada, com as dez câmaras comuns. Para a reconstrução procedural, usa `make master` e depois `make release BLEND=out/Casa.blend`.
