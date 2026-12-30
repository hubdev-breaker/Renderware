# Renderware 3.22 · Compilador, motor e inspetor independentes

[Descarregar as duas cenas](https://github.com/hubdev-breaker/Renderware/archive/refs/heads/download/3.22.zip) · [Projeto completo](https://github.com/hubdev-breaker/Renderware/archive/refs/heads/release/3.22.zip) · [Versão 3.21](https://github.com/hubdev-breaker/Renderware/tree/release/3.21)

Extrai o ZIP, abre `index.html` e escolhe **Casa** ou **Áurea**. Mantém as subpastas de `dist/` junto dos HTML. O leitor usa WebGL 2 e os recursos da pasta extraída.

## O que mudou na 3.22

O compilador pode gerar os dados sem instalar o leitor. O motor desenha sem conhecer o DOM. O leitor liga os controlos e a navegação ao motor. O inspetor é opcional e só pede alterações através de comandos. O estado da cena, o histórico, o transporte de luz e os recursos gráficos ficam no motor.

- [Como começar a programar](docs/PROGRAMMING.md) · [Migração da 3.21](docs/COMPATIBILITY.md)
- [Responsabilidades](docs/ARCHITECTURE.md) · [Dependências permitidas](docs/DEPENDENCIES.md)
- [Contratos de dados e comandos](docs/CONTRACT.md) · [Materiais e conteúdo procedural](docs/MATERIALS.md)
- [Testes de isolamento, fidelidade e desempenho](docs/BENCHMARKS.md) · [Medições](docs/regression322.json)

Para experimentar as duas apresentações sobre o mesmo ficheiro de cena, instala as dependências indicadas no guia e executa na raiz do projeto completo.

```sh
python3 restore.py
python3 compile.py examples/fixture/scene.json build/unit.json --data-only --size 256 --spp 4
python3 -m distribution.bundle build/unit.json build/unit.html
python3 -m distribution.bundle build/unit.json build/viewer.html --no-inspector
make audit
```

Usa `make check` para a bateria alargada com Blender, Node e Mesa. A comparação com a 3.21 exige também os dados de controlo indicados no relatório. As medições das versões anteriores permanecem abaixo para consulta.


### Se a cena não abrir

O carregador indica a fase em curso. Se uma parte não chegar ou estiver corrompida, repete a leitura uma vez. **Tentar novamente** recarrega a página. **Abrir em Light** reduz a resolução e pede um contexto sem antialiasing. Recarregar descarta edições que ainda não foram exportadas. Se o navegador bloquear o acesso às subpastas de um ficheiro local, usa o HTML portátil ou serve a pasta por HTTP.

A edição distribuída por pastas transfere a geometria em blocos, descodifica uma imagem de cada vez e adia os mapas de inspeção, referências, laboratório e perfis alternativos. Na 3.21, em Medium, a soma dos ficheiros pedidos até à primeira imagem passou de 71,61 para 47,16 MB na Áurea e de 62,94 para 43,26 MB na Casa. São bytes sem compressão HTTP, medidos na simulação. O mapa solar sem contribuição da Áurea passou de 4096² para 1 × 1. A versão portátil contém todos os dados no próprio HTML e lê cada secção quando faz falta.

Verificámos a falha de arranque da 3.20 suprimindo o primeiro segmento, o que provoca um erro no JSON antes do tratamento de erros. O teste da 3.21 inclui falha persistente, repetição, corrupção do mesmo tamanho, falha na descodificação, limites de textura, erro de memória e perda do contexto WebGL. O DOM e as falhas de GPU foram simulados. Falta identificar a causa concreta no Windows e no Android com os dispositivos afetados.

## Escolher e comparar

A **pré-híbrida** está selecionada quando entras pela primeira vez. Podes mudar no menu, durante a navegação ou no visor. **B** alterna a seleção. **Cenas** leva a escolha para o menu. Um link com `?gi=hybrid` abre a híbrida diretamente. A preferência de qualidade Light, Medium ou Maximum é independente.

| O que vês | O que acontece |
| --- | --- |
| GI fixa | A pré-híbrida mantém a iluminação indireta original. Estima a alteração direta e atualiza reflexos locais. |
| Híbrida pronta · bake | A cena está intacta. Os dois modos mostram exatamente a mesma imagem e dispensam o cálculo adicional. |
| Prévia direta | Durante o arrasto, as transformações e a estimativa direta respondem de imediato. A seleção mantém-se. |
| A calcular GI | Ao confirmar a edição, o Worker calcula em segundo plano a nova visibilidade e três ressaltos difusos. |
| GI híbrida ativa | A correção já está aplicada. Quando o contador de sondas desaparecer, os reflexos também estão prontos. |
| GI indisponível · prévia | O cálculo falhou. Mantém-se apenas a prévia. |

Para ver a diferença, entra na **Casa**, abre **Visor → Objetos**, seleciona **Poltrona** e remove-a. Observa o tapete. Fecha o visor e troca o modo com **B** sem mudar de posição. Na **Áurea**, experimenta alterar a cor da luz **Baie** e observa o reflexo no mármore.

Em [Iluminação · teste A/B](docs/gi/index.html) escolhe uma das cinco edições e arrasta a divisória. Podes comparar o Cycles, os dois modos atuais e o histórico 3.20. O botão abaixo da tabela indica qual dos modos atuais abre a mesma edição na cena 3D. O enquadramento no dispositivo depende da proporção do ecrã.

[Poltrona removida · pré-híbrida](docs/gi/Casa-remove-pre.png) · [Híbrida](docs/gi/Casa-remove-new.png) · [Cycles](docs/gi/Casa-remove-ref.png)

## Operar o visor

Abre **◎ Visor** ou carrega em **V**. Seleciona em **Objetos**, **Luzes** ou **Sondas** na lista do inspetor. O ponto central orienta a câmara. Olhar ou tocar no cenário mantém a seleção. O cartão identifica todos os materiais usados pela malha. Rugosidade, metal e cor são os parâmetros de referência, antes da variação por texel.

| Ação | Controlo |
| --- | --- |
| Identificar | **◎** centra a câmara. **Contorno e malha** destaca os triângulos visíveis do objeto. O **×** junto à lista limpa a seleção. |
| Isolar a iluminação | **Só luz** aplica o mesmo cinzento difuso a toda a cena, com normais geométricas, preservando a cor da iluminação. |
| Mover | **1** ou **Mover**. Arrasta X, Y ou Z no mundo. O centro desloca a seleção no plano da vista. |
| Rodar | **2** ou **Rodar**. Arrasta o anel colorido. Os campos indicam graus na ordem de Euler XYZ. |
| Ajustar a escala | **3** ou **Escala**. Nos objetos, cada eixo é local. O centro mantém as proporções. Nas luzes há largura e altura em metros. Nas sondas há raio. |
| Afinar | Introduz o valor exato nos campos. Carrega em **Livre** para alternar o encaixe ou mantém Shift durante o gesto. O encaixe usa 5 cm, 15° ou 0,1×. |
| Direcionar a luz | Seleciona a luz e usa **Rodar**. A linha tracejada indica a direção. |
| Voltar atrás | Esc cancela o arrasto ativo. **↶ ↷** percorrem até 40 edições. **⟲** repõe a cena. |
| Guardar | **⇩** exporta o JSON de edição. **⇧** importa-o na mesma cena. Ficheiros de iluminação da versão 1 continuam a abrir. |

A seleção trabalha por malha exportada. Peças unidas no Blender movem-se em conjunto. O centro de edição é o centro dos limites da geometria, com uma linha de ligação quando o painel cobre o ponto. No telemóvel, desliza os canais na horizontal e recolhe o painel com **⌄** para usar o controlo de movimento.

O visor mantém as alterações ao fechar. Exporta o JSON antes de recarregar a página. É possível adicionar e remover luzes de área e sondas até ao limite de 24 de cada tipo, incluindo remover a última. A luz nova nasce 1,35 m à frente da câmara. O sol, os materiais emissivos e a geometria das luminárias são independentes das luzes de área.

## Ler a influência de uma sonda

**Sondas** abre o mapa de influência. Cinzento indica contribuição nula ou residual da sonda escolhida. À medida que o peso aumenta, o mapa passa por ciano, verde, amarelo e vermelho. A leitura ao centro mede o peso da sonda selecionada sem trocar de sonda. **Volume** mostra os círculos de alcance do campo editável e a caixa tracejada usada para corrigir a paralaxe. **Influência** alterna entre mapa e cena.

A percentagem representa o peso no reflexo base. O visor multiplica a quota entre as sondas pela fração que resta depois da oclusão e da substituição por reflexo planar. Por exemplo, uma quota de 60% com 50% de campo dá 30%. A leitura mede a mistura antes da resposta do material, da camada de verniz e da transformação de cor. Não mede a percentagem de luminosidade final. Na Casa, as superfícies de panorama local são identificadas separadamente.

Sem edição das sondas, o cálculo respeita a grelha e os pesos do perfil escolhido. Mudar a distribuição ou o raio ativa a ponderação por distância e volume. Recapturar por si só preserva o modo de mistura. Os restantes canais isolam albedo, normais no mundo, rugosidade, luz direta e indireta. As camadas de luz de diagnóstico da Casa conservam a resolução do cache anterior de 1024².

[Contorno na Áurea](docs/visor/contorno.png) · [Só luz na Casa](docs/visor/luz.png) · [Só luz com uma luz de área editada na Áurea](docs/visor/hibrida.png)

## Prévia e bake final

Na híbrida, o motor de iluminação funciona com o visor fechado. Um Web Worker calcula o transporte diferencial depois de confirmar a edição. O compilador guarda posição, normal, refletância difusa e iluminação original por amostra numa página de 320 × 320 e, se necessário, noutra de 160 × 160. O cálculo usa grupos de amostras próximos com normais compatíveis. Para cada grupo, 32 direções distribuídas pelo cosseno aproximam as trocas de energia com a primeira superfície visível.

As normais dos grupos são normalizadas antes de avaliar ligações entre superfícies. Os raios de sombra terminam nas amostras do retângulo emissor. Ao mover ou remover um objeto, o motor reutiliza apenas os caminhos cuja trajetória fica fora do volume que inclui as duas posições e as células afetadas. Os restantes são recalculados. A resposta à cor e à potência é linear.

As diferenças direta e indireta chegam à GPU em camadas de uma textura RGBA16F de 3,125 MiB. A interpolação linear conserva diferenças positivas e negativas sem os degraus do formato de 8 bits. Uma edição posterior invalida resultados pendentes. O motor mantém no máximo um pedido em execução e o mais recente em espera.

Nas sondas fixas, a híbrida preserva a radiância filtrada por GGX e soma apenas a diferença estimada. Uma alteração de luz usa uma passagem por face. Para uma alteração geométrica, a primeira captura guarda a face original e as seguintes reutilizam-na até mudar a resolução do bake. As sondas deslocadas usam capturas absolutas. As faces têm 64², 96² e 128² amostras em Light, Medium e Maximum. O filtro combina faces vizinhas junto às arestas do cubo em radiância linear. Durante o movimento, o leitor envia uma face por fotograma. Com a imagem parada pode enviar até três em Medium e duas em Maximum, verificando o orçamento de submissão de 2 ms entre faces. Este limite de CPU não mede o trabalho na GPU. O leitor só publica o conjunto completo. As capturas ficam em pausa nos canais direto e indireto.

O reflexo planar inclui os emissores de área que o raio encontra antes da superfície. O sombreamento dos metais aproxima a energia dispersa várias vezes pelas microfacetas. Para diminuir o escurecimento de pequenas molduras, a oclusão dos reflexos perde peso junto da própria superfície e usa uma estimativa mais difusa em direções bloqueadas.

A resolução dos recetores, o volume de oclusão discreto, a amostragem dos emissores e o número limitado de ressaltos podem deixar sombras residuais, fugas de luz, diferenças de brilho e reflexos imprecisos. A reconstrução especular em tempo real usa mipmaps. O bake final é necessário para recalcular os caminhos completos e a filtragem GGX. As colisões e o plano de reflexão continuam definidos pelo manifesto.

Para aplicar o JSON exportado, restaura primeiro os dados na raiz do projeto completo. Usa o manifesto da cena editada. O exemplo mostra duas alternativas para a Casa.

```sh
python3 restore.py
python3 compile.py examples/atrium/scene.json build/Casa-editada.html --rig Casa-visor.json --selective --spp 32
python3 compile.py examples/atrium/scene.json build/Casa-completa.html --rig Casa-visor.json --size 4096 --spp 32
```

Com `--selective`, o compilador verifica a assinatura e os ficheiros do cache original e mantém a resolução guardada. Um cache inválido interrompe a compilação. Para a Áurea usa `examples/aurea/scene.json`. Não combines `--cached` com `--rig`.

| Mudança | Trabalho de iluminação |
| --- | --- |
| Raio, limites, remoção ou reordenação de sondas | Reutiliza as capturas pela posição e atualiza a distribuição. |
| Sonda deslocada ou acrescentada | Calcula a radiância e o pré-filtro GGX das novas posições. |
| Luz de área | Recalcula luz direta, indireta e capturas. Preserva o campo de distâncias e a visibilidade solar. |
| Malha transformada ou removida | Refaz o transporte completo para incluir sombras e reflexos distantes. |

As edições usam uma pasta temporária, mantendo o Blender e o cache de origem intactos. O modo sem `--selective` permite escolher uma resolução nova. A reconstrução do HTML final continua a empacotar a cena inteira.

## Resultados da 3.21

### Referências e qualidade

As dez edições usam as mesmas 12 referências Cycles a 256 amostras por píxel da 3.20. O [comparador](docs/gi/index.html) permite ver as imagens da Casa e da Áurea com luz desligada, cor alterada, luz deslocada, objeto deslocado e objeto removido. Os shaders foram executados em Mesa GLES, Medium, 384 × 256, com as sondas atualizadas.

| Erro médio RGB em 255 ↓ | Pré-híbrida 3.21 | Híbrida 3.20 | Híbrida 3.21 |
| --- | ---: | ---: | ---: |
| Imagem final | 10,59 | 9,02 | 8,91 |
| Variação causada pela edição | 7,25 | 3,63 | 3,57 |

A primeira linha compara a imagem final com o Cycles. A segunda compara a alteração face à imagem original de cada motor. A imagem final melhorou em oito casos face à 3.20. As exceções foram deslocar a luz e retirar o cadeirão na Áurea. O erro da variação melhorou em cinco casos face à 3.20 e nos dez face à pré-híbrida atual.

Também utilizámos [26 vistas sem alterações](docs/gi/static.json) com referências Cycles a 96 amostras por píxel. Sem MSAA, o erro médio subiu de 9,6485 para 9,6645. A semelhança estrutural média subiu de 0,6820 para 0,6836, com melhoria em 19 vistas. Com MSAA 4× o erro passou de 10,2577 para 10,3021. A qualidade estática ainda depende da vista.

| Canto do corredor · 451 × 768 | 3.20 | 3.21 | Cycles a 192 amostras |
| --- | --- | --- | --- |
| Imagem | [Anterior](docs/gi/render320-portrait.png) | [Atual](docs/gi/render321-portrait.png) | [Referência nova](docs/gi/cycles-portrait.png) |
| Só luz | [Anterior](docs/gi/light320-portrait.png) | [Atual](docs/gi/light321-portrait.png) | — |

Na captura de teste, o contraste das manchas já era visível no passe Só luz. Na imagem completa, a variação local caiu 37% na parede esquerda, 43% na direita e 22% no teto. A [medição](docs/gi/portrait.json) usa o desvio padrão da diferença entre duas gaussianas de 2 e 11 píxeis aplicadas à luminância apresentada. Inclui variações de textura e penumbra. A faixa de sombra na junta continua mais escura do que no Cycles. A nova reconstrução multiescala opera no compilador sobre a irradiância linear. Uma leitura do atlas substitui as cinco leituras anteriores por fragmento.

### Oclusão e reflexos

Cada célula de 4,2 cm destas cenas guarda oito bits de ocupação. A visibilidade direta usa subcélulas de 2,1 cm e salta espaço livre com um limite conservador da distância. As trocas indiretas continuam a usar a grelha base. A [comparação com a geometria no Blender](docs/gi/rays.json) usa um em cada 13 raios elegíveis por emissor, com afastamento de 1 mm nas extremidades.

| Visibilidade binária | Raios | Erro 3.20 | Erro 3.21 |
| --- | ---: | ---: | ---: |
| Casa | 141 866 | 7,55% | 4,22% |
| Áurea | 111 276 | 10,75% | 8,59% |
| Conjunto | 253 142 | 8,96% | 6,14% |

Ainda há 10 552 fugas e 4 992 bloqueios indevidos. A comparação abrange a geometria original sob várias luzes, incluindo uma luz deslocada. O teste da imagem inclui também as alterações geométricas.

No [teste angular](tests/angular.py) de uma função conhecida que atravessa a fronteira entre duas faces, o erro médio absoluto passou de 0,012365 para 0,009467 em Medium e para 0,009072 em Maximum. O teste isola o filtro GLSL com rugosidade de 0,04. A precisão da radiância real continua dependente da posição das sondas, das caixas de paralaxe e dos objetos visíveis a partir das sondas. O custo máximo do conjunto de capturas RGBA8 com mipmaps sobe de cerca de 3 MiB em Light para 6,75 MiB em Medium e 12 MiB em Maximum. A referência temporária de objetos pode ocupar mais 2,25, 5,06 ou 9 MiB. A alocação é feita ao usar as capturas.

### Desempenho

O [registo de tempos](docs/gi/benchmark.json) separa a preparação e a execução. Duas medições por versão em ordem ABBA no Node, com um solucionador por cena. A 3.21 antecipa o cálculo do grafo num Worker quando a híbrida está selecionada e o navegador tem disponibilidade. A primeira edição pode esperar se a preparação ainda estiver em curso.

| Cálculo em ms | Casa 3.20 | Casa 3.21 | Áurea 3.20 | Áurea 3.21 |
| --- | ---: | ---: | ---: | ---: |
| Preparação separada | — | 1 275,5 | — | 647,5 |
| Desligar a luz | 1 966 | 289 | 1 035 | 304,5 |
| Alterar a cor | 119,5 | 94 | 109 | 149 |
| Deslocar a luz | 346,5 | 350,5 | 296 | 227,5 |
| Mover a poltrona | 1 561 | 1 667,5 | 845,5 | 1 007,5 |
| Remover a poltrona | 827 | 930,5 | 670 | 818 |

O tempo médio por edição passou de 777,55 para 583,80 ms com o grafo já preparado. Incluindo a preparação, ficou em 776,10 ms. A geometria fina tem um custo visível ao mover ou retirar uma malha. Estas medições excluem a transferência e o tempo de captura das sondas.

| Variação mediana emparelhada do tempo por fotograma | Casa | Áurea |
| --- | ---: | ---: |
| Cena original · 3.21 face à 3.20 | −5,69% | −1,70% |
| Luz deslocada · híbrida face à pré-híbrida 3.21 | −19,17% | −20,37% |

Usámos Mesa GLES por software com quatro threads, Medium, 384 × 256, seis pares de aquecimento e 20 pares alternados. A segunda linha compara modos dentro da 3.21 depois da atualização. Faltam medições em GPU de Windows e Android, incluindo a latência entre o gesto e o último reflexo atualizado.

### Repetir os testes históricos da 3.21

Depois de restaurar os ficheiros, as pastas de controlo devem conter os HTML autónomos anteriores e o respetivo diretório de código. O teste das sombras lê os dados preparados pelo comparador. As duas opções de empacotamento abaixo guardam a versão com subpastas e a versão portátil separadamente.

```sh
python3 restore.py
python3 compile.py examples/atrium/scene.json /tmp/rw321/Casa.html --cached
python3 compile.py examples/aurea/scene.json /tmp/rw321/Aurea.html --cached
for scene in Casa Aurea; do
  python3 -m distribution.web_package "/tmp/rw321/$scene.html" dist
  python3 -m distribution.web_package "/tmp/rw321/$scene.html" /tmp/portable --portable
done
python3 tests/compare.py /tmp/estudo /tmp/rw321 ../controlo-320
python3 tests/sweep.py /tmp/regressao ../controlo-319 ../controlo-320 /tmp/rw321
node tests/visibility.cjs /tmp/estudo ../controlo-320
blender -b --python-exit-code 1 -P tests/visibility.py -- /tmp/estudo
CORNER=1 SPP=192 blender -b examples/atrium/scene.blend --python-exit-code 1 -P tests/cycles_edits.py -- /tmp/estudo
python3 tests/stains.py ../controlo-320/Casa.html /tmp/rw321/Casa.html /tmp/estudo
python3 tests/angular.py ../controlo-320/Casa.html /tmp/rw321/Casa.html
python3 tests/benchmark.py /tmp/estudo /tmp/rw321 ../controlo-320
node tests/lighting.cjs
node tests/bundle.cjs
node tests/bundle.cjs --faults
PORTABLE=/tmp/portable node tests/bundle.cjs
python3 tests/package.py /tmp/rw321 dist /tmp/portable
node tests/gallery.cjs
```

### Superfícies e validação

Os bakes novos mantêm os passes em float32 durante o tratamento, filtram segundo a variância e codificam HDR em RGB8 com uma curva logarítmica mais precisa nas sombras. A distribuição incluída reutiliza o transporte 3.15, aplica reconstrução em luz linear e reconcilia 24 pares de arestas côncavas da Casa. Preserva o contraste de fronteiras de iluminação fortes. Não foram calculados novos percursos de luz para os dois exemplos completos.

Os acabamentos usam quatro mapas periódicos procedurais de 256², independentes da cor. Os canais guardam as duas componentes da inclinação, a variação da rugosidade e a micro-oclusão. A madeira usa as UV originais. O couro, o revestimento mineral e os tecidos usam projeção espacial. Os parâmetros continuam a ser aproximações artísticas. Os mapas de normais e metal/rugosidade já fornecidos pelo autor têm um caminho separado.

[Canais da Áurea](docs/visor/canais.jpg) · [Comparação do canto da Casa](docs/visor/canto.jpg) · [Código da medição](tests/corner.py)

No teste histórico da 3.15 em Light, 691 × 1374, a diferença entre as médias RGB de duas faixas a 3–8 píxeis da junta desceu de 12,48 para 5,91 em 255. A medida descreve apenas esta junta. A comparação usa Mesa GLES e não mede a qualidade num dispositivo Android.

O teste `node tests/visor.cjs` usa controlos e GPU simulados para verificar a seleção pelo inspetor, os oito canais, o arrasto, os anéis, os materiais, a escala, o histórico, a importação e a remoção até zero. `python3 tests/rebake.py` confirma a posição e as dimensões de uma malha após recompilar no Blender, a alteração do mapa e a integridade do cache original. Verifica também os caminhos seletivos. Executa `node tests/hybrid.cjs`, `node tests/bundle.cjs` e `node tests/visor.cjs` na distribuição dividida antes de `make`. Os testes `tests/isolation.py` e `tests/alternate.py` exercitam o compilador e GLES com cenas independentes. Para a medição de canto usa `python3 tests/corner.py dist/Casa.html resultado` depois de `make`.

## Compilação

Para recompilar, executa primeiro `python3 restore.py` na raiz. Este comando junta os ficheiros grandes dos exemplos e verifica a sua integridade. O comando `make` cria os dois HTML autónomos em `build/` e publica as versões por partes em `dist/`. A compilação parte de um manifesto e de uma cena Blender. O resultado é um único HTML com malhas, dados de iluminação, shaders e controlos. Abre o HTML diretamente num navegador com WebGL 2.

- **[Áurea](dist/Aurea.html)** é o salão modelado a partir da fotografia. O seletor oferece dez vistas.
- **[Casa](dist/Casa.html)** mantém as dezasseis câmaras anteriores, o laboratório de materiais, os objetos locais e as comparações com Cycles.
- **[Revisão de arte](docs/review/index.html)** permite alternar entre a versão anterior, uma captura calculada só com sondas e uma fotografia local. As ampliações usam os dados do HTML.
- **[Regressão](docs/regression.json)** e **[teste de isolamento](docs/isolation.log)** registam a verificação técnica.

## Materiais da 3.15

Em [Comparar materiais](docs/surfaces/index.html), arrasta a divisória para comparar a mesma câmara nas duas versões. Os modos Cor e Luz isolam a origem das manchas no canto da Casa. A [medição](docs/surfaces/comparison.json) conta os píxeis com média RGB inferior a 15 em 255, entre as colunas 570–659 e linhas 100–269 da imagem de 960 × 640. O recorte inclui sombras naturais.

- Na Casa, 60 juntas das faces inferiores das sancas passaram a usar meia-esquadria. O mapa de produção recebeu luz extrapolada de cada perfil nos extremos anteriormente sobrepostos e um acerto em 20 juntas verticais. Esta transferência local conserva os restantes mapas da versão anterior. Uma compilação sem cache calcula nova iluminação. Os ficheiros de textura originais mantêm-se.
- Na Áurea, o tecido, as guarnições e os apoios foram revistos. O teste de contacto procura interseções dos assentos com outros objetos, exceto o pavimento e a cercadura. Entre componentes estofados, calcula uma aproximação da compressão através das distâncias dos vértices à superfície mais próxima. A tolerância de 6 mm neste exemplo permite o contacto entre almofadas. Uma interseção no interior de um triângulo pode escapar à estimativa.
- A opção de apresentação `render.triplanar` associa um índice de material à escala espacial. Por exemplo, `{"3": 1.83}` aplica 1,83 repetições por metro. As três projeções espelhadas misturam-se segundo a normal. Usa em texturas sem orientação obrigatória, como couro. A madeira conserva as UV originais. O modo não aceita mapas de normais tangentes. O transporte difuso e as sondas conservam a projeção calculada na compilação.
- Em Blender, a propriedade de material `surfaceDetail` aceita quatro números, por exemplo `[286.0, 1.06, 0.42, 0.18]`. O primeiro indica a frequência dos fios por metro até 1000, ou zero para grão mineral. Os restantes regulam contraste de 0 a 2, relevo e brilho rasante de 0 a 1. O shader ajusta a cor, a normal e a rugosidade e filtra as fibras finas com a distância. É um acabamento procedural de apresentação. O Cycles não interpreta esta propriedade. O cortinado claro ainda é opaco.

## Utilização

Abre `index.html` e escolhe **Casa** ou **Áurea**. Dentro de cada visor, **‹ Cenas** regressa à galeria. A opção de regresso só aparece ao entrar pela galeria. Os dois HTML também podem ser abertos diretamente.

Arrasta para olhar. Usa WASD ou o círculo tátil para andar e Q/E ou as setas verticais para alterar a altura. R regressa à primeira câmara. T inicia o percurso, quando existe. H ou o botão circular no canto inferior direito oculta os controlos. As teclas 1, 2 e 3 selecionam a qualidade. G ativa o atlas adaptativo e P mostra o contador de fotogramas. **Comparar** sobrepõe o render Cycles da vista selecionada ou da posição mais próxima para a qual existe referência. Usa o divisor central. **Só bake** isola a luz difusa total, direta ou indireta.

## Compilação

Testado em Linux com Blender 4.3.2, Python 3.12, NumPy, SciPy, Pillow e g++ com C++17 e OpenMP. Os testes usam Node e bibliotecas EGL/GLES 3 do Mesa. O teste opcional em navegador exige Chromium e Playwright. O player é autónomo.

```sh
python3 -m pip install -r requirements.txt
python3 compile.py examples/fixture/scene.json build/unit.html --size 256 --spp 4
python3 compile.py examples/aurea/scene.json build/Aurea.html --cached
python3 compile.py examples/atrium/scene.json build/Casa.html --cached
make check
```

Sem `--cached`, a compilação calcula de novo a iluminação e substitui os ficheiros em `transport/` junto do manifesto. Usa uma pasta por cena. Para reproduzir o cálculo do salão, usa `--size 4096 --spp 16` sem `--cached`. Este passo demora vários minutos em CPU. O argumento de tamanho define o atlas em Medium e Maximum. Light utiliza metade da resolução em cada eixo.

A opção `--cached` verifica o ficheiro Blender, as opções de transporte, os materiais auxiliares e o conteúdo de cada mapa. Uma inconsistência interrompe a compilação e conserva o HTML anterior. Alterações às câmaras e ao percurso permitem reaproveitar os mapas. Após mudar o algoritmo de iluminação, gera um novo transporte. O código do compilador não faz parte da assinatura. A Casa conserva o transporte 3.13 com correções locais nos mapas das sancas e juntas da parede. Recalcular a partir da cena composta usa a nova grelha de sondas e o novo filtro, logo pode alterar a imagem.

## Superfícies e reflexos

O manifesto aceita uma secção opcional `"render": {"detail": 1.0, "reflectionPlane": 0.0}`. As duas opções são independentes e não exigem recalcular a iluminação.

- `detail` controla o grão procedural contínuo em coordenadas do mundo, de 0 a 2. A rugosidade regula a intensidade e a dimensão do píxel limita os pormenores finos. A modulação aplica-se às superfícies principais não emissivas. Os motivos decorativos mantêm as suas UVs. Imagens externas que já tenham descontinuidades precisam de preparação própria.
- `reflectionPlane` define a altura Z de um plano horizontal em metros. Medium e Maximum usam uma segunda vista espelhada, com recorte e filtragem por rugosidade. A imagem auxiliar mede até 1024 px no maior eixo. A superfície deve estar a menos de 4 mm do plano e ter uma normal quase vertical. Light, o modo de luz difusa isolada e as vistas abaixo do plano dispensam esta passagem. Os restantes materiais usam as sondas. A passagem extra tem um custo que ainda não foi medido em GPU física. Não há recursão. A cena de exemplo usa esta opção no pavimento.
- Ao calcular novos mapas, o compilador iguala a irradiância nas arestas com a mesma geometria, normais e material, separadas no atlas de iluminação. Arestas duras e páginas independentes ficam de fora.

## Adicionar uma cena

Para compilar apenas os dados são necessários `compile.py`, `compiler/`, `contracts/`, as dependências de compilação, um ficheiro Blender estático com materiais de nós e um manifesto como este. A publicação web usa ainda `distribution/`, `runtime/`, `player/` e, por opção, `tools/inspector/`. A ordem de `views` define a vista inicial. As imagens de textura ficam empacotadas no Blender. Só abras projetos de autoria fidedigna.

```json
{
  "source": "modelo.blend",
  "title": "Estudo",
  "views": [{"label":"Geral","pose":[0,-4,1.45,0,-0.15]}]
}
```

O referencial usa metros, Z para cima e +Y à frente. Cada pose contém x, y, z, rotação horizontal e inclinação em radianos. Pode incluir três valores adicionais, a distância focal em píxeis e o centro ótico x e y num sensor virtual de 1536 × 1024. As imagens de comparação são PNG em 3:2 na chave opcional `reference` de cada vista. Atualiza essas imagens quando mudares a câmara ou a geometria. Os shaders não as recebem.

- **Malha e UV** — Por omissão, o importador prepara as malhas em memória, preserva o canal de detalhe e cria o atlas de luz por projeção automática. Para fornecer UVs próprias usa `transport.unwrap=false`, uma camada `Atlas` global sem sobreposições, margem de pelo menos três texels por lado e `Detail` para texturas. A validade das ilhas e a ausência de sobreposições nas UVs de autoria são responsabilidade da cena.
- **Superfícies** — Principled BSDF constante, cor por imagem, relevo simples com a mesma imagem, ou textura de rugosidade no verde e metal no azul com mapa de normais tangente. Suporta emissão constante. Os canais avançados de Principled são aproximações. Uma tabela explícita de materiais pode representar grafos preparados fora do importador. Nesse modo os materiais declaram o índice `slot`. O limite do atributo é 256. A compilação do shader pode atingir limites inferiores conforme o dispositivo.
- **Iluminação** — Até um Sol, áreas retangulares ou quadradas, fontes pontuais e focos. Os dois últimos entram no cálculo difuso de Cycles. A grelha automática de sondas pode ser configurada com `transport.grid` e `height`, até 24 sondas num plano horizontal. `ambient` define a radiância RGB linear em direções sem intersecção. A grelha não sabe se está dentro de um objeto. Confere a colocação em cenas densas. O campo GGX tem até 20 níveis de rugosidade.
- **Navegação opcional** — `bounds` contém pares mínimo/máximo por eixo. Cada entrada em `boxes` contém os limites x e y e o raio de afastamento. Um disco usa um retângulo de área zero. Em `ceilings`, o último valor é a altura limite. Cada amostra de `route` começa pelo instante em segundos seguido da pose de cinco valores. Os percursos são de autoria e não passam pelo resolvedor de colisão. Os portais opcionais aplicam uma regra de oclusão por semiplano a grupos declarados no manifesto.
- **Página local opcional** — Uma cena pode preparar uma segunda UV de transporte em objetos com a propriedade `localAtlas`, tabela em `resources["local.json"]`, posição `transport.localProbe` e câmara Blender para a panorâmica. O recetor usa o primeiro material da página. Os objetos transmissivos usam malhas fechadas com um material por objeto e ilhas contidas numa faixa de 508 texels. O conteúdo tem dois mapas difusos de 1024², panorama, pirâmide GGX e espessura. O laboratório HTML opcional fica em `resources["lab.html"]`.

## Limites e verificação

O suporte é para malhas estáticas e para o subconjunto descrito. O projeto não importa automaticamente todos os grafos Blender, animações, instâncias nem mundos de grande escala. O plano distante está a cerca de 30 m. A iluminação difusa é estática. As sondas aproximam a radiância especular. Reflexos entre objetos próximos, transparência, penumbras e detalhes de tecido continuam a diferir do Cycles.

O ensaio em diretoria isolada recompila a cena de controlo sem as duas demonstrações. Compara o HTML da cache com o original, desenha doze variantes e injeta uma falha na cache para confirmar que o HTML se mantém. `tests/render.py` lê diretamente a carga do HTML e executa os programas GLSL em Mesa GLES 3. Os testes de regressão usam o modo sem MSAA. A galeria usa quatro amostras por píxel, tal como se pode pedir ao teste com `MSAA=4`. O navegador escolhe o número de amostras disponível ao criar o contexto WebGL 2. A verificação não mede o desempenho de uma GPU física e não certifica o comportamento do navegador ou de um telefone Android. `tests/web.cjs` é um teste adicional para um ambiente com Chromium e Playwright.

A comparação histórica da 3.14 com a 3.13 usa 16 câmaras a 540 × 360 com os mapas existentes da Casa. Medium e Maximum repetiram os píxeis nas 16 vistas de cada perfil. Light mudou em todas, com diferença média absoluta de 2,919 níveis RGB em 255 e máximo local de 193. A versão anterior projetava pares de fontes alinhadas por eixo. Light passou a usar a grelha de radiância genérica. Falta medir o impacto de desempenho desta troca.

## Autoria de Áurea

O ficheiro `examples/aurea/salon.blend` inclui as malhas e o atlas de acabamentos gerado por IA para a cena. A fotografia fornecida fica excluída do repositório público. O script de autoria reconstrói a geometria e as luzes. O [inventário de triângulos](docs/geometry.json) agrupa cada conjunto de peças. Para gerar uma nova referência a partir do .blend, executa os comandos seguintes dentro da pasta do exemplo.

```sh
mkdir -p out
g++ -shared -fPIC -fopenmp -O3 resolve.cpp -o out/resolve.so
REF_SPP=32 blender -b salon.blend --python-exit-code 1 -P reference.py -P resolve.py
cp out/0-cycles.png salon.png
```

Para refazer a modelação a partir dos parâmetros, corre `blender -b --python-exit-code 1 -P author.py` nessa pasta. Esse comando substitui o .blend do exemplo e exige uma nova compilação sem cache.


## Testes da revisão 3.15

- [Diferenças da Casa face à 3.14](docs/regression315.json) em 16 câmaras e três perfis. As mudanças de aspeto do couro, do estuque e das juntas são intencionais. Para repetir a comparação, compila os dois pares de HTML autónomos. Depois, na raiz da versão atual, executa `python3 tests/finishes.py ../versao-anterior/dist` e `python3 tests/finish_check.py` para as oito comparações de materiais.

- [Regressão da Casa face à primeira 3.14](docs/regression314.json) em 16 câmaras por perfil. A comparação com a 3.13 está em [regression.json](docs/regression.json).
- [Contratos](docs/contracts.log) e [cena gerada para o teste](docs/alternate.log) com luz direcional, textura empacotada, escalas não uniformes e uma grelha de 1 × 3 sondas.
- [Galeria](docs/gallery.log) com testes de eventos em Node, DOM simulado e registo de comandos gráficos. Os testes visuais de [perfis](docs/profiles.json) executam os shaders em Mesa GLES. Um ensaio em navegador real requer Chromium e Playwright, com `node tests/web.cjs dist/Aurea.html dist/Casa.html`.
- [Contactos da Áurea](docs/contacts.json). O comando `make contacts` analisa componentes ligados por vértices, interseções e proximidade a 1 mm. A ligação geométrica não garante estabilidade física nem exclui interpenetrações.
- [Navegação](docs/motion.log) em 40 500 deslocamentos. A câmara volta a testar a posição após uma correção de colisão para não entrar num segundo obstáculo.
- [Reflexo](docs/reflection.json). `make gallery` gera as imagens a partir dos dois visores autónomos. `python3 tests/visual.py --check-only` compara os fotogramas guardados com e sem a vista espelhada.
