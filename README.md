# Renderware · Casa 3.6

Abre **Casa.html** num navegador com WebGL 2. O ficheiro funciona offline e contém a cena, os dois modos e seis imagens de referência do Blender Cycles.

## Qualidade

Usa o seletor **Máx. 4K / Light** no topo ou prime **L**. A troca mantém a câmara, o percurso e o divisor do comparador. O visualizador começa em Light quando o dispositivo assinala um ponteiro principal de baixa precisão, como um ecrã tátil. Nos restantes dispositivos começa em Máx. Guarda a escolha no navegador quando o armazenamento local está disponível.

| Recurso | Máx. 4K | Light |
|---|---:|---:|
| Atlas de luz e visibilidade solar | 4096 × 4096 | 2048 × 2048 |
| Teto da imagem interna | 8,29 MP | 1,05 MP |
| Limite da escala de píxeis | 3× | 1,5× |
| Triângulos | 177 484 | 177 484 |
| Sondas de reflexão | 13 | 13 |
| Materiais | 10 | 10 |

A resolução interna respeita a janela, a densidade do ecrã e os limites da GPU. A 3.5 já usava luz em 4096 × 4096, com teto de 2,9 MP para a imagem e um mapa de profundidade solar de 1024 × 1024. Os dois atlas do Light usam 75% menos texels que os do Máx. Essa redução aplica-se apenas a esses mapas. Os dois conjuntos ficam comprimidos no mesmo HTML. Durante a troca, a GPU mantém o par anterior até validar o novo e depois liberta o anterior.

## Explorar a casa

- Usa WASD ou o comando tátil para andar. Arrasta para olhar. Q e E ou os botões ↑ e ↓ alteram a altura.
- T inicia ou interrompe o percurso. R volta ao corredor. **Só bake** isola a luz difusa.
- Em **Comparar**, escolhe uma das seis câmaras e arrasta o divisor. À esquerda está o Cycles e à direita o desenho em tempo real. As duas câmaras usam o mesmo enquadramento 3∶2. A comparação ativa reflexos. Ao sair, a definição anterior é reposta.

Os PNG de referência ficam numa camada independente. A compilação da iluminação e os shaders não usam essas imagens.

## Alterações da 3.6

- O compilador lança raios contra os objetos que projetam sombras. Amostra o centro e a periferia do disco solar. Quando deteta cobertura parcial, integra 64 direções. Guarda a visibilidade nas coordenadas de iluminação das superfícies.
- A visibilidade orienta o filtro da luz difusa onde existe correlação local com o bake. O brilho direto do sol usa a mesma visibilidade. O Light reduz a luz em espaço linear com a margem das ilhas UV.
- O compilador integra as nove rugosidades distintas das superfícies refletoras. Cada sonda ativa passa de duas leituras para uma. O shader aplica uma aproximação analítica da resposta GGX (Lazarov) e mantém a correção de paralaxe. O volume de oclusão R8 usa interpolação trilinear da GPU.
- A poltrona conserva a contagem de triângulos. Os contornos são amostrados por comprimento de arco e a rugosidade do couro passou de 0,325 para 0,395. O Blender recalculou o bake a 24 amostras e as seis referências.
- Quando a câmara está parada, sem alterações no desenho, o visualizador deixa de emitir chamadas de desenho da cena. Mantém a leitura dos controlos.

## Desempenho

| Versão | Resolução medida | Mediana por fotograma | Redução face à 3.5 |
|---|---:|---:|---:|
| 3.5 | 1920 × 1080 | 362,34 ms | — |
| 3.6 Máx. | 1920 × 1080 | 303,93 ms | 16,1% |
| 3.6 Light | 1365 × 768 | 168,52 ms | 53,5% |

Medição em Mesa OpenGL ES 3 por software (llvmpipe), sem MSAA, interface, apresentação ou leitura de imagem. Três vistas de aquecimento e duas passagens pelas mesmas 12 poses com sincronização após cada desenho. A comparação simula uma janela Full HD à escala 1×. A vantagem do Light inclui a redução de resolução. O tempo absoluto depende do equipamento e estes dados não medem FPS em Android. Consulta [as amostras](performance.json).

