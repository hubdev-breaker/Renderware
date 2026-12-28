# Renderware 3.13 · Materiais na Casa

[Descarregar a versão 3.13](https://github.com/hubdev-breaker/Renderware/archive/refs/heads/release/3.13.zip) · [Roteiro](ROADMAP.md) · [3.12](https://github.com/hubdev-breaker/Renderware/tree/release/3.12) · [Adaptive Radiance](RADIANCE.md)

Extrai o ZIP e abre [index.html](index.html). Podes também abrir [player/index.html](player/index.html) diretamente, mantendo os scripts na mesma pasta. O pacote portátil tem um único HTML, funciona offline e inclui o laboratório.

Escolhe **Objetos** para visitar a consola. A garrafa é de vidro canelado, o castiçal é de latão escovado e a vela é de cera. A taça de grés tem um vidrado azul e um filete de latão. A tangerina tem casca, caule e uma folha curva. Arrasta a imagem para mudar o olhar ou move-te para ver os reflexos. **Comparar → Objetos / Vidro** abre as duas novas vistas com o divisor Cycles. **Materiais** mantém o laboratório de quatro materiais.

[![Imagem de execução da consola em Maximum](preview/objects.jpg)](preview/objects.jpg)

[Segunda posição de observação](preview/glass.jpg) · [Sala](preview/room.jpg) · [Quarto](preview/bedroom.jpg)

## Luz, espessura e reflexos

- O [gerador Blender](objects.py) acrescenta 34 868 triângulos. A cena passa a 345 714. O tampo foi separado para receber sombras de contacto com maior resolução. O atlas 4K da arquitetura mantém-se.
- A compilação local calcula luz direta e indireta separadas em Cycles com 64 amostras. O espalhamento subsuperficial fica no transporte difuso estático. **Só bake → Direta / GI / Total** permite inspecionar as componentes. O vidro e o metal puro têm pouca ou nenhuma contribuição difusa.
- Uma captura panorâmica local em HDR recebe também as fontes de área visíveis a partir da sonda. O compilador integra oito níveis de rugosidade GGX com 512 amostras. O [shader local](local.frag) calcula Fresnel, reflexão anisotrópica aproximada e uma camada de verniz separada. O programa só entra no desenho quando há lotes locais no campo de visão.
- A [medição da malha](thickness.py) usa 112 788 amostras. A espessura de uma parede da garrafa vai de 3,65 a 13,26 mm entre os percentis 5 e 95. O percurso considera até duas paredes e exclui o ar. Representá-lo pela mediana gera 4,54 mm de erro médio. A quantização do campo por texel gera 0,072 mm contra os mesmos raios perpendiculares. [Medições](thickness.json). Estes números medem a representação geométrica. A refração oblíqua continua aproximada.
- A luz filtrada pelo vidro usa uma via transparente para raios de sombra e absorção de volume. Num recorte exterior à base, o canal verde direto linear passou de 0,1267 com vidro opaco para 0,1355 com transmissão. No pacote ficou em 0,1352. A transição de 10 a 90% mede 4,77 mm na referência difusa da garrafa e 7,61 mm depois da filtragem. Na taça mede 35,42 e 35,69 mm. [Perfis de contacto e contraste](contacts.json).

## Verificação visual

O ensaio cobre 18 posições, três perfis e quatro combinações de radiância e visibilidade solar. As 216 imagens passaram a comparação entre visibilidade compacta e densa em Mesa GLES 3. Treze das dezasseis posições anteriores mantiveram exatamente os píxeis da 3.12 nos três perfis. As alterações aparecem em hall, return e rear. Os 480 ângulos por perfil não apresentaram falhas de cobertura e as 72 posições de ida e volta foram reproduzidas exatamente.

| Erro absoluto médio RGB em 255 a 1080 × 720 | Light | Medium | Maximum |
|---|---:|---:|---:|
| 3.12 · dez vistas originais | 5,962 | 5,237 | 5,152 |
| 3.13 · mesmas dez câmaras | 5,983 | 5,264 | 5,178 |
| 3.13 · Objetos | 6,100 | 5,804 | 5,806 |
| 3.13 · Vidro | 7,324 | 6,925 | 6,948 |

A referência do corredor foi recalculada com a nova geometria e o orçamento de reflexões da 3.12. As outras nove referências anteriores foram conservadas. As duas aproximações usam 64 amostras e até sete saltos. A comparação serve para localizar diferenças. Os PNG nunca entram no shader. [Avaliação por vista](evaluation.json) · [Base 3.12](baseline312.json)

## Custo e limites

O mapa local RGB8 1024 × 3072 ocupa 9 MiB de dados sem mipmaps. Vértices e índices compactados ocupam 12 405 044 bytes para a Casa completa. A alocação do driver pode ser superior. [Tempos e p95](speed.json) foram medidos com Mesa llvmpipe, sem MSAA e com sincronização. As medições variam com a carga do processador. Faltam Android real, GPU física, energia e picos de memória durante as trocas.

| Mediana por desenho nas dez posições comuns | 3.12 | 3.13 |
|---|---:|---:|
| Light · 720p · [repetição isolada](repeat-light.json) | 53,26 ms | 53,63 ms |
| Medium · 1080p | 156,70 ms | 155,66 ms |
| Maximum · 1080p | 285,98 ms | 277,87 ms |

A primeira medição em Light coincidiu com outros testes e deu 50,58 e 57,32 ms. A repetição isolada manteve a ordem 3.12, 3.13, 3.13, 3.12 e o p95 passou de 70,01 para 70,24 ms. A diferença de medianas no quarto em Maximum foi de 275,72 para 272,03 ms. O p95 do quarto nesse modo aumentou de 303,11 para 310,54 ms.

A iluminação é estática. O vidro usa uma normal de saída pré-calculada, absorção e uma sonda local que não contém os próprios objetos. A reflexão entre objetos próximos, múltiplos caminhos internos e cáusticas têm limites visíveis. A posição da sonda e a disposição das ilhas locais são ainda decisões de autoria. A regra de oclusão do portal foi extraída para [scene_layout.json](scene_layout.json). A navegação continua específica da Casa.

## Escolher o modo

O seletor no topo muda a qualidade sem reiniciar a cena, perder a posição da câmara ou sair do comparador. **Medium** é a escolha inicial. O navegador guarda a última escolha quando permite armazenamento local. A preferência antiga `max` abre em Maximum.

| Modo | Referência de desempenho | Atlas de luz e sol | Limite de imagem | Reflexos e oclusão local |
|---|---|---|---|---|
| **1 · Light** | [3.4](https://github.com/hubdev-breaker/Renderware/commit/09b2c0dc014b0be3be584c9bc4beb59dd4961694) | 2048² | 0,92 MP · escala 1,5× | Projeção das janelas e painéis como na 3.4. Até 2 sondas e 2 passos de oclusão nos materiais mais refletivos. |
| **2 · Medium** | [3.5](https://github.com/hubdev-breaker/Renderware/commit/9983fd3268ac2dcbc3b2a8b658a938c33cebe4d0) | 4096² | 2,9 MP · escala 2× | Até 4 sondas vizinhas e 4 passos de oclusão. |
| **3 · Maximum** | [3.6](https://github.com/hubdev-breaker/Renderware/commit/1b283abdf93181de4b26f1550ee33b396070b138) | 4096² | 8,29 MP · escala 3× | Ponderação espacial de até 13 das 19 sondas e até 7 passos de oclusão. |


Os limites de resolução, densidade de píxeis, atlas e amostras de [profiles.json](profiles.json) mantêm os valores da 3.7. Num ecrã 16∶9, o Light chega a 1280 × 720, o Medium a cerca de 2271 × 1277 e o Maximum a 3840 × 2160. A 3.4 original permitia até 2,9 MP. A redução do Light favorece a fluidez e pode perder detalhe fino em ecrãs grandes.

**FPS** ou **P** mantém a leitura visível até desativares o indicador. O p95 mostra o intervalo abaixo do qual ficam 95% dos últimos 120 intervalos entre desenhos. Aparece depois de dez amostras e reinicia ao mudar o perfil. A média é atualizada a cada 750 ms de movimento. Após 900 ms em repouso passa a 0.0 fps e conserva a resolução. O contador mede desenhos por segundo e não força trabalho adicional à GPU quando a câmara está parada.

- **1 / 2 / 3** selecionam o modo. **L** percorre os três.
- **T** inicia ou interrompe o percurso. **R** volta ao corredor. WASD ou o comando tátil deslocam a câmara. Arrasta para olhar. Q e E ou os botões ↑ e ↓ ajustam a altura.
- **Comparar** fixa a lente e ativa reflexos. Arrasta o divisor para ver o Cycles à esquerda e o render em direto à direita. Ao sair, o visualizador repõe o estado de **Só bake**. Os PNG não entram nos cálculos da iluminação.


## Reproduzir a versão

Usa Linux, Blender 4.3.2 com Cycles, Python 3 com NumPy, SciPy e Pillow, Make, um compilador C++17 com OpenMP, Mesa EGL/GLES 3 e Node.js. O ZIP completo inclui a cena editável expandida na raiz e a cena de partida em assets. No Git, a geometria adicional é gerada a partir da cena de partida.

```sh
make portable
node test.cjs
node studio_ui.cjs
python3 studio_test.py
python3 test_atlas.py
python3 mesh_test.py
make out/resolve.so
HOLDOUT=1 VIEWS="reading linen" blender -b out/Casa.blend --python-exit-code 1 -P reference_base.py -P reference.py -P resolve.py
python3 evaluate.py
python3 regression.py
```

Usa `make local` depois de `make portable` para refazer o transporte local. `make references` volta a renderizar as comparações. `make release` recalcula também a iluminação da arquitetura. Novos bakes ou drivers podem alterar as assinaturas RGB. Para comparar tempos, usa `python3 compare_speed.py ../work312` com uma 3.12 preparada nesse diretório. O Node simula os eventos e a gestão WebGL. O teste gráfico usa o shader real em GLES. Para testar num navegador com Playwright define CHROMIUM e executa browser_check.py.
