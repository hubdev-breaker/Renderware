# Renderware · Casa 3.4

Dois espaços ligados por uma porta aberta. O visualizador deixa andar livremente, rodar a câmara e comparar quatro enquadramentos com o Blender, sem ligação à internet.

## Ver a diferença

Extrai o ZIP e abre **Casa.html**. Na versão do repositório, abre **player/index.html** e mantém junto dele os quatro ficheiros JavaScript. O navegador precisa de WebGL 2 e texturas de 4096 px.

1. Toca em **Comparar** e escolhe **Corredor**, **Sala**, **Poltrona** ou **Puxador**.
2. Arrasta o divisor. À esquerda está o PNG do Cycles. À direita, o navegador desenha a malha em tempo real. As duas vistas usam posição, rotação, lente e descentramento idênticos. A comparação fixa a câmara a 3∶2 e ativa os reflexos do visualizador.
3. Toca em **Sair** para andar a partir dessa posição. O campo de visão alarga-se ao iniciar o movimento.

Para andar, usa WASD ou o comando tátil. Arrasta para olhar. Q e E ou as setas laterais alteram a altura. T inicia ou interrompe o percurso. R volta ao corredor. **Só bake** isola a luz difusa. Os PNG de comparação ficam numa camada separada e nunca são usados para iluminar ou texturizar a cena.

## Cycles à esquerda e tempo real à direita

[Corredor em tamanho completo](preview/hall-cycles-pair.jpg)

![Corredor, render e tempo real](preview/hall-cycles-pair.jpg)

[Sala em tamanho completo](preview/room-cycles-pair.jpg)

![Sala, render e tempo real](preview/room-cycles-pair.jpg)

Ver também [poltrona](preview/chair-cycles-pair.jpg), [puxador](preview/handle-cycles-pair.jpg) e [sala da versão 3.3](https://github.com/hubdev-breaker/Renderware/blob/c13098a9dbe123ecc616939b11d6ac48ae8d1565/preview/room.jpg). A versão anterior usava outra lente.

## Aproximação às referências de arte

A cena foi reconstruída em 3D. A porta permanece aberta nas duas vistas. As alterações desta versão incluem a profundidade dos vãos, os caixilhos, o recorte do sol, a cor da nogueira, os veios da madeira e da pele, as costuras, a posição da mobília e as texturas de paisagem e jardim. As quatro texturas de origem estão em [source/surfaces.png](source/surfaces.png).

O teste [framing.py](framing.py) projeta os vértices exportados nas duas câmaras e compara os limites dos objetos com marcações aproximadas feitas à mão nas imagens de 1536 × 1024. [Desvios por objeto](framing.json) em píxeis, por ordem esquerda, topo, direita e base. Valores negativos indicam deslocamentos para a esquerda ou para cima. Os limites projetados incluem geometria oculta e podem sair do enquadramento. Os valores nulos identificam lados sem marcação.

- Na ombreira, as quatro diferenças ficam entre 1 e 6 px em valor absoluto. Na moldura da sala chegam a 1 px.
- A poltrona passou de 379 para 329 px de largura, contra cerca de 328 px na referência. O desvio do quadro do corredor caiu para 5 px ou menos. O vaso com os ramos do corredor ainda difere até 33 px.
- A medição cobre composição. O desgaste do couro e das lajes, o padrão de luz, os reflexos e a vegetação continuam a exigir avaliação visual.

## Comparação técnica

O primeiro teste usa o render completo de Cycles, com 48 amostras nas duas vistas gerais e 24 nos pormenores. O segundo testa apenas a transferência da luz difusa, reaplicando a mesma textura de luz no Blender e no visualizador. As imagens do visualizador foram calculadas com Mesa OpenGL ES 3, com os mesmos dados e shaders do HTML. A interface foi testada com eventos simulados. Falta validar o resultado num navegador Android real.

Erro médio absoluto dos canais RGB entre 0 e 255, antes de comprimir as prévias em JPEG. A última coluna mede as mesmas imagens depois de fazer médias em blocos de 6 × 6. Assim reduz-se o peso do ruído das amostras do Cycles e dos detalhes finos. As vistas de controlo também foram usadas para afinar o visualizador.

| Referência | 1080 × 720 | 180 × 120 |
|---|---:|---:|
| Corredor · Cycles | 10,81 | 6,82 |
| Sala · Cycles | 8,97 | 5,34 |
| Poltrona · Cycles | 9,66 | 4,45 |
| Puxador · Cycles | 8,92 | 4,72 |
| Cycles · média de quatro vistas | 9,59 | 5,33 |
| Só bake · média de dez vistas | 2,38 | 0,70 |

[Resultados individuais](comparison.json) · [Câmaras](views.json) · [Triângulos por objeto](geometry.json)

## Reprodução

O ficheiro **assets/Casa.blend** contém 15 objetos de malha, 183 192 triângulos, as duas câmaras principais e as texturas incorporadas. A iluminação difusa direta e indireta foi calculada em Cycles com 16 amostras num atlas de 4096 × 4096. O código exporta os atributos por canto das malhas avaliadas, conserva as duas camadas UV e verifica que a deduplicação de vértices preserva os valores float32. O visualizador usa a tabela de cor AgX exportada do Blender e aproxima os brilhos das janelas, do sol e das luzes de preenchimento.

Em Linux usa Blender 4.3.2 com Cycles, GNU Make, Python 3 com NumPy, SciPy e Pillow, Node.js e Mesa com EGL e GLES 3. Para gerar o HTML sem recalcular a luz, executa na raiz do repositório

```sh
mkdir -p out
blender -b assets/Casa.blend --python-exit-code 1 -P export.py
cp assets/light.png out/light.png
make web check
```

O modo de comparação aparece quando há renders em out. Para recalcular a iluminação, gerar os renders e reconstruir o HTML com o comparador, executa

```sh
make
make references
make check
python3 package.py --player
```

A opção `make master` usa ImageMagick e os scripts de autoria para gerar uma nova cena em out/Casa.blend. Para exportá-la usa `make BLEND=out/Casa.blend`. Esta operação recria a cena procedural de origem sem as edições manuais feitas posteriormente no Blender.

## Limites

A transferência pressupõe as camadas UV Atlas e Detail, cores Base por vértice, materiais com o atributo slot e imagens incorporadas preparadas para esta cena. O filtro de iluminação espera ilhas retangulares com margens de dois píxeis. Alterações de geometria podem exigir alterações às colisões, às UV e um novo bake. A iluminação e a porta são estáticas. A vegetação exterior é um fundo. Uma nova execução do Cycles pode produzir diferenças de amostragem.
