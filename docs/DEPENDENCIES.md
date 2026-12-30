# Dependências e verificação

A política executável vive em [tests/architecture.py](../tests/architecture.py). Executa `make audit` sobre uma cópia que contenha as duas cenas publicadas. A auditoria lê as importações Python com AST e percorre os dois grafos de navegador e a entrada de preparação offline. O empacotador valida os nomes importados e recusa ciclos. Todos os módulos ativos têm de ser alcançáveis a partir de uma das entradas.

## Importações internas diretas

Cada linha permite referências dentro do próprio componente. A tabela indica as exceções para dependências externas a esse componente.

| Consumidor | Fornecedores permitidos |
| --- | --- |
| Contratos, recursos, projeção | Nenhum módulo de outra área |
| Cena e iluminação | Contratos. Apenas o leitor de correções usa também o descodificador binário de recursos |
| Backend WebGL 2 | Contratos e recursos |
| Sessão | Cena e iluminação |
| Motor | Sessão, composição de partes e backend WebGL 2 |
| Preparação offline de variantes | Biblioteca em Python, cena e iluminação em JavaScript |
| Inspetor | Apenas a matemática partilhada em `contracts/math.mjs` |
| Leitor | Contratos, motor, projeção e recursos |
| Entrada `player/inspect.mjs` | Leitor e inspetor |
| Entrada `player/viewer.mjs` | Leitor e respetivas dependências, sem ferramentas |
| Biblioteca de recursos | Contratos |
| Adaptador Blender | Materiais, contratos e biblioteca de recursos |
| Geometria do compilador | Nenhum módulo de outra área |
| Materiais do compilador | Contratos |
| Iluminação do compilador | Materiais |
| Gerador GLSL | Materiais, ficheiro de perfis e fontes GLSL |
| Montagem dos dados | Biblioteca de recursos, geometria, materiais, iluminação e gerador GLSL |
| Coordenação da compilação | Contratos, plano seletivo e processos de compilação |
| Publicação | Biblioteca de recursos, contratos e ficheiros de apresentação |
| CLI | Biblioteca de recursos, compilação e publicação opcional |

## Fronteiras que não aparecem nas importações

- O motor passa ao cálculo da luz quatro operações de armazenamento. O backend recebe parâmetros de desenho. O cálculo da luz desconhece texturas, programas e uniformes.
- O inspetor recebe a câmara por valor, um indicador de movimento e funções de leitura e comando. Os controlos que procura por identificador pertencem ao painel ou ao botão de abertura. As marcas HTML do inspetor não podem conter scripts nem manipuladores de eventos embutidos. Os módulos do painel pedem os dados ao leitor e usam a função de acesso aos controlos do painel. O contexto gráfico, o canvas e o catálogo bruto ficam fora desse contrato.
- O worker recebe dados serializáveis e transfere os buffers de saída. A função do solver tem de se manter autónoma. O teste do pacote executa o seu código serializado num contexto separado.
- A seleção de objetos, canais e sondas pertence ao painel. A interpretação dos quatro bytes de uma medição pertence a `diagnostics.mjs`.
- A biblioteca valida o tipo, a identidade e a versão dos recursos. O motor aceita a descrição de execução v1. O adaptador de navegador gere o ciclo de vida dos dados incorporados. A GPU não escreve nos dados de entrada.
- A compilação lê os perfis e as fontes GLSL a partir do projeto. Os processos de bake usam uma pasta temporária exclusiva e recebem parâmetros por ambiente. O compilador pode ser executado sem instalar o leitor.
- Os testes que comparam versões anteriores aceitam o antigo diretório `core/` apenas como entrada externa. O produto atual não carrega esse código.

## Ao introduzir código

Mantém importações estáticas relativas e exportações nomeadas. Se um módulo precisar de informação de outro domínio, identifica primeiro a autoridade existente. Expõe a leitura ou o comando mínimo e acrescenta um caso de teste. A alteração do mapa de dependências deve ficar explícita na revisão.

As verificações de nomes e operações sensíveis complementam a análise dos módulos. O conjunto de testes não prova a ausência de todos os efeitos possíveis de código arbitrário. Por isso o teste de isolamento também retira diretórios fisicamente, executa Blender, reconstrói os dados e abre uma versão sem as ferramentas.
