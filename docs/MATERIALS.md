# Materiais e elementos procedurais

O adaptador [principled.py](../compiler/blender/principled.py) lê os nós do Blender. A camada [materials](../compiler/materials/) prepara as texturas, as receitas e o detalhe de superfície. Os shaders executam a avaliação em tempo real. O painel consome uma descrição preparada por [catalog.mjs](../runtime/scene/catalog.mjs).

| Entrada | Caminho suportado |
| --- | --- |
| Cor uniforme | Principled BSDF diretamente ligado à saída, com parâmetros constantes |
| Cor em imagem | Image Texture ligada a Base Color, com leitura do espaço de cor |
| Relevo pela imagem de cor | Bump alimentado pela mesma imagem, com rugosidade e metal constantes |
| PBR com mapas | Cor, normal tangente via Normal Map e mapa comum via Separate Color com rugosidade em G e metal em B |
| Emissão | Emission com cor e potência constantes |
| Absorção | Volume Absorption com entradas constantes |
| Detalhe | Propriedade `surfaceDetail` ou perfil de acabamento aplicável ao material |

O caminho de Principled lê também IOR, verniz, anisotropia, transmissão e dispersão dentro dos limites do shader. A semelhança com o Cycles depende do material, do bake e da representação da iluminação. Os modelos de transporte são diferentes.

Cada material é guardado com identidade própria. As imagens ligam-se pelo conteúdo. Os parâmetros da iluminação dependentes da cena são guardados à parte. Para aplicar uma das receitas da biblioteca a outro material Blender, usa `apply_finish(store, identifier, mat)`. A propriedade `rw_finish` seleciona o acabamento e uma indicação explícita em `render.finishes` tem precedência. Os mapas de rugosidade e metal empacotados excluem o acabamento procedural. Ver [exemplo de reutilização](ASSETS.md).

## Como usar um gerador

1. Guarda o gerador, os parâmetros, a semente e as dependências junto do conteúdo. Produz uma malha estática avaliada pelo Blender.
2. Converte grafos de material fora do subconjunto suportado em mapas. Verifica orientação das normais, continuidade das ilhas UV e espaço de cor.
3. Associa as texturas aos nós aceites ou fornece uma tabela de materiais explícita no manifesto. Os índices pertencem ao conteúdo.
4. Compara albedo, normais, rugosidade, luz direta e indireta antes de avaliar a composição. Testa também as vistas reservadas à regressão.

Os acabamentos `grain`, `woven`, `mineral` e `pebble` produzem padrões periódicos determinísticos de relevo, variação de rugosidade e oclusão de microdetalhe. Há restrições de combinação com mapas tangentes. O compilador rejeita combinações incompatíveis. Uma textura periódica por si só não resolve descontinuidades de escala ou orientação entre superfícies.

A 3.23 preserva o mesmo subconjunto de materiais. Malhas avaliadas ficam estáticas. Grafos arbitrários do Blender e alterações procedurais contínuas em runtime exigem preparação adicional.

## Pigmento, rugosidade e transporte na 3.25

Um mapa em tons de cinzento pode controlar a cor e a altura da mesma superfície. No manifesto de autoria, `render.pigmentContrast` permite regular apenas a primeira contribuição.

```json
{
  "render": {
    "pigmentContrast": {"0": 0.32}
  }
}
```

A chave identifica o índice do material na tabela principal. O intervalo vai de 0 a 1 e o valor omitido é 1. O compilador multiplica o ganho do mapa pelo contraste e compensa a diferença no termo constante usando a luminância média do mapa. O valor zero conserva a média e elimina a modulação do pigmento. O mapa de relevo, o ficheiro original e outros materiais que usam a mesma imagem ficam intactos. Uma textura sRGB, uma curva gama, um material Principled ou um índice inválido originam um erro explícito.

Os acabamentos procedurais variam a rugosidade em proporção à suavidade disponível. Os mapas PBR em G e B continuam lineares. Nos metais, o reflexo especular conserva a cor do material. O cálculo difuso das sondas desconta a fração metálica e a transmitida para evitar que reapareçam como luz difusa.

O transporte usa aproximações de 64 × 64 texéis por mapa. As texturas de cor são descodificadas antes da redução. A projeção triplanar usa a posição de repouso, as mesmas coordenadas espelhadas e os mesmos pesos por normal que o shader. Para os restantes mapas mantém-se a transformação UV. O solver difuso não integra uma distribuição especular completa a cada ressalto.
