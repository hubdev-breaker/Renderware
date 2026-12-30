# Arquitetura da 3.22

Há duas entradas independentes. `compile.py` produz os dados de uma cena. `runtime/engine.mjs` recebe dados compilados, um contexto WebGL 2 e funções para ler recursos. Quem usa o motor pode fornecer a própria câmara, o ciclo de atualização e a interface.

## Do Blender ao navegador

```mermaid
flowchart TD
  A["Manifesto e ficheiro Blender"] --> B["Compilador"]
  B --> C["Dados da cena"]
  C --> D["Publicação web"]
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
| `compiler/pipeline.py` | Diretório temporário, cache verificada e ordem de execução | Um ficheiro de dados por compilação |
| `compiler/blender/` | Acesso à cena Blender, malhas avaliadas, leitura dos nós e passes Cycles | Dados normalizados, imagens e amostras |
| `compiler/geometry/` | Índices, lotes, limites, catálogo e grelha de oclusão | Geometria compacta e metadados |
| `compiler/materials/` | Camadas, receitas de acabamento e parâmetros de detalhe | Mapas preparados para o motor |
| `compiler/lighting/` | Reconstrução, costuras, visibilidade, atlas, recálculo seletivo e kernels C++ | Transporte pré-calculado |
| `compiler/shader.py` e `compiler/shaders/` | Variantes GLSL e constantes da cena | Código para cada perfil |
| `compiler/build.py` | Montagem do resultado do compilador | JSON independente da apresentação |
| `distribution/` | Resolução dos módulos, referências, laboratório e formatos de publicação | HTML, ficheiros por partes ou edição portátil |
| `runtime/scene/` | Única autoridade sobre objetos, luzes, sondas e histórico | Leituras imutáveis, comandos e índice interno de transformações |
| `runtime/lighting/` | Diferenças face ao bake, fila do worker e validade das capturas | Correções de iluminação e ordem de captura |
| `runtime/renderer/webgl2/` | Programas, buffers, texturas, leitura de píxeis, contorno e passes | Imagem e amostras de diagnóstico |
| `runtime/resources/` | Descodificação binária e integridade das partes | Bytes e composição das fontes |
| `runtime/session.mjs` | Liga a cena ao cálculo da luz | Comandos públicos e estado técnico privado |
| `runtime/engine.mjs` | Ordem de cada atualização e publicação dos perfis | Uma função de desenho sem ciclo próprio |
| `player/` | Navegador, entrada, navegação, relógio, estados visíveis e perfil escolhido | Aplicação web com ou sem o inspetor |
| `tools/inspector/` | Seleção, campos, gestos, desenho SVG e apresentação dos materiais | Intenções do utilizador e opções de diagnóstico |
| `examples/` | Dados específicos de cada cena, referências e recursos de autoria | Entradas para o compilador |
| `tests/` | Casos reproduzíveis e verificações cruzadas | Evidência de integração e regressões |

## Exemplo de edição

1. O painel converte o arrasto numa posição e solicita `preview`.
2. A cena substitui a linha alterada, mantém a revisão anterior e atualiza o índice de transformações. O painel só recebe leituras imutáveis.
3. A iluminação usa a prévia durante o movimento. `cancel` repõe a revisão anterior. `commit` regista uma operação no histórico e calcula as diferenças face à cena inicial.
4. Em modo híbrido, o worker recebe o estado absoluto. Quando há várias edições, mantém um trabalho em curso e apenas o último por executar. Resultados antigos são descartados.
5. O motor desenha as faces necessárias e publica o conjunto de capturas completo. O leitor apresenta o estado da operação e o inspetor traduz a amostra em percentagens.

O ciclo de animação e os comandos do navegador ficam no leitor. Uma aplicação externa pode chamar o motor sem carregar os módulos do leitor ou do inspetor. Ver [PROGRAMMING.md](PROGRAMMING.md).
