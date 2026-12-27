# Renderware · Casa 3.7

Abre [player/index.html](player/index.html) a partir da cópia local do repositório. Mantém os quatro ficheiros JavaScript na mesma pasta. O HTML autónomo inclui os mesmos dados e pode ser aberto sozinho. Ambas as edições funcionam sem servidor ou ligação à internet.

## Escolher o modo

O seletor no topo muda a qualidade sem reiniciar a cena, perder a posição da câmara ou sair do comparador. **Medium** é a escolha inicial. O navegador guarda a última escolha quando permite armazenamento local. A preferência antiga `max` abre em Maximum.

| Modo | Referência de desempenho | Atlas de luz e sol | Limite de imagem | Reflexos e oclusão local |
|---|---|---|---|---|
| **1 · Light** | [3.4](https://github.com/hubdev-breaker/Renderware/commit/09b2c0dc014b0be3be584c9bc4beb59dd4961694) | 2048² | 0,92 MP · escala 1,5× | Projeção das janelas e painéis como na 3.4. Até 2 sondas e 2 passos de oclusão nos materiais mais refletivos. |
| **2 · Medium** | [3.5](https://github.com/hubdev-breaker/Renderware/commit/9983fd3268ac2dcbc3b2a8b658a938c33cebe4d0) | 4096² | 2,9 MP · escala 2× | Até 4 sondas vizinhas e 4 passos de oclusão. |
| **3 · Maximum** | [3.6](https://github.com/hubdev-breaker/Renderware/commit/1b283abdf93181de4b26f1550ee33b396070b138) | 4096² | 8,29 MP · escala 3× | Ponderação espacial das 13 sondas e até 7 passos de oclusão. |

A resolução depende da janela e da densidade do ecrã. A 16∶9, os limites dos modos Light e Maximum correspondem a 1280 × 720 e 3840 × 2160. Os perfis partilham os 177 484 triângulos, os materiais, a poltrona revista, o bake do Cycles, a visibilidade do disco solar, a resposta GGX e a transformação AgX.

O [compilador](shader.py) cria três variantes do [mesmo shader](room.frag) a partir de [profiles.json](profiles.json). O navegador compila cada variante na primeira utilização. A passagem entre Medium e Maximum reutiliza os atlas. Na troca com Light, o visualizador valida as novas texturas antes de libertar as anteriores. Um erro de carregamento deixa o perfil anterior ativo.

## Medir no dispositivo

Ativa **FPS** ou prime **P** para ver a resolução interna e a cadência das chamadas de desenho em movimento. Com a câmara parada, a cena deixa de ser redesenhada e o indicador mostra apenas a resolução. Para comparar, usa o mesmo tamanho de janela e repete o percurso em cada perfil. A primeira mudança pode incluir compilação e carregamento de texturas. O indicador mede a cadência do navegador, não o tempo isolado da GPU.

- **1 / 2 / 3** selecionam o modo. **L** percorre os três.
- **T** inicia ou interrompe o percurso. **R** volta ao corredor. WASD ou o comando tátil deslocam a câmara. Arrasta para olhar. Q e E ou os botões ↑ e ↓ ajustam a altura.
- **Comparar** fixa a lente e ativa reflexos. Arrasta o divisor para ver o Cycles à esquerda e o render em direto à direita. Ao sair, o visualizador repõe o estado de **Só bake**. Os PNG não entram nos cálculos da iluminação.

## Resultados medidos

Tempo mediano em milissegundos por fotograma. A primeira comparação força todos os shaders a 1920 × 1080. A última coluna aplica o limite de cada modo a uma janela Full HD com escala 1×.

| Referência | Original a 1080p | Perfil 3.7 | 3.7 a 1080p | 3.7 com limite |
|---|---:|---|---:|---:|
| 3.4 | 94,65 | Light | 94,25 | 51,69 a 720p |
| 3.5 | 397,88 | Medium | 199,40 | 199,40 a 1080p |
| 3.6 | 326,56 | Maximum | 293,96 | 293,96 a 1080p |

[Dados brutos](performance.json) · [Teste](bench.py). Mesa OpenGL ES 3 por software com llvmpipe, sem MSAA, interface ou leitura de imagem. Três vistas de aquecimento e duas passagens pelas mesmas dez poses em cada versão, com sincronização por fotograma. A cena 3.4 foi reconstruída pelos scripts originais com 16 amostras. O resultado do Light a 1080p está próximo da 3.4 dentro da variação esperada. As diferenças de tempo entre 3.6 e Maximum podem refletir variação do teste. O teste não mede o desempenho num Android real nem a 4K.

## Fidelidade ao Cycles

Erro absoluto médio por canal RGB em 1080 × 720, de 0 a 255. Quanto menor, melhor. Todos os perfis usam as mesmas seis referências, sem realinhamento ou correção da exposição.

| Vista | Light | Medium | Maximum |
|---|---:|---:|---:|
| [Corredor](preview/hall-cycles-pair.jpg) | 7,918 | 6,762 | 6,870 |
| [Sala](preview/room-cycles-pair.jpg) | 7,779 | 5,864 | 5,905 |
| [Poltrona](preview/chair-cycles-pair.jpg) | 6,221 | 5,029 | 4,892 |
| [Puxador](preview/handle-cycles-pair.jpg) | 6,109 | 5,294 | 5,275 |
| [Entrada](preview/threshold-cycles-pair.jpg) | 5,793 | 5,165 | 5,047 |
| [Janela](preview/window-cycles-pair.jpg) | 6,132 | 5,436 | 5,389 |
| **Média** | **6,659** | **5,592** | **5,563** |

Os seis renders Maximum coincidiram píxel a píxel com os da 3.6 em Mesa. No Light, o reflexo das janelas e a luz no chão são aproximações mais simples. Há diferenças entre os três modos e o Cycles no latão, no couro e nas juntas das lajes. [Métricas e recortes](comparison.json) · [Ruído](noise.json) · [Enquadramento](framing.json).

Cada perfil passou 320 vistas sem falhas de cobertura e repetiu exatamente os 36 fotogramas de ida e volta. [Light](stability-light.json) · [Medium](stability-medium.json) · [Maximum](stability-maximum.json). Os testes de interface em Node.js simulam o DOM e o WebGL. Incluem mudança de modo durante o percurso e a comparação, falhas de upload, contagem de texturas, comandos táteis e teclado. A validação do shader foi feita separadamente em GLES 3. Falta validar no Chrome e em hardware Android.

## Compilação e limites

O visualizador requer WebGL 2 com texturas 2D de 4096 px e volume 3D de 140 × 376 × 72. A luz, a porta e o jardim são estáticos. O compilador desta cena pressupõe ilhas UV retangulares com margens de dois texels, materiais de rugosidade constante, uma grelha regular de sondas, um sol e duas divisões com pares de luzes de janela e teto. Após alterações à geometria, revê o bake e as colisões.

Para compilar a cena completa usa Linux, Git, Make, Blender 4.3.2 com Cycles, Python 3 com NumPy, SciPy e Pillow, g++ com C++17 e OpenMP, Node.js e Mesa com EGL e GLES 3. Para reconstruir a geometria procedural, usa também ImageMagick.

```sh
make release
```

Para alterações de código com os dados da cena intactos, extrai a malha e copia os mapas. O comando Node recupera os PNG do comparador incluído no repositório. Omite esse comando se alteraste a cena ou as câmaras e gera novamente as referências com `make references` após o bake.

```sh
mkdir -p out
blender -b assets/Casa.blend --python-exit-code 1 -P export.py
cp assets/*.png assets/*.json out/
node -e "const fs=require('node:fs'),refs=JSON.parse(fs.readFileSync('player/refs.js','utf8').split('refsData=')[1].slice(0,-1));for(const [k,v] of Object.entries(refs))fs.writeFileSync('out/'+k+'-cycles.png',Buffer.from(v.split(',')[1],'base64'))"
make web
make check
```

O resultado autónomo fica em `out/Casa.html`. Para repetir as medições, usa `PROFILE=light SIZE=1280x720 python3 bench.py` ou altera o perfil para `medium` ou `maximum` e a resolução para `1920x1080`. Para repetir a comparação histórica, executa o mesmo script a partir de cada versão preparada, com as dez câmaras comuns. Para a reconstrução procedural, usa `make master` e depois `make release BLEND=out/Casa.blend`.
