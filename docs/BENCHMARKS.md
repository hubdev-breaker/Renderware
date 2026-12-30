# Verificação da 3.22 face à 3.21

A separação preservou os dados e as imagens que medimos. A auditoria de dependências passou. A equivalência de desempenho em equipamentos físicos continua por demonstrar. Os [resultados numéricos](regression322.json) incluem as duas séries de tempos, os registos do cálculo de iluminação e as assinaturas dos desenhos.

## Isolamento

- `make audit` verificou 36 módulos JavaScript com 50 dependências internas diretas e 41 módulos Python com 33. Não encontrou infrações às [regras declaradas](DEPENDENCIES.md). Rejeitou as 24 violações introduzidas em cópias de teste. Entre os casos rejeitados estão acesso direto ao WebGL, leitura de controlos externos, scripts embutidos no painel e importações circulares. A análise estática cobre os grafos e padrões especificados. Código novo ou formas de acesso indireto exigem revisão.
- A cena mínima compilou em Blender apenas com o compilador e os contratos. O publicador criou um leitor sem instalar as ferramentas. Uma segunda cena gerada pelo teste exerceu posições deslocadas, escalas não uniformes, textura incorporada e uma distribuição diferente de sondas. O teste de novo bake verificou alterações seletivas e preservação da origem.
- O motor correu sem DOM com WebGL simulado nas duas cenas. Exercitámos leituras imutáveis, isolamento entre sessões, histórico, inversão de uma troca de perfil falhada, 500 ciclos em repouso por cena e 12 perfis por cena. Verificámos os leitores com e sem inspetor, edição, cancelamento, GI, recuperação e arranque por ligação.
- Os testes rejeitaram 28 manifestos inválidos e executaram 40 500 passos de navegação e 1 781 amostras de percurso. Foram simuladas falhas de leitura, corrupção, limites de textura, memória, descodificação e perda de contexto.
- O carregamento por partes e o formato portátil passaram a validação de integridade. Uma nova execução de `make portable` num diretório limpo reproduziu byte a byte os HTML completos, o leitor por partes, a versão portátil e o leitor sem inspetor a partir das mesmas entradas e da cache verificada. Os 41 ficheiros de dados da Casa e os 24 da Áurea mantiveram os mesmos bytes da 3.21. Cada HTML de entrada por partes cresceu 16 425 bytes sem compressão. A transferência inicial continuou a usar 23 ficheiros na Casa e 15 na Áurea na simulação.

## Fidelidade

| Ensaio | Casa | Áurea |
| --- | ---: | ---: |
| Campos compilados iguais por cena, incluindo shaders | 42/42 | 42/42 |
| Câmaras | 16 | 10 |
| Imagens estáticas e de diagnóstico idênticas | 74/74 | 50/50 |
| Edições com dados híbridos idênticos | 5/5 | 5/5 |
| Imagens híbridas idênticas | 5/5 | 5/5 |
| Erro médio absoluto das edições face às referências Cycles, em 255 | 7,90 | 9,92 |

Comparamos RGB a 384 × 256 com Mesa GLES 3. Cada câmara passou por Light, Medium, Maximum e Medium com MSAA 4×. Por cena, acrescentámos três combinações compactas ou adaptativas e sete canais de inspeção. Os cinco ensaios híbridos desligaram uma luz, mudaram a sua cor, deslocaram a luz, moveram um objeto e removeram um objeto. As imagens com novas capturas locais coincidiram com os registos da 3.21 em `docs/gi/`. Usámos as referências Cycles já arquivadas. A igualdade entre versões conserva as diferenças visuais anteriores face a Cycles.

Como verificação adicional, as doze combinações de perfil, compactação e radiância adaptativa por cena compilaram e produziram imagens a 540 × 360. Os testes de imagem usam os dados e shaders compilados diretamente em GLES. Em separado, repetimos os movimentos da câmara na aplicação JavaScript com um contexto simulado. A assinatura dos argumentos de desenho indexado e dos valores dos uniformes coincidiu nas doze execuções de cada cena. O segmento registado incluiu 3 483 desenhos na Casa e 4 499 na Áurea.

