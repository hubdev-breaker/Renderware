# Renderware 3.20 · Iluminação na cena e no visor

[Descarregar as duas cenas](https://github.com/hubdev-breaker/Renderware/archive/refs/heads/download/3.20.zip) · [Projeto completo](https://github.com/hubdev-breaker/Renderware/archive/refs/heads/release/3.20.zip) · [Versão 3.19](https://github.com/hubdev-breaker/Renderware/tree/release/3.19)

Extrai o ZIP, abre `index.html` e escolhe **Casa** ou **Áurea**. Mantém as subpastas de `dist/` junto dos HTML. O leitor usa WebGL 2 e os recursos da pasta extraída.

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

Em [Iluminação · teste A/B](docs/gi/index.html) escolhe uma das cinco edições e arrasta a divisória. Podes comparar o Cycles, os dois modos atuais e o histórico 3.19. O botão abaixo da tabela indica qual dos modos atuais abre a mesma edição na cena 3D. O enquadramento no dispositivo depende da proporção do ecrã.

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

Nas sondas fixas, a híbrida preserva a radiância filtrada por GGX e soma apenas a diferença estimada. Uma alteração de luz usa uma passagem por face. Para uma alteração geométrica, a primeira captura guarda a face original e as seguintes reutilizam-na até mudar a resolução do bake. As sondas deslocadas usam capturas absolutas. O leitor atualiza uma face de 64 × 64 por fotograma e só publica o conjunto completo. As capturas ficam em pausa nos canais direto e indireto.

O reflexo planar inclui os emissores de área que o raio encontra antes da superfície. O sombreamento dos metais aproxima a energia dispersa várias vezes pelas microfacetas. Para diminuir o escurecimento de pequenas molduras, a oclusão dos reflexos perde peso junto da própria superfície e usa uma estimativa mais difusa em direções bloqueadas.

A resolução dos recetores, o volume de oclusão discreto, a amostragem dos emissores e o número limitado de ressaltos podem deixar sombras residuais, fugas de luz, diferenças de brilho e reflexos imprecisos. A reconstrução especular em tempo real usa mipmaps. O bake final é necessário para recalcular os caminhos completos e a filtragem GGX. As colisões e o plano de reflexão continuam definidos pelo manifesto.

Para aplicar o JSON exportado, restaura primeiro os dados na raiz do projeto completo. Usa o manifesto da cena editada. O exemplo mostra duas alternativas para a Casa.

```sh
python3 restore.py
python3 compile.py examples/atrium/scene.json dist/Casa-editada.html --rig Casa-visor.json --selective --spp 32
python3 compile.py examples/atrium/scene.json dist/Casa-completa.html --rig Casa-visor.json --size 4096 --spp 32
```

Com `--selective`, o compilador verifica a assinatura e os ficheiros do cache original e mantém a resolução guardada. Um cache inválido interrompe a compilação. Para a Áurea usa `examples/aurea/scene.json`. Não combines `--cached` com `--rig`.

| Mudança | Trabalho de iluminação |
| --- | --- |
| Raio, limites, remoção ou reordenação de sondas | Reutiliza as capturas pela posição e atualiza a distribuição. |
| Sonda deslocada ou acrescentada | Calcula a radiância e o pré-filtro GGX das novas posições. |
| Luz de área | Recalcula luz direta, indireta e capturas. Preserva o campo de distâncias e a visibilidade solar. |
| Malha transformada ou removida | Refaz o transporte completo para incluir sombras e reflexos distantes. |

As edições usam uma pasta temporária, mantendo o Blender e o cache de origem intactos. O modo sem `--selective` permite escolher uma resolução nova. A reconstrução do HTML final continua a empacotar a cena inteira.

## Resultados da 3.20

### Referência principal · Blender Cycles

A [comparação por edição](docs/gi/data.js) reutiliza as 12 imagens de referência calculadas no Cycles a 256 amostras por píxel. Mantivemos a câmara, a transformação de cor, a geometria e os [parâmetros dos testes](tests/edits.json). As duas cenas foram renderizadas de novo em Mesa GLES 3 com os shaders do leitor, a 384 × 256, Medium, sem MSAA, depois da atualização das sondas.

| Erro médio RGB em 255 ↓ | Pré-híbrida 3.20 | Híbrida 3.19 | Híbrida 3.20 |
| --- | ---: | ---: | ---: |
| Imagem final das dez edições | 10,60 | 10,39 | **9,02** |
| Resposta às mesmas edições | 7,26 | 4,88 | **3,63** |

A primeira medida compara os píxeis apresentados. A segunda subtrai a imagem inicial da mesma versão à imagem editada e compara essa mudança com a do Cycles. Cada edição parte da cena intacta. O ruído das referências entra nas duas medidas.

A híbrida 3.20 melhorou a resposta em dez de dez edições face aos dois controlos. Na imagem final melhorou em nove face à 3.19 e em oito face à pré-híbrida atual. Ao desligar a luz da Casa, o erro final subiu de 8,30 para 8,49 face à híbrida 3.19. Nessa vista, a pré-híbrida atual ficou ligeiramente mais próxima do Cycles ao desligar a luz ou alterar a sua cor.

### Verificação histórica e visibilidade

Gerámos 26 referências adicionais com o Cycles, a 96 amostras por píxel, sem redução de ruído. Cada câmara tem o mesmo peso. O [registo por câmara](docs/gi/static.json) inclui SSIM de luminância e erro absoluto RGB. As comparações com MSAA usam as mesmas referências.

| Cena intacta | 3.17 | 3.19 | 3.20 | Vistas com menor erro face à 3.19 |
| --- | ---: | ---: | ---: | ---: |
| Erro RGB sem MSAA | 10,26 | 10,26 | 9,65 | 22/26 |
| Erro RGB com MSAA 4× | — | 11,02 | 10,26 | 25/26 |

Verificámos ainda o [bloqueio de raios de sombra](docs/gi/rays.json) contra os triângulos das malhas avaliadas no Blender, com um teste binário sem transmissão. A amostragem usa um em cada treze pares elegíveis entre grupos de superfícies e pontos dos emissores. As duas versões recebem os mesmos pares.

| Teste de visibilidade | Raios | Erro 3.19 | Erro 3.20 |
| --- | ---: | ---: | ---: |
| Luz de teste de cada cena na posição inicial e deslocada | 40 399 | 14,65% | 10,63% |
| Outras luzes, reservadas para verificação | 212 743 | 11,03% | 8,64% |
| Total | 253 142 | 11,61% | 8,96% |

O primeiro grupo serviu para ajustar os afastamentos da origem e do fim do raio na grelha. A resolução finita e a aproximação por grupos continuam a deixar passar luz ou a bloquear raios visíveis. As percentagens medem decisões de sombra e não a percentagem de píxeis incorretos.

### Desempenho

| Cálculo por edição em ms ↓ | Casa 3.19 | Casa 3.20 | Áurea 3.19 | Áurea 3.20 |
| --- | ---: | ---: | ---: | ---: |
| Desligar a luz · primeiro cálculo | 2078 | 1337,5 | 1157,5 | 1199 |
| Alterar a cor | 164,5 | 90 | 137,5 | 70 |
| Deslocar a luz | 313 | 249 | 376 | 269 |
| Mover o objeto | 2593,5 | 1595 | 1957 | 1217,5 |
| Remover o objeto | 1411,5 | 1388 | 1127 | 927 |

O cálculo em Node demorou em média 1 132 ms na 3.19 e 834 ms na 3.20. Cada versão foi medida duas vezes em ordem alternada ABBA. O teste exclui a transferência para a GPU, a compilação dos shaders e as capturas de reflexos. A primeira edição constrói a rede de visibilidade. Com a reutilização de trajetórias desligada, as dez edições produziram exatamente as mesmas texturas de correção.

| Variação mediana do tempo por fotograma | Casa | Áurea |
| --- | ---: | ---: |
| Cena intacta · 3.20 face à 3.19 | +5,15% | +8,80% |
| Luz deslocada · híbrida face à pré-híbrida 3.20 | -14,62% | -16,52% |

Valores positivos significam mais tempo por fotograma. Usámos Mesa GLES por software, quatro threads, Medium, 384 × 256, seis pares de aquecimento e vinte pares medidos com alternância de ordem. Cada par usa a mesma vista. Os resultados têm variabilidade elevada. A [medição completa](docs/gi/benchmark.json) inclui percentis e tempos absolutos. Falta validar a fluidez, o consumo de memória e o tempo até estabilizar num navegador com GPU física e num Android real.

### Repetir os testes

Na raiz do projeto completo, executa `python3 restore.py`. Cada pasta de versão deve conter os HTML autónomos produzidos por `compile.py` com os nomes `Casa.html` e `Aurea.html`. A pasta da 3.19 deve também incluir o seu diretório `core/`. Os testes voltam a gerar os relatórios e as imagens de comparação.

```sh
python3 compile.py examples/atrium/scene.json /tmp/rw320/Casa.html --cached
python3 compile.py examples/aurea/scene.json /tmp/rw320/Aurea.html --cached
python3 tests/compare.py /tmp/estudo /tmp/rw320 ../controlo-319
python3 tests/sweep.py /tmp/regressao ../controlo-317 ../controlo-319 /tmp/rw320
node tests/visibility.cjs /tmp/estudo ../controlo-319
blender -b --python-exit-code 1 -P tests/visibility.py -- /tmp/estudo
SIZE=384x256 CAMERA=2 LP_NUM_THREADS=4 PAIRS=20 python3 tests/paired.py ../controlo-319/Casa.html /tmp/rw320/Casa.html
SIZE=384x256 CAMERA=2 LP_NUM_THREADS=4 PAIRS=20 COMPARE_JOB=/tmp/estudo/final/Casa-light.job RECAPTURE=1 python3 tests/paired.py /tmp/rw320/Casa.html /tmp/rw320/Casa.html
node tests/lighting.cjs
node tests/bundle.cjs
node tests/gallery.cjs
```

### Superfícies e validação

Os bakes novos mantêm os passes em float32 durante o tratamento, filtram segundo a variância e codificam HDR em RGB8 com uma curva logarítmica mais precisa nas sombras. A distribuição incluída reutiliza o transporte 3.15, aplica reconstrução em luz linear e reconcilia 24 pares de arestas côncavas da Casa. Preserva o contraste de fronteiras de iluminação fortes. Não foram calculados novos percursos de luz para os dois exemplos completos.

Os acabamentos usam quatro mapas periódicos procedurais de 256², independentes da cor. Os canais guardam as duas componentes da inclinação, a variação da rugosidade e a micro-oclusão. A madeira usa as UV originais. O couro, o revestimento mineral e os tecidos usam projeção espacial. Os parâmetros continuam a ser aproximações artísticas. Os mapas de normais e metal/rugosidade já fornecidos pelo autor têm um caminho separado.

[Canais da Áurea](docs/visor/canais.jpg) · [Comparação do canto da Casa](docs/visor/canto.jpg) · [Código da medição](tests/corner.py)

No enquadramento aproximado da captura em Light, 691 × 1374, a diferença entre as médias RGB de duas faixas a 3–8 píxeis da junta desceu de 12,48 para 5,91 em 255. A medida descreve apenas esta junta. A comparação usa Mesa GLES e não mede a qualidade num dispositivo Android.

O teste `node tests/visor.cjs` usa controlos e GPU simulados para verificar a seleção pelo inspetor, os oito canais, o arrasto, os anéis, os materiais, a escala, o histórico, a importação e a remoção até zero. `python3 tests/rebake.py` confirma a posição e as dimensões de uma malha após recompilar no Blender, a alteração do mapa e a integridade do cache original. Verifica também os caminhos seletivos. Executa `node tests/hybrid.cjs`, `node tests/bundle.cjs` e `node tests/visor.cjs` na distribuição dividida antes de `make`. Os testes `tests/isolation.py` e `tests/alternate.py` exercitam o compilador e GLES com cenas independentes. Para a medição de canto usa `python3 tests/corner.py dist/Casa.html resultado` depois de `make`.

## Compilação

Para recompilar, executa primeiro `python3 restore.py` na raiz. Este comando junta os ficheiros grandes dos exemplos e verifica a sua integridade. O comando `make` cria os dois HTML autónomos usados por `make check`. A compilação parte de um manifesto e de uma cena Blender. O resultado é um único HTML com malhas, dados de iluminação, shaders e controlos. Abre o HTML diretamente num navegador com WebGL 2.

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
python3 compile.py examples/fixture/scene.json dist/unit.html --size 256 --spp 4
python3 compile.py examples/aurea/scene.json dist/Aurea.html --cached
python3 compile.py examples/atrium/scene.json dist/Casa.html --cached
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

Bastam `compile.py`, `core/`, um .blend estático com materiais de nós e um manifesto como este. A ordem de `views` define a vista inicial. As imagens de textura ficam empacotadas no Blender. Só abras projetos de autoria fidedigna.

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
