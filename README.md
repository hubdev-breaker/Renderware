# Renderware 3.26 · Memória e ajustes de renderização

[Descarregar as duas cenas](https://github.com/hubdev-breaker/Renderware/archive/refs/heads/download/3.26.zip) · [Projeto completo](https://github.com/hubdev-breaker/Renderware/archive/refs/heads/release/3.26.zip) · [Medições e limites](docs/BENCHMARKS.md) · [Comparar com Cycles](docs/gi/index.html)

Extrai o ZIP e abre `index.html`. Escolhe Casa ou Áurea. Mantém a pasta `dist/parts/` junto dos leitores. A cena começa com GI pré-híbrida e o último perfil escolhido, ou Medium na primeira utilização.

## Onde ajustar o desempenho

Abre **Ajustes** na barra de qualidade, usa a engrenagem no visor ou prime **O**. O painel mostra a resolução interna, as amostras reais do framebuffer e os FPS. **Medir 5 s** espera que a GPU termine o trabalho anterior, desenha a vista durante cinco segundos e conta os fotogramas concluídos. Há no máximo dois fotogramas em voo durante o teste. Os últimos podem terminar depois dos cinco segundos e esse tempo entra na média. Em repouso o leitor evita repetir o fotograma. Usa a mesma câmara, dimensão da janela, iluminação e perfil ao comparar.

| Parâmetro | Efeito |
| --- | --- |
| Perfil | Seleciona o conjunto compilado de amostras, passos, atlas e limites. As dimensões em uso aparecem no painel. |
| Escala, DPR e píxeis | A escala multiplica a densidade do ecrã. Os limites de DPR, píxeis e hardware podem conter a resolução final. Confere o valor real no topo. |
| Limite de FPS | Limita a frequência de novos desenhos. A opção do ecrã segue o navegador. |
| MSAA | Liga ou desliga o pedido ao criar o contexto WebGL 2. O navegador escolhe o número de amostras. Só muda ao confirmar **Reabrir**. A vista e as edições confirmadas transitam para a nova sessão. O histórico de desfazer reinicia. |
| GI, radiância e mapa solar | Permitem comparar a luz fixa e a híbrida, a radiância adaptativa e a representação compacta da visibilidade. |
| Reflexo planar | Quando o plano existe, podes escolher a escala e limitar o lado maior do alvo. |
| Sondas | Ajusta a resolução por face, o número de faces e o orçamento de CPU por fotograma. O orçamento só é verificado entre faces. A redução do ritmo pode prolongar a atualização. |

A redução manual da resolução ou das amostras pode degradar a imagem. Não há ajuste automático em função dos FPS. **Repor padrões** volta a Medium, GI pré-híbrida e limites do perfil. Confirma a reabertura se for necessário voltar a pedir MSAA. O comando não apaga edições da cena. As escolhas manuais são da página atual, exceto o perfil guardado e o pedido de antialiasing na entrada de navegação.

O painel indica memória calculada para os recursos identificados. A memória real do controlador gráfico pode incluir alinhamento, cópias, cache e alvos temporários. O modelo físico da GI mantém os limites da 3.25. A versão híbrida continua opcional.

## O que muda na 3.25

As sombras de contacto usam uma primeira amostra mais próxima da superfície. As sondas preservam melhor as mudanças de radiância nos reflexos e só precisam de duas capturas nas faces que podem ver a silhueta deslocada. O compilador separa o contraste do pigmento do relevo e calcula a cor devolvida à iluminação indireta em espaço linear.

Para comparar, abre **[Iluminação · teste A/B](docs/gi/index.html)**. Escolhe a Casa ou a Áurea, a ação e as duas imagens. O ensaio inclui a 3.24 e o Cycles. A secção sobre o corredor mostra o efeito nas paredes e no teto. As cenas normais arrancam no modo pré-híbrido. Usa **B** para alternar e espera que termine a atualização das sondas. Os dois exemplos com o cadeirão deslocado arrancam com a correção híbrida preparada.

Nos testes com as superfícies do Blender, os erros de visibilidade desceram de 6,14% para 5,15%. Houve menos fugas de luz e mais falsas sombras. A média das dez imagens editadas face ao Cycles passou de 8,869 para 8,882 em 255. Na Casa, desligar a luz continua a exigir atenção. Consulta as [medições por situação](docs/BENCHMARKS.md) e os [limites das variantes](docs/VARIANTS.md).

## Começar a desenvolver

A geometria, os materiais PBR, as receitas procedurais e a iluminação compilada têm identidades próprias. O compilador escreve os dados uma vez e o publicador prepara os ficheiros do navegador sem ler HTML de uma compilação anterior. O motor pode abrir duas sessões com a mesma descrição de entrada.

- [Biblioteca e exemplos de reutilização](docs/ASSETS.md) · [Programar para o Renderware](docs/PROGRAMMING.md)
- [Responsabilidades](docs/ARCHITECTURE.md) · [Dependências permitidas](docs/DEPENDENCIES.md)
- [Contrato de execução](docs/CONTRACT.md) · [Materiais](docs/MATERIALS.md) · [Migração da 3.22](docs/COMPATIBILITY.md)
- [Relatório de verificação](docs/BENCHMARKS.md) · [Resultados](docs/regression325.json)

Na raiz do projeto completo, instala as dependências descritas no guia. Os comandos seguintes restauram as fontes, compilam os dois manifestos e publicam os leitores.

```sh
python3 -m pip install -r requirements.txt
make scenes
make publish
make variants
make audit
```

O comando opcional `make variants` usa Node 24 para preparar os dois exemplos de edição. Se já tens as duas cenas compiladas com a pasta `objects/`, coloca-as em `build/scenes/` e executa apenas `make publish`. Usa `make derivatives` para obter os HTML de teste, os portáteis e as versões sem inspetor em `build/`. A bateria alargada usa `make check`.

### Se a cena não abrir

O carregador indica a fase em curso. Se uma parte não chegar ou estiver corrompida, repete a leitura uma vez. **Tentar novamente** recarrega a página. **Abrir em Light** reduz a resolução e pede um contexto sem antialiasing. Recarregar descarta edições que ainda não foram exportadas. Se o navegador bloquear o acesso às subpastas de um ficheiro local, usa o HTML portátil ou serve a pasta por HTTP.

A edição distribuída por pastas transfere a geometria em blocos, descodifica uma imagem de cada vez e adia os mapas de inspeção, referências, laboratório e perfis alternativos. Na 3.21, em Medium, a soma dos ficheiros pedidos até à primeira imagem passou de 71,61 para 47,16 MB na Áurea e de 62,94 para 43,26 MB na Casa. São bytes sem compressão HTTP, medidos na simulação. O mapa solar sem contribuição da Áurea passou de 4096² para 1 × 1. A versão portátil contém todos os dados no próprio HTML e lê cada secção quando faz falta.

Verificámos a falha de arranque da 3.20 suprimindo o primeiro segmento, o que provoca um erro no JSON antes do tratamento de erros. O teste da 3.21 inclui falha persistente, repetição, corrupção do mesmo tamanho, falha na descodificação, limites de textura, erro de memória e perda do contexto WebGL. O DOM e as falhas de GPU foram simulados. Falta identificar a causa concreta no Windows e no Android com os dispositivos afetados.

## Escolher e comparar

A **pré-híbrida** está selecionada nas duas cenas originais. Podes mudar no menu, durante a navegação ou no visor. **B** alterna a seleção. **Cenas** leva a escolha para o menu. Um link com `?gi=hybrid` abre a híbrida diretamente. A preferência de qualidade Light, Medium ou Maximum é independente.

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

## Utilização

Abre `index.html` e escolhe **Casa** ou **Áurea**. Dentro de cada visor, **‹ Cenas** regressa à galeria. A opção de regresso só aparece ao entrar pela galeria. Os dois HTML também podem ser abertos diretamente.

Arrasta para olhar. Usa WASD ou o círculo tátil para andar e Q/E ou as setas verticais para alterar a altura. R regressa à primeira câmara. T inicia o percurso, quando existe. H ou o botão circular no canto inferior direito oculta os controlos. As teclas 1, 2 e 3 selecionam a qualidade. G ativa o atlas adaptativo e P mostra o contador de fotogramas. **Comparar** sobrepõe o render Cycles da vista selecionada ou da posição mais próxima para a qual existe referência. Usa o divisor central. **Só bake** isola a luz difusa total, direta ou indireta.

## Compilação

Testado em Linux com Blender 4.3.2, Python 3.12, NumPy, SciPy, Pillow e g++ com C++17 e OpenMP. Os testes usam Node e bibliotecas EGL/GLES 3 do Mesa. O teste opcional em navegador exige Chromium e Playwright. O player é autónomo.

```sh
python3 compile.py examples/fixture/scene.json build/unit.rw --size 256 --spp 4
python3 -m distribution.bundle build/unit.rw build/viewer.html --no-inspector
python3 -m assets build/unit.rw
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

Para compilar apenas os dados são necessários `compile.py`, `compiler/`, `contracts/`, `assets/`, as dependências de compilação, um ficheiro Blender estático com materiais de nós e um manifesto como este. A publicação web usa ainda `distribution/`, `runtime/`, `player/` e, por opção, `tools/inspector/`. A ordem de `views` define a vista inicial. As imagens de textura ficam empacotadas no Blender. Só abras projetos de autoria fidedigna.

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

## Histórico

As [medições e as instruções das versões anteriores](https://github.com/hubdev-breaker/Renderware/blob/release/3.22/README.md) permanecem na revisão correspondente. A [galeria de iluminação](docs/gi/index.html), a [revisão de arte](docs/review/index.html) e a [comparação de superfícies](docs/surfaces/index.html) conservam as referências históricas.