## Tempos observados

Mesa em CPU, 384 × 256, Medium, câmara 2 da Casa e 0 da Áurea. A edição é um deslocamento de luz. Por condição, seis pares de aquecimento e vinte pares com ordem alternada e sincronização por `glFinish`. Medianas em milissegundos. A variação emparelhada é a mediana das variações de cada par, calculada antes de agregar os tempos.

| Cena e estado | Tempo decorrido 3.21 → 3.22, 4 threads | Variação emparelhada | Tempo de CPU 3.21 → 3.22, 1 thread |
| --- | ---: | ---: | ---: |
| Casa original | 142,95 → 153,54 | +9,47% | 291,50 → 352,40 |
| Casa editada | 147,59 → 139,29 | −11,83% | 273,12 → 240,53 |
| Áurea original | 422,64 → 540,26 | +17,57% | 991,12 → 1 135,63 |
| Áurea editada | 489,85 → 513,12 | +2,22% | 867,51 → 887,52 |

Na segunda série invertemos a versão que abre o primeiro contexto e medimos o tempo do processo. As duas séries medem o executável Python de teste a desenhar os mesmos dados e shaders em dois contextos de software. A diferença nas cenas originais merece investigação. Este teste não executa o leitor JavaScript, pelo que não permite atribuir a diferença à reorganização do código. Também não mede FPS num navegador.

Em Node, repetimos três vezes a sequência 3.21, 3.22, 3.22 e 3.21. Cada execução mediu 20 blocos de 120 movimentos depois de seis blocos de aquecimento. As medianas abaixo agregam as seis medições centrais por versão. O intervalo mostra os extremos dessas medições, em milissegundos por fotograma, com WebGL simulado.

| Preparação dos comandos em JavaScript | 3.21 | 3.22 |
| --- | ---: | ---: |
| Casa | 0,126 (0,074–0,232) | 0,107 (0,071–0,248) |
| Áurea | 0,129 (0,091–0,141) | 0,110 (0,089–0,194) |

Na primeira série a preparação dos comandos na Áurea demorou mais na 3.22. A diferença não se manteve nas duas repetições. O cálculo de 20 edições de iluminação somou 11 669 ms na 3.21 e 11 292 ms na 3.22, excluindo o aquecimento. A dispersão e o número de repetições não permitem garantir uma aceleração.

## Reproduzir

As pastas de controlo devem conter os dois HTML autónomos gerados por `compile.py` com as referências, sem distribuição por partes. Inclui também `core/` e `dist/` da 3.21 no controlo. Os resultados temporários de cada versão devem ficar separados. A primeira comparação escreve novos ficheiros numa pasta de trabalho vazia.

```sh
make audit
make isolation
make portable
python3 tests/regression.py ../controlo-321 build build/paridade
BASELINE=../controlo-321/dist node tests/bundle.cjs
SIZE=384x256 CAMERA=2 LP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 PAIRS=20 PROFILE=medium python3 tests/paired.py ../controlo-321/Casa.html build/Casa.html
HYBRID=build/paridade/final/Aurea-light.job SIZE=384x256 CAMERA=0 LP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 PAIRS=20 PROFILE=medium python3 tests/paired.py ../controlo-321/Aurea.html build/Aurea.html
```

Para a segunda série define `CPU_TIME=1` e `LP_NUM_THREADS=1` e inverte os argumentos dos HTML. Para testar o cálculo isolado usa `WARM=1 node tests/edits.cjs build/paridade/final` e `WARM=1 node tests/edits.cjs build/paridade/legacy ../controlo-321/core`.

Antes de concluir sobre desempenho real, repetir a abertura a frio, navegação e edições nas duas versões no mesmo equipamento físico Windows e Android. Medir tempos mediano e p95, memória máxima, tempo até ao primeiro fotograma e latência desde a edição até às capturas completas.
