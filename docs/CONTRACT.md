# Contrato de integração da 3.22

## Dados da cena

O manifesto aponta para um ficheiro Blender e contém pelo menos uma vista. Cada pose contém `[x,y,z,yaw,pitch]` e pode incluir `[f,cx,cy]` em unidades do sensor de referência 1536 × 1024. O espaço é métrico, Z vertical, +Y em frente com yaw zero. Os ângulos da câmara são radianos. As rotações XYZ dos objetos são graus e compõem-se na ordem Rz Ry Rx.

O resultado de `--data-only` é JSON com geometria, imagens codificadas, perfis, código dos shaders, materiais, iluminação e informação para edições. A publicação pode adicionar referências e o laboratório do manifesto original. O formato de dados compilados é interno à versão. O formato persistente das edições tem uma versão própria.

O motor consome os buffers de entrada e liberta campos grandes após a transferência. Para abrir duas instâncias completas, cria uma entrada independente para cada uma. Evita clonar os buffers durante o desenho.

## API da cena

Obtém `scene` de `engine.controls`. Um índice é local à lista atual. Depois de carregar um ficheiro, remover um item ou navegar no histórico, volta a consultar a lista.

| Operação | Resultado |
| --- | --- |
| `scene.snapshot()` | Estado imutável das listas `assets`, `lights` e `probes` |
| `scene.catalog[i]` e `scene.material(i, slot)` | Metadados, dimensões, triângulos e descrição do material |
| `scene.preview(group, i, action, value)` | Atualização visível que preserva a revisão anterior |
| `scene.commit()` e `scene.cancel()` | Uma alteração de histórico ou reposição da revisão |
| `scene.history()`, `undo()`, `redo()`, `reset()` | Navegação até 40 operações e regresso à cena inicial |
| `scene.add(group, camera)` | Cria uma luz ou sonda e devolve o índice. A câmara fornece eye, F, R, U, shift e scale |
| `scene.remove(group, i)` | Retira uma luz ou sonda. Para uma malha, preserva o índice e marca a geometria como oculta |
| `scene.exportRig()` e `scene.importRig(data)` | Cópia independente e aplicação validada de um conjunto de edições |
| `engine.controls.setHybrid(boolean)` | Escolha explícita da GI. A pré-híbrida é a opção inicial |
| `engine.controls.recapture(i)` | Pede nova captura de uma sonda |
| `engine.controls.status()` | Estado, revisão, edições, trabalho pendente e capturas |

Usa `position` com três coordenadas, `rotation` com ângulos absolutos ou `spin` com rotação relativa ao início do gesto. A ação `scale` recebe três fatores para um objeto, dois comprimentos para uma luz ou um raio para uma sonda. Só as luzes aceitam `gain` e `color`. A cor do seletor é RGB normalizado, convertido com a curva existente de expoente 2,2 e preservação do pico. `hidden` recebe um booleano para objetos.

## Persistência

O ficheiro de edição v2 tem `version`, `scene`, `objects`, `lights` e `probes`. Um objeto alterado guarda nome, pivô original, posição, rotação, escala e visibilidade opcional. Uma luz de área inclui posição, dois semieixos, normal, radiância, ganho e origem. Uma sonda inclui posição, limites, raio e origem. A origem −1 indica uma nova entrada. A v1 permite recuperar luzes e sondas sem transformações de malhas.

O leitor verifica o título, as origens e os pivôs disponíveis. A compilação verifica o manifesto e o ficheiro de edições antes de aplicar as mudanças em memória no Blender. O título e a posição original ainda não constituem um identificador persistente entre revisões de um modelo. Conserva os originais que deram origem a cada edição.
