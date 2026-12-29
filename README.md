# Renderware 3.16 · Visor

[Abrir a seleção de cenas](index.html) · [Próximos passos](docs/roadmap.md) · [Versão 3.14](https://github.com/hubdev-breaker/Renderware/tree/release/3.14)

[Descarregar a versão 3.16](https://github.com/hubdev-breaker/Renderware/archive/refs/heads/release/3.16.zip)

Extrai o ZIP e abre `index.html`. Os dois visores já compilados nesta distribuição usam scripts locais divididos por tamanho. Mantém as subpastas de `dist/` junto dos HTML. A revisão de arte permite escolher uma fotografia local.

## Visor de iluminação

Entra na Casa ou na Áurea e carrega em **◎ Visor** ou **V**. O mesmo botão de teclado e o botão × fecham o painel. As alterações continuam visíveis ao sair do visor. O ficheiro original permanece intacto.

- **Objetos** permite tocar numa superfície ou escolher uma malha na lista. O cartão mostra os materiais dessa malha e destaca o material atingido. Seleciona outro acabamento para ler os seus parâmetros. Os valores de rugosidade são os de referência antes da modulação por texel.
- **Luzes** permite escolher um emissor retangular, arrastar os eixos, editar XYZ em metros e ajustar a potência e a cor. O traço aponta na direção de emissão. A nova luz nasce 1,35 m à frente da câmara. O sol, a geometria emissiva e os materiais emissivos continuam no bake.
- **Sondas** mostra os centros e os limites de projeção. Os círculos indicam o raio de influência. **Influência** apresenta o peso relativo da sonda selecionada nas superfícies do campo editável. O verde mais claro corresponde a maior participação. Esta distribuição ponderada substitui a grelha otimizada ao editar as sondas. O alcance é um limite exterior, não uma garantia de visibilidade.
- **◎** aponta a câmara ao elemento. Usa os botões + e Remover para alterar a quantidade. Cada cena aceita até 24 sondas principais e 24 luzes de área. É possível apagar a última de cada tipo. A página de reflexos local da Casa é independente.
- **↶ ↷** percorrem até 40 alterações. **⟲** repõe a iluminação. **⇩** exporta o JSON e **⇧** importa-o na mesma cena. Exporta antes de recarregar a página. Em ecrãs estreitos desliza os canais na horizontal e recolhe o painel com ⌄ para usar o controlo de movimento.
- A barra mostra cena, albedo, normais em coordenadas do mundo, rugosidade, luz direta, indireta e sondas. A leitura de luz usa a transformação de visualização da cena. O albedo inclui a modulação de microcavidades. As camadas de diagnóstico da Casa conservam a resolução do cache anterior de 1024².

### O que se recalcula

Na edição interativa, o renderer calcula a diferença entre a contribuição estimada original e a nova para os emissores alterados. Usa a área, distância, orientação e uma estimativa de visibilidade no volume da cena principal. Há um corte suave aos 14 m. A página auxiliar não usa o volume nesta estimativa. Mover uma luz não move a malha do candeeiro. Remover todas as luzes não elimina energia indireta previamente gravada.

Ao largar uma sonda, o visor recaptura as seis direções dessa sonda. Ao alterar uma luz, agenda as sondas cujos centros ficam a menos do respetivo raio mais 2 m da posição anterior ou nova. A fila avança uma face de 64² por fotograma na vista de transporte total. A captura usa luz difusa e emissão e filtra por mipmaps. O pré-filtro GGX de produção é calculado pelo compilador. O raio apenas muda os pesos. A edição mantém a luz indireta original até ao bake final.

Para compilar a iluminação exportada, usa o JSON com a cena correspondente. O compilador aplica as luzes em memória, recalcula os passes e usa as posições das sondas. O comando não substitui o cache original nem grava alterações no Blender.

```sh
python3 restore.py
python3 compile.py examples/atrium/scene.json dist/Casa-editada.html --rig Casa-luz.json --size 4096 --spp 32
```

### Superfícies e validação

Os bakes novos mantêm os passes em float32 durante o tratamento, filtram segundo a variância e codificam HDR em RGB8 com uma curva logarítmica mais precisa nas sombras. A distribuição incluída reutiliza o transporte 3.15, aplica reconstrução em luz linear e reconcilia 24 pares de arestas côncavas da Casa. Preserva o contraste de fronteiras de iluminação fortes. Não foram calculados novos percursos de luz para os dois exemplos completos.

Os acabamentos usam quatro mapas periódicos procedurais de 256², independentes da cor. Os canais guardam as duas componentes da inclinação, a variação da rugosidade e a micro-oclusão. A madeira usa as UV originais. O couro, o revestimento mineral e os tecidos usam projeção espacial. Os parâmetros continuam a ser aproximações artísticas. Os mapas de normais e metal/rugosidade já fornecidos pelo autor têm um caminho separado.

[Canais da Áurea](docs/visor/canais.jpg) · [Comparação do canto da Casa](docs/visor/canto.jpg) · [Código da medição](tests/corner.py)

No enquadramento aproximado da captura em Light, 691 × 1374, a diferença entre as médias RGB de duas faixas a 3–8 píxeis da junta desceu de 12,48 para 5,91 em 255. A medida descreve apenas esta junta. A comparação usa Mesa GLES e não mede a qualidade num dispositivo Android.

O teste `node tests/visor.cjs` usa controlos e GPU simulados para verificar o estado do visor, os sete canais, materiais, arrasto, remoção até zero, histórico e reposição. Executa-o na distribuição dividida antes de `make`. Os testes `tests/isolation.py` e `tests/alternate.py` exercitam o compilador e GLES com cenas independentes. Para a medição de canto usa `python3 tests/corner.py dist/Casa.html resultado` depois de `make`.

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
