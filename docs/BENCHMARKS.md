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
