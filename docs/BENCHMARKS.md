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
