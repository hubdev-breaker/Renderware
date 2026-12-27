# Renderware · Casa 3.3

Uma casa navegável em primeira pessoa, com geometria exportada do Blender e luz pré-calculada pelo Cycles. A câmara desloca-se livremente entre o corredor e a sala.

![Sala em WebGL](preview/room.jpg)

## Testar

Descarrega o repositório e extrai a pasta inteira. Abre **player/index.html** em Chrome ou Firefox com WebGL 2. Mantém os três ficheiros JavaScript ao lado do HTML. Também podes usar um servidor HTTP local. A distribuição portátil contém apenas **Casa.html** com os mesmos dados incorporados.

- WASD ou comando tátil para andar. Arrasta para olhar. Q e E ou setas laterais para ajustar a altura. Baixa a câmara se esta ficar acima da porta.
- Percurso ou T inicia e para a visita. R volta ao início.
- **Só bake** isola o resultado difuso do Blender. Desativa o botão para ver os reflexos aproximados em função da câmara.

## Comparação visual

Em cada par o Blender está à esquerda e o visualizador à direita. As imagens do visualizador usam a mesma malha, os mesmos shaders e texturas do HTML, executados em Mesa OpenGL ES 3. Os testes de interface usaram um DOM simulado. Ainda falta validar a versão 3.3 num navegador Android real.

| Vista | Comparação |
|---|---|
| Poltrona | [Bake difuso](preview/chair-baked-pair.jpg) |
| Puxador | [Bake difuso](preview/handle-baked-pair.jpg) |
| Ombreira | [Bake difuso](preview/corner-baked-pair.jpg) |
| Mesa | [Bake difuso](preview/table-baked-pair.jpg) |
| Sala | [Cycles completo e reflexos em tempo real](preview/room-cycles-pair.jpg) |

O erro médio absoluto RGB é calculado nas imagens originais de 1080 × 720 antes da compressão JPEG, com igual peso por vista. A escala de cada canal vai de 0 a 255. A coluna a 1/6 usa médias em blocos de 6 × 6 para avaliar o impacto do ruído e dos detalhes finos.

| Referência | Vistas | Resolução total | 1/6 |
|---|---:|---:|---:|
| Bake difuso reaplicado no Blender e modo Só bake | 10 | 2,64 | 0,83 |
| Cycles com 16 amostras e visualizador normal | 4 | 13,68 | 5,64 |

A primeira comparação partilha a iluminação pré-calculada. Mede a fidelidade da transferência. A segunda também inclui ruído do path tracing, reflexos, filtragem e diferenças de sombreamento. As quatro câmaras de controlo do Cycles foram renderizadas durante os ajustes de acabamento, com a vista do puxador repetida depois do último ajuste. Os 10 pares difusos usam a malha final. Ver [resultados individuais](comparison.json), [câmaras](views.json) e [triângulos por objeto](geometry.json).

## Origem e reprodução

A referência desta versão é **assets/Casa.blend**, reconstruída porque o modelo inicial não estava disponível. Tem 15 objetos de malha, 181 180 triângulos e texturas incorporadas. O cenário usa o atlas partilhado **assets/light.png**. O bake inclui correções localizadas nas molduras e na porta. Uma nova execução completa pode variar devido à amostragem de luz.

Para Linux, usa Blender 4.3.2 com Cycles, GNU Make, Python 3 com NumPy, SciPy e Pillow, Node.js e Mesa com EGL e GLES 3.

Para repetir a exportação conservando a luz desta versão, executa na raiz

```sh
mkdir -p out
blender -b assets/Casa.blend --python-exit-code 1 -P export.py
cp assets/light.png out/light.png
make web check
```

Para recalcular a luz após editar o modelo

```sh
make SPP=14
make references
python3 package.py --player
```

O exportador lê as malhas avaliadas em coordenadas mundiais. Preserva os atributos por canto e verifica que a deduplicação recompõe os dados de origem exatamente em float32. A segunda camada UV controla o grão dos materiais. A tabela de cor vem do AgX da cena. O visualizador usa um atlas logarítmico de iluminação difusa e uma aproximação dos brilhos do sol, das janelas e das luzes de preenchimento.

O ficheiro Blender é a entrada para a exportação. Os scripts scene.py, textures.py e author.py servem apenas para recriar a cena inicial em out/Casa.blend via make master. Recriar a cena procedural não inclui edições manuais posteriores.

## Limites

O exportador requer os canais Atlas e Detail, cores Base por vértice, materiais com o atributo slot e imagens incorporadas desta família. O processamento de luz pressupõe ilhas retangulares separadas por margens de dois píxeis no atlas de 4096 × 4096. Um material arbitrário do Blender precisa de conversão. Mudanças de geometria podem exigir novo mapeamento UV, ajustes às colisões e novo bake. A luz é estática, a porta está aberta e o exterior é um fundo. O percurso é um ensaio de navegação e não uma medição de desempenho móvel.
