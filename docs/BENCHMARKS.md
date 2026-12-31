# Renderware 3.26 · Gestão de recursos e validação

[Dados da ronda](regression326.json) · [Referências e galeria](gi/index.html) · [Código 3.25](https://github.com/hubdev-breaker/Renderware/tree/release/3.25)

## Memória no arranque

Chromium 158 em Linux, com ANGLE e SwiftShader, perfil Medium, GI pré-híbrida, 640 × 416, MSAA 4×. A 3.25 e a candidata com o novo gestor foram abertas em processos novos, primeiro na ordem A/B, depois B/A. A coluna de cada versão é a média dos dois picos de RSS observados. A última coluna é uma abertura adicional depois de integrar o painel.

| Cena | 3.25 | Candidata 3.26 | Redução | 3.26 com painel |
| --- | ---: | ---: | ---: | ---: |
| Casa | 840,90 MiB | 724,35 MiB | 13,86% | 719,32 MiB |
| Áurea | 952,02 MiB | 772,60 MiB | 18,85% | 778,90 MiB |

O amostrador tenta ler os processos de conteúdo e gráficos a cada 25 ms. O pico é o maior total observado no mesmo instante, até à primeira leitura do framebuffer. Áreas partilhadas podem ser contadas duas vezes. Os valores não correspondem à VRAM nem à memória total da máquina. A recolha forçada de lixo só ocorre no teste depois da janela de medição.

O principal ganho foi no processo de conteúdo. O pico isolado do processo gráfico da Casa até subiu de 461 para 466 MiB em média. Na Áurea, uma abertura da candidata demorou 35,5 s face a 31,3 s na base. Na segunda ordem os tempos foram 38,3 s e 48,0 s. São tempos até à leitura síncrona de píxeis num renderizador por software, com carga variável. Não há uma conclusão sobre FPS em hardware físico, estabilidade em Android ou Windows, ou eliminação dos crashes.

## Fidelidade

- Os recursos de execução das duas cenas coincidem integralmente com a 3.25. Não mudaram a precisão das cores, os mapas, os mipmaps, a geometria nem o número de amostras do solver.
- Em GLES, 16 vistas da Casa e 10 da Áurea em Light, Medium e Maximum produziram 78 pares sem nenhum píxel alterado. O ensaio correu a 384 × 256. Os valores históricos das 26 vistas Medium face ao Cycles continuam em [regression325.json](regression325.json).
- No Chromium, os hashes RGBA coincidiram no arranque, ao passar a Light, Maximum e Medium e ao mudar para as câmaras 4 e 0. O teste comparou a candidata de memória com a 3.25. A primeira imagem foi conferida de novo na versão com painel.
- As dez edições repetiram a saída binária do solver e os píxeis da galeria da 3.25. Foram desligar, recolorir e deslocar uma luz, mover e remover um objeto em cada cena. As referências são as imagens Cycles arquivadas. A comparação da pré-híbrida usa os fotogramas arquivados da 3.25.
- A repetição do percurso no simulador preservou a assinatura dos uniformes e dos desenhos indexados. Na primeira vista, as associações de VAO passaram de 29 para 7 na Casa e de 37 para 16 na Áurea, com o mesmo número de desenhos. Os tempos do simulador não medem a GPU.

| Dez edições face ao Cycles | Erro médio RGB em 255 ↓ | Erro da alteração em 255 ↓ | SSIM ↑ |
| --- | ---: | ---: | ---: |
| Pré-híbrida arquivada | 10,6398 | 7,3405 | 0,7653 |
| Híbrida 3.25 e 3.26 | 8,8817 | 3,6113 | 0,7748 |

O erro da alteração mede a diferença absoluta entre as alterações RGB do motor e do Cycles a partir da vista sem edição. O SSIM usa luminância na imagem apresentada. O ganho entre modos já existia na 3.25. A 3.26 preserva a resposta física anterior, incluindo os erros de energia e os vestígios de sombra. A pré-híbrida continua como modo inicial.

## Revisão de engenharia

Foram reproduzidos e corrigidos três defeitos. A validação da transformação espacial passou a anteceder o arranque do worker. A falha de envio de um cálculo enfileirado sai do estado pendente. Uma imagem que acaba de descodificar depois do encerramento é libertada sem alterar o contexto da sessão seguinte. O teste de ciclo de vida também injeta falhas de criação e envio, recaptura sondas, verifica os limites das cópias e exige zero identificadores WebGL vivos no simulador após o encerramento.

Os índices da GI usam 16 bits apenas se todos os índices e o marcador de ausência couberem exatamente. Os cálculos preservam a precisão original. A memória de trabalho das três reflexões difusas é reutilizada. Uma alteração de volume com as mesmas dimensões atualiza a textura existente. O worker é terminado ao desligar a híbrida, mantendo um resultado completo reutilizável. A memória de ArrayBuffers depois da recolha de lixo pode oscilar e não desceu em todos os pontos do ensaio. Os valores individuais estão no JSON.

## Como repetir

Prepara duas cópias com as respetivas dependências e executa `make portable` em cada uma. A base usada foi `0ccef941701326cc9725763268c683bbbd3239a5`. Para os ensaios de Chromium instala também Playwright e psutil e aponta a variável CHROME a um executável local. Os testes GLES precisam de Mesa.

```sh
make audit
node tests/hybrid.cjs
BASELINE=../Renderware-3.25/dist node tests/bundle.cjs
python tests/verify326.py ../Renderware-3.25/build build /tmp/rw326
python tests/browser_memory.py ../Renderware-3.25/build/portable/Casa.html /tmp/antes.json light maximum medium view4 view0
python tests/browser_memory.py build/portable/Casa.html /tmp/depois.json light maximum medium view4 view0
python tests/browser_settings.py build/portable/Casa.html
node --expose-gc tests/transport_memory.cjs Casa ../Renderware-3.25/runtime/lighting
node --expose-gc tests/transport_memory.cjs Casa
```

Repete com Aurea. Para medir o arranque isolado, omite os argumentos das interações e alterna a ordem dos dois ficheiros.

# Renderware 3.25 · Verificação de luz e materiais

[Comparação visual](gi/index.html) · [Medições em JSON](regression325.json) · [Base 3.24](https://github.com/hubdev-breaker/Renderware/tree/release/3.24)

## Resultado frente ao Cycles

A 3.25 reduziu as manchas no reboco e o erro de visibilidade geométrica. A grandeza das alterações de luz ainda tem erros, em particular na Casa. O modo inicial continua a ser pré-híbrido. A tabela usa os shaders reais em Mesa GLES por software, 384 × 256, Medium, sem MSAA. As capturas editadas incluem a atualização das sondas. O erro de imagem é a média das diferenças absolutas dos canais RGB em 255. Para medir a resposta, primeiro subtraímos a imagem estática à editada em cada motor. A coluna de variação mede o erro entre essas diferenças. Quanto menor, melhor.

As 26 câmaras estáticas usam novas referências do Blender 4.3.2 em CPU com 96 amostras por píxel, semente 320 e sem redução de ruído. Os 12 estados da galeria usam as referências conservadas de 256 amostras. A referência vertical usa 192. Mantivemos as imagens anteriores para que a comparação seja reproduzível.

| Vista estática | Erro 3.24 | Erro 3.25 | SSIM 3.24 | SSIM 3.25 |
| --- | ---: | ---: | ---: | ---: |
| Casa · 16 vistas | 8,9934 | 9,0124 | 0,66804 | 0,66998 |
| Áurea · 10 vistas | 10,7383 | 10,7371 | 0,70839 | 0,70861 |
| Média de 26 vistas | 9,6645 | 9,6757 | 0,68356 | 0,68484 |

O SSIM mede a semelhança estrutural da luminância. Subiu ligeiramente nas duas cenas. A média do erro de cor aumentou 0,011 em 255. Uma melhoria local não implica melhor correspondência global.

| Edição híbrida | Imagem 3.24 | Imagem 3.25 | Variação 3.24 | Variação 3.25 |
| --- | ---: | ---: | ---: | ---: |
| Casa · desligar luz | 8,361 | 8,679 | 4,763 | 5,159 |
| Casa · alterar cor | 7,400 | 7,512 | 2,249 | 2,476 |
| Casa · deslocar luz | 7,274 | 7,302 | 1,697 | 1,758 |
| Casa · deslocar cadeirão | 8,780 | 8,803 | 4,791 | 4,782 |
| Casa · remover cadeirão | 7,473 | 7,532 | 3,593 | 3,617 |
| Áurea · desligar luz | 9,874 | 9,696 | 5,311 | 5,306 |
| Áurea · alterar cor | 9,478 | 9,405 | 2,447 | 2,517 |
| Áurea · deslocar luz | 10,091 | 9,922 | 3,863 | 3,838 |
| Áurea · deslocar cadeirão | 9,922 | 9,889 | 2,927 | 2,902 |
| Áurea · remover cadeirão | 10,037 | 10,076 | 3,673 | 3,757 |
| **Média** | 8,869 | 8,882 | 3,531 | 3,611 |

A pré-híbrida 3.25 obteve 10,640 na imagem e 7,341 na resposta. A híbrida 3.25 aproxima-se mais do Cycles em média que a pré-híbrida. Contra a híbrida 3.24, a imagem melhorou em quatro das dez edições. O maior desvio foi desligar a luz na Casa. A poltrona ainda recebe demasiada luz nessa vista.

## Contacto e elementos finos

O teste recolheu um em cada 13 raios elegíveis entre superfícies e amostras das luzes retangulares, incluindo a fonte deslocada e as restantes luzes. Os dois solvers receberam os mesmos pontos, normais e alvos. O Blender avaliou as malhas com os modificadores, 345 708 triângulos na Casa e 534 944 na Áurea. O teste usa o primeiro impacto opaco e uma margem de 1 mm nas extremidades. Não mede transmissão, sombras solares nem o próprio aspeto da penumbra.

| Visibilidade | 3.24 | 3.25 |
| --- | ---: | ---: |
| Erros na Casa · 141 866 raios | 5 987 | 4 604 |
| Erros na Áurea · 111 276 raios | 9 557 | 8 444 |
| Erros totais · 253 142 raios | 15 544 | 13 048 |
| Fugas de luz | 10 552 | 7 225 |
| Dessas fugas, obstáculo a menos de 12 cm | 10 460 | 7 144 |
| Falsas sombras | 4 992 | 5 823 |

A origem do raio direto avança meia célula ao longo da normal e a primeira amostra avança um oitavo de célula na direção do raio. Um ensaio mais agressivo de 0,04 células baixou o erro binário total para 12 209, mas produziu 6 289 falsas sombras e piorou a resposta na Casa. A grelha de ocupação ainda não resolve todos os elementos menores que uma subcélula.

Na zona dos pés, o erro de imagem com a poltrona deslocada passou de 12,738 para 12,559 na Casa e de 15,013 para 15,014 na Áurea. Os retângulos incluem o chão e parte da mobília. A prova geométrica tem mais alcance que estas duas regiões mas mede outra grandeza.

## Reboco e materiais

Avaliámos o mesmo recorte vertical a 451 × 768. A medida é o desvio padrão da diferença entre duas filtragens gaussianas da luminância, com desvios de 2 e 11 píxeis, apenas para análise. As coordenadas das três regiões constam do JSON. A medida inclui variação real do material, pelo que não permite declarar eliminado todo o ruído.

| Região | Composição 3.24 | Composição 3.25 | Só luz 3.24 | Só luz 3.25 |
| --- | ---: | ---: | ---: | ---: |
| Parede esquerda | 0,870 | 0,314 | 0,379 | 0,222 |
| Parede direita | 0,675 | 0,272 | 0,328 | 0,211 |
| Teto | 1,281 | 0,842 | 0,739 | 0,648 |

A média do gradiente vertical absoluto na região da cornija passou de 3,587 para 3,572. O teste sintético preservou uma sombra de um texel. A filtragem de baixa variância corre na compilação. Há proteção adicional nos extremos locais e a cena mantém a textura de relevo. Consulta [Materiais](MATERIALS.md) para a descodificação linear, projeção triplanar, rugosidade e resposta dos metais.

## Reflexos e atualização

O teste angular envia uma função conhecida pelo amostrador GLSL de duas faces adjacentes, com rugosidade 0,04, sinais positivo e negativo e 10 240 direções por sinal. Mede o erro absoluto médio em 0 a 1 do sinal reconstruído. O resultado é específico desse sinal e dessa rugosidade. Não equivale a uma percentagem de melhoria visual da cena.

| Lado da face | 3.24 | 3.25 | Redução |
| --- | ---: | ---: | ---: |
| 64 | 0,012681 | 0,009400 | 25,9% |
| 96 | 0,009846 | 0,005572 | 43,4% |
| 128 | 0,009481 | 0,004104 | 56,7% |

O armazenamento usa o mesmo número de texéis, com zero exato no código 128. A diferença de radiância usa codificação logarítmica com sinal e o nível de detalhe varia com a abertura estimada do reflexo. As sondas ainda aproximam os reflexos entre pontos de captura. Nos níveis de detalhe reduzidos o hardware interpola códigos, o que não reproduz uma convolução GGX integral em radiância linear.

Para o cadeirão deslocado, a Casa atualizou 102 faces e exigiu 27 capturas originais. A Áurea atualizou 54 faces e exigiu 19 originais. A diferença média face à recaptura completa da própria 3.25 ficou em 0,002455 e 0,002340 em 255, com máximos de 2 e 1. O custo poupado diz respeito à primeira atualização de geometria sem uma face de referência em cache. Mudar apenas a luz já dispensava essa captura.

| Cena | Passagens completas | Seletivas | Integral em ms | Seletiva em ms | Variação |
| --- | ---: | ---: | ---: | ---: | ---: |
| Casa | 204 | 129 | 6931,7 | 5766,7 | -16,8% |
| Áurea | 108 | 73 | 4961,9 | 3440,0 | -30,7% |

Medianas de três pares alternados após um par de aquecimento, com a mesma compilação, recaptura a 96 × 96, Mesa por software e três threads. O relógio inclui a alocação dos alvos, o desenho das faces e os mipmaps, com sincronização de GPU, e exclui a preparação do solver e o carregamento do HTML. Os tempos brutos de capturas individuais em paralelo com outras tarefas não servem de base à tabela. Estes números não são uma previsão de FPS ou latência num telemóvel.

## Reproduzir

Usa os HTML internos produzidos por `make portable` nas duas versões. Em `old` coloca a pasta da publicação 3.24, com o seu próprio `build`. Executa na raiz da 3.25. O último comando só atualiza a galeria se receber `--gallery`.

```sh
make portable variants
make audit
old=../Renderware-3.24
out=build/quality325
mkdir -p "$out/ref"
for src in examples/atrium/scene.blend examples/aurea/salon.blend
do
  ALL_VIEWS=1 SPP=96 blender -b "$src" -t 4 --python-exit-code 1 -P tests/cycles_edits.py -- "$out/ref"
done
python3 tests/quality.py "$old/build" build "$out"
node tests/shadow_rays.cjs "$out/jobs" "$out/rays" "$old/runtime/lighting/solver.mjs"
node tests/shadow_rays.cjs "$out/jobs" "$out/rays2"
blender -b -t 2 --python-exit-code 1 -P tests/shadow_reference.py -- "$out/rays" "$out/rays2"
python3 tests/variants.py "$out/jobs"
python3 tests/capture_cost.py build "$out" 3
python3 tests/quality_score.py "$out"
```

A verificação inclui compilação isolada, reaproveitamento numa terceira cena, validação de dependências e contratos, 12 combinações de perfil e armazenamento por cena, abertura sem inspector, erros simulados de carregamento, cancelamento e restauro, 10 correções preparadas comparadas com o solver ao vivo e 14 manifestos exportados. Os controlos Web foram executados com Node e os shaders com GLES. Faltam medições em navegadores de dispositivos físicos Android e Windows.

---

# Verificação da 3.24

A referência de regressão é a [3.23 publicada](https://github.com/hubdev-breaker/Renderware/tree/7214a4d21d92fe9ac118ede531d19ea37e50ad28). A referência de fidelidade são as imagens Cycles arquivadas. Os [dados por caso](regression324.json) e a [galeria](gi/index.html) permitem verificar os resultados.

## Fidelidade

As duas versões produziram os mesmos píxeis em **124 capturas sem edições**, 74 da Casa e 50 da Áurea. O teste inclui 26 câmaras em Light, Medium, Maximum e MSAA 4×, combinações de atlas e sete canais de inspeção. A malha, o bake, os parâmetros das luzes, os shaders e os mapas de superfície mantêm-se idênticos. Mudou o albedo recebido pelo cálculo de ressaltos difusos em 63 660 amostras na Casa e 60 144 na Áurea.

Nas cenas editadas, o teste renderiza os shaders em Mesa GLES com as sondas atualizadas. Usa 384 × 256, perfil Medium, sem MSAA. O Cycles usou 256 amostras por píxel, sem redução de ruído. A variação mede o erro na diferença entre a imagem editada e a original de cada motor. Os valores indicam o erro médio absoluto dos canais RGB numa escala de 0 a 255. Um número menor é melhor.

| Cena e operação | Imagem 3.23 | Imagem 3.24 | Variação 3.23 | Variação 3.24 |
| --- | ---: | ---: | ---: | ---: |
| Casa · desligar luz | 8,44481 | 8,36095 | 4,66855 | 4,76334 |
| Casa · mudar cor | 7,46467 | 7,39959 | 2,22216 | 2,24915 |
| Casa · deslocar luz | 7,27720 | 7,27434 | 1,69206 | 1,69716 |
| Casa · deslocar objeto | 8,82571 | 8,78038 | 4,82331 | 4,79096 |
| Casa · remover objeto | 7,47371 | 7,47349 | 3,59280 | 3,59256 |
| Áurea · desligar luz | 9,86407 | 9,87406 | 5,46273 | 5,31053 |
| Áurea · mudar cor | 9,47885 | 9,47820 | 2,57161 | 2,44683 |
| Áurea · deslocar luz | 10,17242 | 10,09061 | 3,90728 | 3,86276 |
| Áurea · deslocar objeto | 9,91913 | 9,92245 | 2,91692 | 2,92721 |
| Áurea · remover objeto | 10,18423 | 10,03706 | 3,81724 | 3,67268 |
| **Média** | 8,91048 | 8,86911 | 3,56747 | 3,53132 |

O erro de imagem baixou em oito casos. Na Áurea aumentou 0,00999 ao desligar a luz e 0,00332 ao mover o cadeirão. A variação melhorou em seis casos. Na Casa a média da variação piorou de 3,39978 para 3,41863. Na Áurea melhorou de 3,73516 para 3,64400. A diferença global é pequena e as referências contêm ruído. Os resultados permitem retomar o trabalho de fidelidade com uma base de comparação. Ficam em aberto luzes novas, mais enquadramentos, influência de alterações simultâneas e geometria fina.

O compilador passou a distinguir uma cor Principled constante do índice reservado para um sampler, a respeitar UV negativos em texturas repetidas e a descontar o canal metálico nos ressaltos. O solver limita a energia que uma edição pode retirar antes de propagar o ressalto seguinte. Uma tentativa de aumentar a resolução de amostragem de todos os percursos elevou o custo e produziu resultados mistos. Mantivemos a amostragem anterior.

## Reutilização, custo e validade

- Os dez pares de correções preparadas e ao vivo deram os mesmos bytes de iluminação e oclusão. Uma mudança rígida, com o Sol e o exterior solidários com a cena, mantém todas as identidades dos recursos e as coordenadas locais. O teste usa seis rotações, as 26 câmaras, as luzes e as sondas.
- A biblioteca de exemplos tem 14 manifestos e 580 recursos distintos. Cada variante local acrescentou entre 846 090 e 1 745 105 bytes antes da compressão ZIP. A aplicação ainda precisa de memória para o campo reconstruído. Os dois exemplos de movimento arrancaram e alternaram os modos sem criar um worker.
- A verificação incluiu cenas trocadas, dados truncados, deslocamento fora da grelha, pivô inválido, fontes repetidas, histórico e respostas atrasadas. Um rig apenas com campos reordenados deixou de invalidar a iluminação. A auditoria de dependências rejeitou 37 violações introduzidas para teste.

| Edição de movimento | Leitura do campo | Cálculo a frio | Sondas | Passes de captura | Capturas em Mesa |
| --- | ---: | ---: | ---: | ---: | ---: |
| Casa | 72,52 ms | 2 557,17 ms | 17 | 204 | 8,15 s |
| Áurea | 28,30 ms | 2 520,40 ms | 9 | 108 | 9,09 s |

As duas primeiras colunas são medianas de três execuções em Node 24 no mesmo ambiente de CPU partilhada. A leitura inclui descodificação e reconstrução de buffers já disponíveis na memória. O cálculo inclui a construção do solver. Ficam de fora a transferência dos ficheiros, a fase gráfica e a atualização das sondas. As capturas são uma medição separada de uma execução em Mesa por software, a 96 × 96 por face, com as faces de referência e de edição. O navegador distribui esse trabalho por vários fotogramas. Estes tempos não medem FPS nem latência num telemóvel.

A repetição de comandos do leitor registou as mesmas chamadas e uniformes, incluindo reflexos, nas duas cenas. Testámos o DOM e o envio de comandos com simulação. A validação de desempenho e estabilidade em Windows e Android com GPU física continua em aberto.

## Reproduzir

Compila cada versão para uma pasta separada. O primeiro argumento do teste de fidelidade é a pasta dos HTML de diagnóstico da 3.23. O segundo é a da 3.24. A comparação usa as referências arquivadas e os resultados da 3.23, cuja equivalência foi verificada na ronda anterior.

```sh
make portable
make variants
make audit
python3 tests/fidelity.py ../v323/build build build/quality
python3 tests/variants.py build/quality
node tests/variant_cost.cjs build/quality
SIZE=384x256 PROFILE=medium LP_NUM_THREADS=4 HYBRID=build/quality/Casa-move.job RECAPTURE=1 CAPTURE_STATS=1 python3 tests/render.py build/Casa.html build/quality/capture 2
```

---

# Verificação da 3.23

A referência foi a [3.22 publicada](https://github.com/hubdev-breaker/Renderware/tree/7e2f57bb8ce2062453f3da4ca37e455f5a7a954c). Os [resultados numéricos](regression323.json) incluem as medições, as assinaturas dos desenhos e os resumos SHA-256 das três entregas individuais.

## Reutilização entre projetos

O teste [reuse.py](../tests/reuse.py) copiou apenas as dependências de cinco recursos. Criou um projeto Blender vazio, reutilizou a malha do tapete da Casa com três materiais, substituiu o acabamento de uma das superfícies, calculou luz nova e desenhou uma imagem com GLES. O novo projeto recebeu mapas de cor, de normais e de rugosidade e metal. Não carregou o atlas nem o bake de origem.

Uma segunda verificação exportou a Casa com título e câmaras diferentes. Preservou o identificador da iluminação e as datas de modificação dos recursos existentes. Também testámos a troca indevida entre as duas cenas, a falta e a corrupção de recursos, o tipo e versão errados, um ficheiro de publicação danificado e a preservação do manifesto e da página anteriores em caso de falha.

| Medida | Casa | Áurea |
| --- | ---: | ---: |
| Objetos com geometria independente | 30 | 21 |
| Materiais principais e locais | 11 + 8 | 27 + 0 |
| Triângulos | 345 714 | 535 186 |
| Manifesto compilado, bytes | 2 895 | 1 528 |
| Recursos necessários, incluindo dependências | 379 | 176 |
| Partes web referenciadas | 42 | 25 |

As duas cenas referenciam 546 objetos distintos. Nove são comuns, incluindo as quatro receitas, os quatro mapas procedurais e um bloco de células. As imagens e os modelos exclusivos de cada sala continuam distintos. A biblioteca descomprimida ocupa 92 549 708 bytes, incluindo os dois manifestos. A recompilação que passou a usar binários diretamente produziu os mesmos 546 recursos e os mesmos manifestos.

A distribuição web por partes passou de 140 306 067 para 138 909 180 bytes. Tem 66 partes distintas e dois HTML. As cenas partilham um ficheiro de acabamentos que antes aparecia dentro de ambos os HTML. O arranque Medium simulado passou de 23 para 24 pedidos de ficheiros na Casa e de 15 para 16 na Áurea. Esta troca reduz a duplicação em disco e permite a reutilização pelo cache HTTP. Pode penalizar o arranque a frio em ligações com latência alta. O ficheiro portátil continua a abrir sem pedidos externos.

## Limites entre componentes

A auditoria verificou 36 módulos JavaScript, 50 módulos Python e 112 dependências diretas internas. Encontrou zero violações nas regras verificadas e rejeitou os 33 controlos negativos. Incluem acessos gráficos no painel, mutações de dados de entrada, importações indevidas, scripts embutidos em ferramentas e dependências circulares. A análise cobre os módulos e os padrões descritos na [política](DEPENDENCIES.md). Não é uma prova formal de isolamento de qualquer código futuro.

Foi possível compilar em diretório isolado, publicar sem as ferramentas e abrir duas sessões sobre os mesmos dados congelados. Os testes cobriram 28 manifestos inválidos, 40 500 passos de movimento, 1 781 amostras de percurso, histórico, recuperação de falhas, 500 ciclos em repouso por cena, troca de qualidade e GI, perda de contexto simulada e recompilação seletiva em Blender.

## Fidelidade e custo

| Comparação RGB com a 3.22, 384 × 256 | Casa | Áurea |
| --- | ---: | ---: |
| Câmaras | 16 | 10 |
| Imagens estáticas e canais de diagnóstico iguais | 74/74 | 50/50 |
| Imagens híbridas iguais | 5/5 | 5/5 |
| Desenhos registados por repetição | 3 483 | 4 499 |
| Erro médio absoluto das edições face a Cycles, em 255 | 7,90 | 9,92 |

O teste normalizou a posição das tabelas de materiais e excluiu as arestas que passaram a existir só durante a compilação. Os 43 campos de execução comparados, incluindo malhas, índices, mapas, correções e shaders, coincidiram em cada cena. A ordenação das chaves JSON foi uniformizada nas duas versões antes de comparar os dez resultados híbridos byte a byte.

O teste desenhou as câmaras em Light, Medium, Maximum e Medium com MSAA 4×. Acrescentou por sala três combinações compactas ou adaptativas e sete canais de diagnóstico. As edições desligaram, recoloriram e deslocaram uma luz, moveram um objeto e removeram um objeto. Usámos as imagens híbridas arquivadas, verificadas na 3.22, e as referências Cycles existentes. Não se recalcularam referências Cycles das duas demonstrações. O teste adicional das 12 combinações por sala a 540 × 360 também passou.

O ensaio JavaScript repetiu três vezes a sequência 3.22, 3.23, 3.23, 3.22 em Node. Cada execução mediu 20 blocos de 120 movimentos de câmara depois de seis blocos de aquecimento. As assinaturas dos argumentos de desenho e dos uniformes coincidiram em todas as repetições depois de corrigir a ligação do mapa de acabamento no passe local.

| Tempo por fotograma na simulação, mediana e intervalo em ms | 3.22 | 3.23 |
| --- | ---: | ---: |
| Casa | 0,120 (0,098–0,242) | 0,133 (0,097–0,215) |
| Áurea | 0,114 (0,097–0,211) | 0,119 (0,076–0,215) |

As medianas subiram ligeiramente e os intervalos sobrepõem-se. O ensaio mede a preparação de comandos com WebGL simulado. Os testes de imagem usam Mesa GLES 3 em CPU. Ficam por medir FPS, pressão de memória e abertura a frio em navegadores Windows e Android com GPU física. A paridade de imagem está demonstrada para este conjunto de câmaras e condições.

## Repetir

O comando `make check` reúne os testes de compilação e dos formatos de publicação. A comparação entre versões requer uma cópia separada da 3.22 com as suas pastas `runtime/` e `dist/`, e os dois HTML completos da compilação de controlo na raiz. Usa uma pasta de trabalho vazia para a comparação.

```sh
make check
python3 tests/regression.py ../controlo-322 build build/paridade
BASELINE=../controlo-322/dist node tests/bundle.cjs
```

Para consultar os resultados anteriores, vê o [relatório da 3.22](https://github.com/hubdev-breaker/Renderware/blob/release/3.22/docs/BENCHMARKS.md).
