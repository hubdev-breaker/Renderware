# Renderware 3.12 · Luz e materiais

Compilador offline de iluminação para WebGL 2. Esta entrega reúne o trabalho de iluminação previsto para a 3.11 e o primeiro conjunto de materiais avançados da 3.12. A cena Casa mantém a geometria e os materiais originais.

[Roteiro](ROADMAP.md) · [Avaliação por vista](evaluation.json) · [Tempos](speed.json) · [Módulo de radiância](RADIANCE.md) · [Base 3.10](https://github.com/hubdev-breaker/Renderware/tree/release/3.10)

[![Sala em Maximum](preview/room.jpg)](preview/room.jpg)

## Como experimentar

Abre [index.html](index.html) ou [player/index.html](player/index.html) após extrair o projeto. Conserva os scripts na pasta player. A edição portátil Casa.html inclui a cena e o estúdio e funciona offline. Materiais.html abre apenas o estúdio.

- **Só bake → Direta / GI / Total** permite inspecionar o transporte difuso. Direta e GI mostram passes Cycles independentes a 16 amostras, calculados a 2048² e reduzidos em luz linear a 1024² para diagnóstico. Total mostra o atlas final do perfil, que passou por filtragem e reconstrução. As prévias não se somam exatamente ao resultado final. As superfícies emissivas continuam visíveis.
- **Materiais** abre a bancada com o divisor Cycles à esquerda e WebGL 2 à direita. Escolhe cera, vidro, cobre ou laca. Mover o sol ou mudar o efeito oculta a referência estática. **Repor e comparar** restaura as condições originais.
- **Adaptive Radiance** ou **G** substitui as sondas completas pelo atlas adaptativo. **Compacto** substitui apenas o mapa de visibilidade solar. Ambas as opções começam desligadas. Os três perfis aceitam qualquer combinação.
- **Quarto** leva à cama. A porta fica à direita da estante. **Comparar** abre oito câmaras com a referência Cycles na mesma pose.

## Luz indireta, sombras e penumbras

O compilador calcula visibilidade de um disco solar com 17 raios de sondagem. Nas regiões de visibilidade parcial, integra 256 raios distribuídos por área. A versão anterior usava 9 e 64. A [reconstrução](reconstruct.py) estima a resposta à visibilidade apenas na luz direta e preserva o termo indireto em sombra. A confiança depende da concordância com o campo 4K, da variância e dos limites das ilhas UV. As referências das câmaras entram só na avaliação.

O atlas distribuído reutiliza o bake 4K e as sondas da 3.10. Os novos passes, a visibilidade e a reconstrução foram calculados sobre a cena Blender. A fusão modificou 153 810 texels em 130 ilhas. Não há um novo passe por fotograma para esta reconstrução. [Dados de transporte](transport.json).

Em 3 420 texels válidos nas transições da sombra, o erro absoluto médio da visibilidade caiu de **3,049 para 1,530** numa escala de 0 a 255, face à integração com 4 096 raios e outra rotação. O erro máximo passou de 86 para 22. A amostra cobre as fronteiras detetadas por pelo menos uma das versões, sem garantir que encontre oclusores finos perdidos por ambas. [Teste solar](solar-test.json).

| Erro RGB médio em dez referências Cycles · 1080 × 720 | 3.10 direta | 3.12 direta | 3.12 adaptativa |
|---|---:|---:|---:|
| Light | 5,9737 | 5,9624 | 5,9634 |
| Medium | 5,2516 | 5,2373 | 5,2379 |
| Maximum | 5,1654 | 5,1518 | 5,1525 |

A melhoria média é pequena. O erro subiu no corredor e na entrada. Nos recortes de Maximum, o sol no chão passou de 3,992 para 3,793, o sol na parede de 6,852 para 6,910 e o apoio de braço de 6,892 para 7,132. O contacto no chão manteve 4,634. A precisão geométrica da visibilidade não garante uma melhoria fotográfica em todas as superfícies. [Valores anteriores](baseline310.json) · [Valores atuais](evaluation.json).

## Materiais

O [leitor de materiais](materials.py) extrai um subconjunto do Principled BSDF e Volume Absorption. Os mapas de cor, normal, rugosidade e metal são lidos pelas ligações dos nós. A seleção da faixa de rugosidade deriva dos valores exportados. A conversão sRGB da 3.10 continua ativa. As referências não são usadas como texturas pelo shader.

| Cera | Vidro | Cobre | Laca |
|---|---|---|---|
| ![Cera](studio/sample-0.png) | ![Vidro](studio/sample-1.png) | ![Cobre](studio/sample-2.png) | ![Laca](studio/sample-3.png) |

Imagens geradas pelo shader GLES. O [teste de materiais](material-results.json) mede o erro RGB dentro de um disco de 115 px na esfera, com quatro renders Cycles independentes a 480 × 360, 48 amostras e transformação Standard. O controlo desliga apenas o termo indicado. As medições são específicas deste ensaio.

| Efeito | Sem o termo | Com o termo |
|---|---:|---:|
| Difusão RGB na cera | 7,75 | 7,38 |
| Transmissão no vidro | 130,40 | 4,82 |
| Absorção no vidro | 43,60 | 4,82 |
| GGX anisotrópico no cobre | 22,96 | 7,74 |
| Camada dielétrica na laca | 7,30 | 2,70 |

A bancada calcula duas interfaces da esfera, absorção de Beer e até três caminhos internos. Nas malhas com Principled constante, a [variante de malha](mesh_surface.glsl) usa uma interface, sondas e espessura mediana estimada por interseções. A difusão é uma aproximação local de dois perfis exponenciais com curvatura. A anisotropia aplica-se à luz solar e a camada superior usa Fresnel. A componente indireta especular usa sondas isotrópicas. Não há cáusticas completas, dispersão volumétrica por caminhada aleatória nem suporte arbitrário a grafos Blender. O caminho extra só é emitido quando há materiais constantes compatíveis.

## Custo e validação

Cor e índice de material inteiros passam a quatro bytes por vértice. As páginas de índices usam 16 bits se os intervalos locais couberem sem recorrer ao valor reservado de reinício. Os outros atributos conservam 32 bits. Os [buffers de geometria](buffers.json) passaram de 15 849 504 para 11 387 424 bytes, menos **28,2%**. Esta medida não representa a memória total do dispositivo.

Mediana em milissegundos por fotograma, Mesa llvmpipe GLES 3, sem MSAA, com sincronização. Ordem 3.10, 3.12, 3.12, 3.10. São 40 desenhos por condição nas dez vistas comuns e 16 no quarto. Modo direto de ambas as versões, com Adaptive Radiance e Compacto desligados.

| Perfil | Casa 3.10 | Casa 3.12 | Quarto 3.10 | Quarto 3.12 |
|---|---:|---:|---:|---:|
| Light · 720p | 52,23 | 47,27 | 58,67 | 57,50 |
| Medium · 1080p | 157,03 | 146,65 | 179,80 | 176,32 |
| Maximum · 1080p | 308,32 | 298,01 | 274,61 | 293,23 |

O quarto ficou cerca de 6,8% mais lento em Maximum nesta execução. A variabilidade do ambiente de software impede extrapolar para GPUs físicas. Faltam testes em Chrome e Android reais. O Node simula o DOM e o WebGL. A execução gráfica usa GLES 3. [Tempos individuais](speed.json).

As 16 poses em três perfis e quatro configurações produziram 192 imagens. A compactação solar manteve os píxeis no teste. A radiância adaptativa pode mudar reflexos. Cada perfil com ambas as opções passou 480 ângulos sem falhas de cobertura e repetiu 72 fotogramas exatamente. O descarte de geometria coincidiu com o desenho completo em 94 vistas de Light. [Light](stability-adaptive-light.json) · [Medium](stability-adaptive-medium.json) · [Maximum](stability-adaptive-maximum.json).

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

Para reproduzir o campo distribuído sem recalcular a luz, na raiz do repositório ou do ZIP completo, executa os comandos seguintes. No repositório, recupera as duas referências adicionais com Blender. No ZIP, as dez referências já estão em comparisons.

```sh
make restore
mkdir -p out
blender -b assets/Casa.blend --python-exit-code 1 -P export.py
cp assets/*.png assets/*.json out/
if test -d comparisons; then
    cp comparisons/*-cycles.png out/
else
    node -e "const fs=require('node:fs'),refs=JSON.parse(fs.readFileSync('player/refs.js','utf8').split('refsData=')[1].slice(0,-1));for(const [k,v] of Object.entries(refs))fs.writeFileSync('out/'+k+'-cycles.png',Buffer.from(v.split(',')[1],'base64'))"
    make out/resolve.so
    HOLDOUT=1 VIEWS="reading linen" blender -b assets/Casa.blend --python-exit-code 1 -P reference.py -P resolve.py
fi
make web
node test.cjs
node studio_ui.cjs
python3 studio_test.py
python3 mesh_test.py
python3 test_atlas.py
python3 evaluate.py
python3 regression.py
python3 compare_speed.py ../work310
```

O último comando requer uma cópia compilada da 3.10 em ../work310. Para reconstruir a bancada usa `make studio`. Para medir o disco solar usa `make out/sunlight.so`, executa a extração com `blender -b assets/Casa.blend --python-exit-code 1 -P extract.py` e depois `python3 solar_test.py ../work310/assets/sun.png`.

Os resultados ficam em out. As 192 assinaturas RGB correspondem ao campo distribuído e ao driver de teste. Alterações de hardware, versões de bibliotecas e novos bakes podem dar valores diferentes. Para executar o teste de navegador opcional, instala Playwright e define CHROMIUM com o caminho do executável antes de correr browser_check.py.