## Comparação com o Cycles

Erro absoluto médio por canal RGB em 1080 × 720, de 0 a 255. Menor é melhor. Para isolar o efeito dos atlas, o teste fixa a mesma resolução nos dois modos. Cada versão usa o render da sua própria cena. As imagens da 3.6 foram geradas novamente após as alterações à poltrona.

| Vista | 3.5 | 3.6 Máx. | 3.6 Light |
|---|---:|---:|---:|
| [Corredor](preview/hall-cycles-pair.jpg) | 7,185 | 6,870 | 6,892 |
| [Sala](preview/room-cycles-pair.jpg) | 6,043 | 5,905 | 6,009 |
| [Poltrona](preview/chair-cycles-pair.jpg) | 5,090 | 4,892 | 5,055 |
| [Puxador](preview/handle-cycles-pair.jpg) | 4,839 | 5,275 | 5,365 |
| [Entrada](preview/threshold-cycles-pair.jpg) | 5,275 | 5,047 | 5,017 |
| [Janela](preview/window-cycles-pair.jpg) | 5,658 | 5,389 | 5,477 |
| **Média** | **5,682** | **5,563** | **5,636** |

A vista do puxador continua a precisar de trabalho. O erro aumentou nos dois modos. O recorte da mesa é mais sensível à resolução do atlas de luz. Persistem diferenças nos reflexos, nas folhas e nas juntas das lajes. [Métricas individuais e recortes](comparison.json) · [Ruído local](noise.json) · [Enquadramento](framing.json).

Em cada perfil, as 320 vistas de cobertura não mostraram aberturas para o fundo. As 36 posições repetidas no percurso de volta produziram a mesma imagem. [Estabilidade Máx.](stability.json) · [Estabilidade Light](stability-2k.json).

O teste de GL usa os shaders compilados e os dados da cena em Mesa. O teste da interface usa um DOM e eventos simulados em Node.js. Verifica a troca de qualidade, a libertação das texturas, a recuperação perante uma falha de carregamento, o comparador, o toque, o teclado, o percurso e 50 000 passos de colisão. Falta validar num navegador com GPU e num Android físico.

## Reproduzir

A cena requer WebGL 2 com texturas 2D de 4096 px e volume 3D de 140 × 376 × 72. A iluminação, a porta e o fundo exterior são estáticos. O compilador pressupõe as camadas UV Atlas e Detail, ilhas retangulares com margem de dois texels, materiais com rugosidade constante, um sol e luzes de área retangulares. Alterar a geometria exige rever o bake e as colisões.

Para reconstruir o HTML no diretório extraído, usa Blender 4.3.2, Make, Python 3, NumPy e Pillow. Os dois atlas Light são derivados dos ficheiros em alta resolução. O comando de cópia das referências é apenas para a cena incluída e sem alterações.

```sh
mkdir -p out
blender -b assets/Casa.blend --python-exit-code 1 -P export.py
cp assets/*.png assets/*.json out/
cp comparisons/*-cycles.png out/
make web
node test.cjs
```

Para repetir toda a compilação, instala também SciPy, g++ com C++17 e OpenMP, Mesa EGL e GLES 3, Node.js e Git. O pacote inclui o histórico em Renderware.bundle. Para refazer todos os resultados, incluindo o ZIP, a partir do diretório extraído, executa

```sh
git clone Renderware.bundle casa-src
cp -r assets casa-src/
cd casa-src
make release
```

A reconstrução procedural do ficheiro Blender usa também ImageMagick. Executa `make master` e depois `make release BLEND=out/Casa.blend`. Com a cena já compilada, executa `PROFILE=max python3 bench.py` e `PROFILE=light python3 bench.py` para repetir as medições da 3.6. Para a linha de base, copia o mesmo script para o diretório preparado da 3.5 e usa `PROFILE=3.5 python3 bench.py`. Os resultados gerados ficam em `out/`.
