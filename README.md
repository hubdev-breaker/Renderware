# Renderware 3.10 · Adaptive Radiance

Compilador offline de iluminação para WebGL 2. **Casa** é a demonstração interativa. O módulo de radiância já funciona com campos externos. A compilação da cena completa ainda depende da Casa.

[Como reutilizar o módulo](RADIANCE.md) · [Plano de desenvolvimento](ROADMAP.md) · [Métricas por vista](evaluation.json) · [Tempos de desenho](timing.json) · [Versão 3.9](https://github.com/hubdev-breaker/Renderware/tree/release/3.9)

[![Sala da Casa em Maximum](preview/room.jpg)](preview/room.jpg)

## Experimentar

Abre [index.html](index.html) ou [player/index.html](player/index.html) após extrair o projeto. No repositório conserva todos os scripts na pasta player. A edição portátil Casa.html funciona sozinha e sem rede.

- **Adaptive Radiance** ou **G** troca as sondas completas pelo atlas adaptativo. Em ecrãs pequenos o botão diz **Adaptive**. Também funciona no comparador Cycles, com o mesmo enquadramento.
- **Compacto** controla apenas a visibilidade solar. Pode ser combinado com o atlas em Light, Medium e Maximum.
- **Quarto** leva à cama. A porta fica à direita da estante. **Comparar** permite escolher oito câmaras e deslocar o divisor.
- Ambas as opções de memória começam desligadas. Cada troca substitui apenas os mapas necessários e mantém os anteriores até concluir o carregamento. Uma falha de alocação cancela a troca.

## O que o compilador faz

Para cada uma das 19 sondas e 9 faixas GGX, o compilador testa resoluções independentes em azimute e elevação. Ajusta as amostras à reconstrução bilinear, testa o erro e combina faixas compatíveis. Não recebe coordenadas da Casa nem imagens das câmaras. O shader lê o retângulo escolhido diretamente, com uma amostra bilinear por sonda consultada. Na [experiência anterior](angular.py), o campo voltava à resolução original antes de entrar no shader.

| Textura de radiância RGB8 | Bytes com margens | Redução face à 3.9 |
|---|---:|---:|
| Campo integral da 3.9 e modo direto da 3.10 | 9 554 112 | — |
| Melhor resolução válida comum às sondas, por rugosidade | 5 484 768 | 42,6% |
| Adaptive Radiance · 842 × 1264 | 3 192 864 | 66,6% |

O atlas adaptativo ocupa menos 41,8% que o controlo por rugosidade. Este controlo interno usa o mesmo filtro, limites de erro e empacotamento. A tabela de 171 retângulos representa mais 2 736 bytes em vec4. Os tamanhos excluem alinhamento e conversões do driver. Um dispositivo pode alocar quatro canais para RGB8. A edição portátil cresceu 1,60 MB porque guarda as duas representações para comparação. A GPU mantém apenas o campo escolhido após cada troca.

O limite por faixa é 0,50 de erro médio absoluto nos centros e 8 de pico na interpolação ideal, em códigos logarítmicos de 8 bits. A compilação com controlo e verificação do PNG demorou cerca de oito segundos nesta execução. Estes limites não se aplicam aos píxeis depois da transformação de cor. O módulo não calcula GI dinâmica. A [visibilidade solar](adaptive.py) continua independente, com 4 → 1 MiB em Light e 16 → 2 MiB nos outros perfis.

## Fidelidade ao Cycles

Erro absoluto médio RGB em 10 vistas a 1080 × 720, escala de 0 a 255. Quanto menor, melhor. A última coluna mede a diferença entre modos da 3.10 nas 16 poses. Os testes incluem a manta e a zona de leitura, que não entram na compilação.

| Perfil | 3.9 | 3.10 direta | 3.10 adaptativa | Diferença média entre modos |
|---|---:|---:|---:|---:|
| Light | 6,0288 | 5,9737 | 5,9747 | 0,0188 |
| Medium | 5,2953 | 5,2516 | 5,2523 | 0,0528 |
| Maximum | 5,2100 | 5,1654 | 5,1661 | 0,0440 |

A melhoria média vem da conversão sRGB correta da textura de cor da cama. A vista da cama em Maximum passou de 5,147 para 4,821. As sondas pré-calculadas distribuídas continuam a ser as da 3.9. Uma nova compilação integral também aplica sRGB ao transporte refletido e pode mudar estas métricas.

[![Cama · Maximum com Adaptive Radiance ativo](preview/bed-adaptive.png)](preview/bed-adaptive.png)

No modo direto, 13 das 16 poses por perfil ficaram idênticas à 3.9. Quarto, cama e manta melhoraram nos três perfis. A opção adaptativa alterou alguns reflexos. O pico observado na comparação entre modos foi de 8 níveis num canal. Ativar a visibilidade compacta conservou todos os píxeis em ambos os casos. O relatório inclui recortes de sol no chão e na parede, apoio de braço, mesa e sombra de contacto. As médias não demonstram ausência de regressões locais noutras vistas.

Cada perfil com Adaptive Radiance e Compacto passou 480 ângulos sem falhas de cobertura e repetiu 72 fotogramas exatamente. [Light](stability-adaptive-light.json) · [Medium](stability-adaptive-medium.json) · [Maximum](stability-adaptive-maximum.json). O teste Node simula DOM e WebGL. A execução real em Chrome e Android continua pendente.

Os ficheiros [research.json](research.json), [performance.json](performance.json) e [comparison.json](comparison.json) preservam as referências anteriores. A [avaliação 3.10](evaluation.json) identifica os resultados atuais.

## Tempo por fotograma

Mediana em milissegundos, Mesa llvmpipe GLES 3, sem MSAA, com sincronização. Medição direta, adaptativa, adaptativa, direta. São 40 desenhos por condição nas dez vistas comuns e 16 no quarto. Compacto desligado.

| Perfil | Casa direta | Casa adaptativa | Quarto direto | Quarto adaptativo |
|---|---:|---:|---:|---:|
| Light · 720p | 54,15 | 63,50 | 57,58 | 65,67 |
| Medium · 1080p | 175,91 | 150,39 | 176,30 | 173,40 |
| Maximum · 1080p | 300,61 | 317,91 | 268,69 | 296,81 |

A leitura indireta foi mais lenta em Light e Maximum neste ensaio por software. O resultado em Medium exige repetição em GPU física. A vantagem demonstrada é a redução de memória da textura. Não medimos superioridade face a motores comerciais.

## Escolher o modo

O seletor no topo muda a qualidade sem reiniciar a cena, perder a posição da câmara ou sair do comparador. **Medium** é a escolha inicial. O navegador guarda a última escolha quando permite armazenamento local. A preferência antiga `max` abre em Maximum.

| Modo | Referência de desempenho | Atlas de luz e sol | Limite de imagem | Reflexos e oclusão local |
|---|---|---|---|---|
| **1 · Light** | [3.4](https://github.com/hubdev-breaker/Renderware/commit/09b2c0dc014b0be3be584c9bc4beb59dd4961694) | 2048² | 0,92 MP · escala 1,5× | Projeção das janelas e painéis como na 3.4. Até 2 sondas e 2 passos de oclusão nos materiais mais refletivos. |
| **2 · Medium** | [3.5](https://github.com/hubdev-breaker/Renderware/commit/9983fd3268ac2dcbc3b2a8b658a938c33cebe4d0) | 4096² | 2,9 MP · escala 2× | Até 4 sondas vizinhas e 4 passos de oclusão. |
| **3 · Maximum** | [3.6](https://github.com/hubdev-breaker/Renderware/commit/1b283abdf93181de4b26f1550ee33b396070b138) | 4096² | 8,29 MP · escala 3× | Ponderação espacial de até 13 das 19 sondas e até 7 passos de oclusão. |


Os limites de resolução, densidade de píxeis, atlas e amostras de [profiles.json](profiles.json) mantêm os valores da 3.7. Num ecrã 16∶9, o Light chega a 1280 × 720, o Medium a cerca de 2271 × 1277 e o Maximum a 3840 × 2160. A 3.4 original permitia até 2,9 MP. A redução do Light favorece a fluidez e pode perder detalhe fino em ecrãs grandes.

**FPS** ou **P** mantém a leitura visível até desativares o indicador. A média é atualizada a cada 750 ms de movimento. Após 900 ms em repouso passa a 0.0 fps e conserva a resolução. O contador mede desenhos por segundo e não força trabalho adicional à GPU quando a câmara está parada.

- **1 / 2 / 3** selecionam o modo. **L** percorre os três.
- **T** inicia ou interrompe o percurso. **R** volta ao corredor. WASD ou o comando tátil deslocam a câmara. Arrasta para olhar. Q e E ou os botões ↑ e ↓ ajustam a altura.
- **Comparar** fixa a lente e ativa reflexos. Arrasta o divisor para ver o Cycles à esquerda e o render em direto à direita. Ao sair, o visualizador repõe o estado de **Só bake**. Os PNG não entram nos cálculos da iluminação.


## Cena e compilação

O modelo enviado da cama mantém os 98 594 triângulos e as coordenadas UV originais. As três texturas de execução foram reduzidas para 1024². A rugosidade controla o brilho e seleciona a faixa GGX aproximada. O shader reconstrói a base das normais a partir das derivadas. O GLB original permanece disponível para novas compilações.

A cena tem 310 846 triângulos. A aplicação descarta grupos fora da câmara, testa a visibilidade da cama pela porta e desenha os móveis antes das paredes. A luz é estática, com visibilidade solar, iluminação difusa pré-calculada pelo Cycles, reflexos locais e transformação de cor AgX. As portas ficam abertas. A compilação pressupõe três divisões iluminadas, uma grelha regular de sondas, ilhas retangulares da casa e um bloco de 1024² para as ilhas da cama. Ao alterar a planta, revê as colisões, os limites das divisões e o cálculo da luz. Requer WebGL 2 com texturas 2D de 4096 px e volume 3D de 140 × 488 × 72.

No GitHub, o GLB e o ficheiro Blender estão divididos em três partes cada. Executa `make restore` para os reunir. A compilação normal já inclui este passo. O ZIP do projeto contém os ficheiros inteiros.

Para compilar a cena completa usa Linux, Git, Make, Blender 4.3.2 com Cycles, Python 3 com NumPy, SciPy e Pillow, g++ com C++17 e OpenMP, Node.js e Mesa com EGL e GLES 3. Para reconstruir a geometria procedural, usa também ImageMagick.

```sh
make release
```

Para reproduzir o campo distribuído sem recalcular a luz, na raiz do repositório ou do ZIP completo, executa os comandos seguintes. No repositório, recupera as duas referências adicionais com Blender. No ZIP, as dez referências já estão em comparisons.

```sh
make restore
mkdir -p out
blender -b assets/Casa.blend --python-exit-code 1 -P export.py
cp assets/*.png assets/*.json out/
if test -d comparisons; then
    cp comparisons/*-cycles.png out/
else
    node -e "const fs=require('node:fs'),refs=JSON.parse(fs.readFileSync('player/refs.js','utf8').split('refsData=')[1].slice(0,-1));for(const [k,v] of Object.entries(refs))fs.writeFileSync('out/'+k+'-cycles.png',Buffer.from(v.split(',')[1],'base64'))"
    make out/resolve.so
    HOLDOUT=1 VIEWS="reading linen" blender -b assets/Casa.blend --python-exit-code 1 -P reference.py -P resolve.py
fi
make web
node test.cjs
python3 test_atlas.py
python3 evaluate.py
python3 regression.py
python3 time_profiles.py
```

Os resultados ficam em out. As 192 assinaturas RGB correspondem ao campo distribuído e ao driver de teste. Alterações de hardware, versões de bibliotecas e novos bakes podem dar valores diferentes. Para executar o teste de navegador opcional, instala Playwright e define CHROMIUM com o caminho do executável antes de correr browser_check.py.
