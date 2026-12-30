# Arquitetura da 3.25

A compilação e a execução são independentes. `compile.py` produz os dados de uma cena. `runtime/engine.mjs` recebe dados compilados, um contexto WebGL 2 e funções para ler recursos. Quem usa o motor pode fornecer a própria câmara, o ciclo de atualização e a interface.

## Do Blender ao navegador

```mermaid
flowchart TD
  A["Manifesto e ficheiro Blender"] --> B["Compilador"]
  B --> C["Manifestos e recursos partilhados"]
  C --> D["Publicação web"]
  C --> V["Preparação opcional de variantes"]
  V -->|"Correção local"| D
  C --> X["Reutilização no Blender"]
  E["Referências e laboratório"] --> D
  D --> F["Leitor"]
  F --> G["Motor"]
  F --> H["Inspetor opcional"]
  H -->|"Comandos"| F
  G --> I["Estado da cena"]
  I -->|"Revisão"| J["Iluminação"]
  J -->|"Campo e sondas"| K["WebGL 2"]
  I -->|"Transformações"| K
```

As setas mostram o fluxo de dados. As importações permitidas constam em [DEPENDENCIES.md](DEPENDENCIES.md).

## Responsabilidades

| Componente | Autoridade | O que entrega |
| --- | --- | --- |
| `contracts/` | Manifesto, perfil, formato de edição e convenções matemáticas | Validação, limites e operações puras |
| `assets/` | Identidade, leitura, integridade, ligação e cópia dos recursos | [Biblioteca v1](ASSETS.md) e dados de execução |
| `compiler/pipeline.py` | Diretório temporário, cache verificada e ordem de execução | Publicação do manifesto por último |
| `compiler/blender/` | Acesso à cena Blender, malhas avaliadas, leitura dos nós e passes Cycles | Dados normalizados, imagens e amostras |
| `compiler/geometry/` | Índices, lotes, limites, catálogo e grelha de oclusão | Geometria compacta e metadados |
| `compiler/materials/` | Camadas, receitas de acabamento e parâmetros de detalhe | Mapas preparados para o motor |
| `compiler/lighting/` | Reconstrução, costuras, visibilidade, atlas, recálculo seletivo e kernels C++ | Transporte pré-calculado |
| `compiler/shader.py` e `compiler/shaders/` | Variantes GLSL e constantes da cena | Código para cada perfil |
| `compiler/build.py` | Montagem do resultado do compilador | Dados binários para a biblioteca |
| `distribution/` | Resolução dos módulos, referências, laboratório e formatos de publicação | HTML com partes endereçadas pelo conteúdo ou edição portátil |
| `runtime/scene/` | Única autoridade sobre objetos, luzes, sondas e histórico | Leituras imutáveis, comandos e índice interno de transformações |
| `runtime/lighting/` | Diferenças face ao bake, fila do worker e validade das capturas | Correções de iluminação e ordem de captura |
| `runtime/renderer/webgl2/` | Programas, buffers, texturas, leitura de píxeis, contorno e passes | Imagem e amostras de diagnóstico |
| `runtime/resources/` | Descodificação binária e integridade das partes | Bytes e composição das fontes |
| `runtime/session.mjs` | Liga a cena ao cálculo da luz | Comandos públicos e estado técnico privado |
| `runtime/engine.mjs` | Ordem de cada atualização e publicação dos perfis | Uma função de desenho sem ciclo próprio |
| `player/` | Navegador, entrada, navegação, relógio, estados visíveis e perfil escolhido | Aplicação web com ou sem o inspetor |
| `tools/variants/` | Preparação offline com o mesmo cálculo de diferenças e solver da execução | Variante e correção opcionais |
| `tools/inspector/` | Seleção, campos, gestos, desenho SVG e apresentação dos materiais | Intenções do utilizador e opções de diagnóstico |
| `examples/` | Dados específicos de cada cena, referências e recursos de autoria | Entradas para o compilador |
| `tests/` | Casos reproduzíveis e verificações cruzadas | Evidência de integração e regressões |

## Separação entre compilação e publicação

O compilador escreve recursos binários. As tabelas de materiais, UV de atlas e bandas de reflexão são ligadas no carregamento da biblioteca. A aplicação não volta a interpretar um HTML para recuperar dados. O formato de autor, a biblioteca compilada e a edição para o navegador são três etapas com responsabilidades distintas.

No navegador, o motor lê os dados de entrada sem apagar campos. Duas sessões podem partilhar a mesma descrição. Cada sessão mantém a sua própria memória gráfica, fila de atualizações e histórico. Só o leitor autónomo pode libertar as secções de arranque do seu HTML depois do primeiro carregamento.

A [variante](VARIANTS.md) acrescenta uma descrição de edição e uma correção ligada por identidade. O proprietário das coordenadas é a cena. O motor converte a câmara externa à entrada. A iluminação escolhe entre uma correção preparada e o cálculo da edição. O backend recebe o mesmo contrato nos dois percursos.

## Exemplo de edição

1. O painel converte o arrasto numa posição e solicita `preview`.
2. A cena substitui a linha alterada, mantém a revisão anterior e atualiza o índice de transformações. O painel só recebe leituras imutáveis.
3. A iluminação usa a prévia durante o movimento. `cancel` repõe a revisão anterior. `commit` regista uma operação no histórico e calcula as diferenças face à cena inicial.
4. Em modo híbrido, o worker recebe o estado absoluto. Quando há várias edições, mantém um trabalho em curso e apenas o último por executar. Resultados antigos são descartados.
5. O motor desenha as faces necessárias e publica o conjunto de capturas completo. O leitor apresenta o estado da operação e o inspetor traduz a amostra em percentagens.

O ciclo de animação e os comandos do navegador ficam no leitor. Uma aplicação externa pode chamar o motor sem carregar os módulos do leitor ou do inspetor. Ver [PROGRAMMING.md](PROGRAMMING.md).

## Visibilidade das sondas na 3.25

O contrato puro em `contracts/capture.mjs` testa a esfera de cada desenho contra os quatro planos laterais e o ápice da face cúbica. O módulo de iluminação verifica os limites anterior e atual. A remoção só tem limites anteriores. A transformação inclui a maior escala do objeto.

Numa sonda fixa, uma face que pode ver a silhueta requer a comparação entre a geometria original e a atual. Quando a visibilidade permanece igual, a face ainda recebe a diferença da iluminação e dos emissores. Uma sonda deslocada requer captura absoluta. O backend WebGL 2 guarda a referência por face e invalida-a quando muda a resolução do atlas. O inspector não calcula visibilidade nem gere o cache.
