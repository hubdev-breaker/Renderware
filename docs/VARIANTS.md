# Reutilizar iluminação na 3.25

Uma sala com todas as fontes de luz, objetos e sondas pode mudar de origem e orientação. O que impede a reutilização direta de um bake é a mudança das relações entre as superfícies, os emissores e o exterior. A 3.24 permite guardar alterações a essas relações como uma correção independente.

| Alteração | Caminho | Trabalho necessário |
| --- | --- | --- |
| Deslocar a sala ou rodar o conjunto sobre Z | `frame` | Converter a câmara mundial para o referencial do bake. Zero mapas novos |
| Mudar a posição, rotação, escala ou visibilidade de um objeto existente | `variant` com `correction` | Atualizar a oclusão e o transporte difuso. Recapturar reflexos locais ao abrir |
| Editar luzes de área | Mesma via | Aplicar diferenças de potência, cor e visibilidade. Sem nova malha |
| Mudar apenas sondas | `variant` | Reavaliar influências e capturar sondas novas ou deslocadas. Sem cálculo difuso |
| Mudar a malha, UV, materiais, Sol independente ou ambiente, ou sair da grelha | Recompilar a cena de autoria | Um bake novo estabelece a referência física |

Uma cena já publicada continua a funcionar sem as novas chaves. O leitor da 3.23 desconhece os manifestos estendidos. Usa o publicador da versão que produziu os ficheiros.

## Teste imediato

Na distribuição, abre [Casa](../dist/Casa-move.html?view=2#menu) ou [Áurea](../dist/Aurea-move.html?view=0#menu). A poltrona da Casa está 48 cm mais longe no eixo Y local. Na Áurea o cadeirão moveu-se 45 cm em Y negativo. As duas variantes têm ainda outra origem e uma rotação de 62°. A câmara guardada acompanha a sala. A transformação do conjunto é invisível nessa vista.

As cenas originais arrancam em pré-híbrida. Só as edições guardadas com `variant` selecionam a híbrida por omissão. Usa `?gi=pre` ou `?gi=hybrid` para escolher explicitamente, ou **B** para alternar. Espera que deixe de aparecer o contador de sondas antes de comparar os reflexos. Repor recupera o estado publicado da variante. Usa a cena original para voltar à disposição inicial.

## Criar outra disposição

Com os dois manifestos compilados e a pasta `objects/` em `build/scenes/`, executa `make variants` para gerar os exemplos. A preparação offline usa Python, NumPy e Node 24. O pacote publicado é autónomo. Para trabalhar com outra cena, exporta a edição no visor dessa cena e passa o JSON com `--rig`.

```sh
python3 -m tools.variants build/scenes/Casa.rw build/scenes/Instancia.rw --origin 12 -5 3 --yaw 90
python3 -m tools.variants build/scenes/Instancia.rw build/scenes/Estudo.rw --rig examples/atrium/move.json
python3 -m distribution.web_package build/scenes/Estudo.rw build/site --portable
```

Os caminhos com o mesmo diretório partilham o armazenamento. Para exportar apenas os recursos necessários para outra máquina, usa `python3 -m assets build/scenes/Estudo.rw --copy outro/Estudo.rw`. Alterar só o referencial de uma variante preserva também a identidade da correção.

Com `--rig ... --live`, a aplicação calcula a diferença no primeiro arranque em modo híbrido. A preparação offline substitui o custo inicial do solver por leitura e descodificação de mais dados. Uma nova edição interativa volta a usar o worker. Regressar à disposição guardada permite retomar a correção anterior. As edições são absolutas relativamente ao bake, incluindo quando se fornece um novo rig sobre uma variante.

## Câmaras e aplicações externas

As funções de integração são as do [guia de programação](PROGRAMMING.md). Os pontos e os vetores usam os eixos do Blender. O manifesto define `origin` em unidades da cena e `yaw` em graus positivos à volta de Z. Os ângulos da câmara são radianos.

```js
const worldPose = engine.space.worldPose(view.pose);
engine.frameWorld({...view, pose: worldPose}, {dirty:true});

const lamp = engine.controls.scene.snapshot().lights[0];
const worldPosition = engine.space.worldPoint(lamp.p);
const worldNormal = engine.space.worldVector(lamp.normal);
const nextPosition = engine.space.localPoint(worldPosition);
```

`engine.frame(view)` mantém a câmara local. Não a transformes duas vezes. Existem também `localPose` e `localVector`. O visor, os pivôs, as células, as zonas das sondas, o plano de reflexo e as vistas da cena usam o mesmo espaço local. Cada sessão desenha uma cena. O motor não calcula o transporte de luz entre duas salas montadas lado a lado.

## Integridade e limites

- O identificador de `lighting` continua associado à disposição original e aos UV. Um `variant` identifica essa iluminação e os valores da edição. O registo `correction` identifica a variante, guarda o atlas esparso de diferenças em Float32 e, quando necessário, uma região de oclusão. As faces dos reflexos são calculadas no dispositivo.
- O publicador valida as posições dos vértices transformados contra a grelha, os pivôs, os nomes e as origens das luzes e sondas. Rejeita correções trocadas e dados truncados. Uma edição ao vivo que recorte as células de oclusão mostra **GI parcial · fora do volume**. Volta ao interior ou recompila.
- Usa a mesma unidade, orientação vertical e escala para o conjunto. Um Sol fixo no mundo, portas para uma cena vizinha ou mudanças do céu quebram a equivalência de uma rotação rígida. As alterações de escala locais usam a resolução de amostragem original.
- O solver estima visibilidade e três ressaltos difusos. Antes de cada ressalto limita a perda de energia à contribuição disponível em cada canal. O limite opera nas amostras, antes de filtrar e interpolar. Uma nova configuração para entrega final pode justificar uma referência Cycles e um novo bake.
- O volume e o grafo estático podem ser reutilizados. O recálculo interno inclui percursos pelo grafo e reconstrução do atlas de correção completo. O processo continua dependente do tamanho da cena. A geometria de colisão de autoria também não é regenerada por uma edição de iluminação.

Os resultados e os casos com regressão estão em [Verificação](BENCHMARKS.md).
