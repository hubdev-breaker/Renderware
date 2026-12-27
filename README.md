# Renderware · Casa 3.5

Dois espaços ligados por uma porta aberta. O visualizador deixa andar livremente, rodar a câmara e comparar seis enquadramentos com o Blender, sem ligação à internet.

## Ver a diferença

Extrai o ZIP e abre **Casa.html**. Na versão do repositório, abre **player/index.html** e mantém junto dele os quatro ficheiros JavaScript. O navegador precisa de WebGL 2 e texturas de 4096 px.

1. Toca em **Comparar** e escolhe **Corredor**, **Sala**, **Poltrona**, **Puxador**, **Entrada** ou **Janela**.
2. Arrasta o divisor. À esquerda está o PNG do Cycles. À direita, o navegador desenha a malha em tempo real. As duas vistas usam posição, rotação, lente e descentramento idênticos. A comparação fixa a câmara a 3∶2 e ativa os reflexos do visualizador.
3. Toca em **Sair** para andar a partir dessa posição. O campo de visão alarga-se ao iniciar o movimento.

Para andar, usa WASD ou o comando tátil. Arrasta para olhar. Q e E ou as setas laterais alteram a altura. T inicia ou interrompe o percurso. R volta ao corredor. **Só bake** isola a luz difusa. Os PNG de comparação ficam numa camada separada e nunca são usados para iluminar ou texturizar a cena.

## Cycles à esquerda e tempo real à direita

[Corredor em tamanho completo](preview/hall-cycles-pair.jpg)

![Corredor, render e tempo real](preview/hall-cycles-pair.jpg)

[Sala em tamanho completo](preview/room-cycles-pair.jpg)

![Sala, render e tempo real](preview/room-cycles-pair.jpg)

[Pormenor da poltrona](preview/chair-cycles-pair.jpg) · [Puxador](preview/handle-cycles-pair.jpg) · [Entrada](preview/threshold-cycles-pair.jpg) · [Janela](preview/window-cycles-pair.jpg)

## Fase 1 · Cena e render de referência

A porta fica aberta. Retirámos as 92 tachas da poltrona, mantivemos o debrum de couro e ajustámos a forma do assento. Reduzimos o granulado das texturas de reboco, pedra e tapete. O [ficheiro do Blender](assets/Casa.blend) inclui as imagens, as duas câmaras principais e [15 malhas](geometry.json) com 177 484 triângulos.

[Comparação de enquadramento](framing.json) com limites aproximados marcados à mão nas referências de 1536 × 1024. O maior desvio entre os quatro lados é de 4 px na poltrona, 1 px no quadro da sala e 6 px no portal. O conjunto do vaso e ramos do corredor ainda difere até 33 px. Estes valores medem a composição. A luz, o desgaste e os materiais precisam de avaliação visual.

O Cycles calcula pelo menos 16 amostras e até 56 nas vistas gerais ou 40 nas restantes. Guardamos os passes lineares em EXR. O [filtro multiescala](resolve.cpp) trata separadamente a luz difusa e o brilho residual, com orientação pela profundidade, normais e cor do material. Recompomos a imagem antes de aplicar AgX. O Blender usado aqui não inclui OpenImageDenoise. F12 sozinho produz o render bruto. Para repetir o processamento completo, usa os comandos abaixo.

[Detalhe de alta frequência em dois recortes de parede](noise.json), medido por RMS de diferenças locais em luminância de 8 bits. No corredor passou de 7,04 para 0,48 e na sala de 8,75 para 0,59. Esta medida também responde à textura da parede.

## Fase 2 · Transferência para tempo real

- A exportação mantém as posições, normais, cores e duas camadas UV das malhas avaliadas. O [extrator](extract.py) lê os parâmetros dos materiais e das luzes no Blender.
- O bake de luz difusa direta e indireta usa 24 amostras num atlas de 4096 × 4096. A geometria determina a posição das 13 sondas de reflexão. Cada uma regista as superfícies visíveis em 192 × 96 direções. A luz e os materiais das superfícies alimentam seis níveis de rugosidade GGX.
- O [shader](room.frag) interpola as sondas com correção de paralaxe, estima a oclusão local a partir da distância à geometria e calcula o brilho do sol com um mapa de sombras. A transformação de cor usa uma tabela AgX exportada do Blender. As câmaras de validação e os renders de referência ficam fora desse cálculo.

## Comparação técnica

Erro absoluto médio por canal RGB entre o Cycles filtrado e o resultado em tempo real, de 0 a 255. Quanto menor, melhor. Medição em 1080 × 720 antes de comprimir os JPEG, sem realinhamento ou correção de exposição. As duas colunas usam a mesma cena 3.5. Ao desligar as sondas mantemos a luz difusa e o brilho solar. As vistas de entrada e janela ficaram reservadas para verificar o resultado após o ajuste das quatro primeiras.

| Vista | Sem sondas | Com sondas |
|---|---:|---:|
| Corredor | 10,71 | 7,18 |
| Sala | 7,85 | 6,04 |
| Poltrona | 6,17 | 5,09 |
| Puxador | 8,13 | 4,84 |
| Média das quatro vistas | 8,22 | 5,79 |
| Entrada · reservada | 9,21 | 5,28 |
| Janela · reservada | 6,69 | 5,66 |
| Média das duas vistas reservadas | 7,95 | 5,47 |
| Média global | 8,13 | 5,68 |

O teste separado de luz difusa teve erro médio de 2,05 em 12 vistas. Usa o mesmo atlas no Blender e no visualizador. Ainda se veem diferenças no brilho do couro, nos contornos das lajes e nas folhas da oliveira.

[Resultados](comparison.json) · [Câmaras](views.json) · [Estabilidade](stability.json)

O teste gráfico correu em Mesa OpenGL ES 3 com os shaders e dados da build. Nas 320 vistas de cobertura não se detetaram aberturas para o fundo. Os 36 fotogramas do percurso de ida coincidiram com os do regresso nas mesmas poses. Os testes de teclado, toque e interface usam eventos simulados. Falta medir compatibilidade e desempenho num dispositivo Android real.

## Reprodução

Em Linux usa Git, Blender 4.3.2 com Cycles, GNU Make, g++ com C++17 e OpenMP, Python 3 com NumPy, SciPy e Pillow, Node.js e Mesa com EGL e GLES 3. A partir de um clone Git, para recalcular a luz, criar o visualizador, gerar as seis referências, executar os testes e construir os dois ZIP, corre na raiz do repositório

```sh
make release
```

Para uma execução por etapas, usa `make` e depois `make references`. Os resultados ficam em `out/`. Para gerar apenas o ZIP portátil, executa `python3 package.py --player` depois de gerar o HTML. A opção `make master` usa também ImageMagick para reconstruir a cena procedural a partir dos scripts e de [surfaces.png](source/surfaces.png). Nesse caso usa `make release BLEND=out/Casa.blend`.

Para reconstruir o HTML com a iluminação já calculada e sem os PNG de comparação, usa

```sh
mkdir -p out
blender -b assets/Casa.blend --python-exit-code 1 -P export.py
cp assets/*.png assets/*.json out/
make web
```

## Limites

Esta versão suporta os materiais Principled e de emissão preparados para a casa, as camadas UV Atlas e Detail, cores Base, índices de material e sete texturas. O filtro do atlas pressupõe ilhas retangulares com margem. As sondas usam caixas alinhadas com os eixos, um sol e luzes de área retangulares. O modelo de reflexos é aproximado. A porta e a iluminação são estáticas e o jardim é um fundo. Mudar a geometria pode exigir rever colisões e UV e repetir o bake. A navegação livre é em primeira pessoa.
