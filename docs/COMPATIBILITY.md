# Compatibilidade e migração

| Fluxo anterior | Na 3.25 |
| --- | --- |
| Manifesto v1 da 3.23 | Aceite diretamente. Recompila com `--cached` para atualizar o albedo do transporte |
| Variantes da 3.24 | Continuam a representar a solução que foi calculada nessa versão. Para adotar o novo cálculo, recompila a cena e prepara novamente cada variante |
| Receitas e shaders | A leitura de uma cena já compilada preserva os shaders nela contidos. A 3.25 mantém o formato dos recursos. Publicar de novo sem recompilar não aplica o novo filtro |
| `python3 compile.py cena.json Cena.html` | Mantém a interface, incluindo `--cached`, `--rig` e `--selective` |
| Recurso persistente | `python3 compile.py cena.json build/Cena.rw --cached` quando existe cache compatível |
| Publicação a partir de HTML | A entrada agora é `.rw` ou JSON de execução v1. Usa `python3 -m distribution.web_package build/Cena.rw dist` |
| JSON de execução da 3.22 | Recompila o manifesto de autoria. O motor rejeita a versão ausente ou incompatível |
| HTML para teste, com dados incorporados | Continua disponível em `build/` |
| Publicação por partes | As duas apresentações usam `dist/parts/` com nomes por conteúdo. Extrai a distribuição completa |
| Um ficheiro portátil | `--portable` adia a leitura dos blocos incorporados |
| Abertura sem ferramentas | `--no-inspector` elimina os módulos, controlos e estilos do painel |
| Compilação independente | `--data-only` grava JSON sem galeria nem laboratório |
| Modelo de edição do visor | `engine.controls.scene` com leituras imutáveis, comandos e histórico |
| Edições guardadas | Importação v1 e v2, exportação v2 |

A migração preserva os projetos Blender, os manifestos de autoria, a cache verificada e os ficheiros de edição compatíveis. Não mistures páginas, partes ou dados de execução de versões diferentes. Uma mudança de versão requer uma nova publicação. O procedimento está no [guia de recursos](ASSETS.md).

## Dependências

A compilação foi exercitada em Linux com Blender 4.3.2, Python 3.12 e g++ com C++17 e OpenMP. Os testes JavaScript usam Node 24 e carregam módulos ES diretamente. Os testes de imagem usam EGL e GLES 3 por software. O leitor requer WebGL 2, texturas 2D até 4096 px e suporte para as dimensões do volume da cena.

O perfil Light limita a resolução e reduz o custo de algumas texturas e capturas. A opção de recuperação Light também desativa antialiasing no arranque. Os valores exatos estão em [profiles.json](../contracts/profiles.json). O número máximo de luzes de área e sondas editáveis continua em 24 de cada tipo. O compilador aceita até 256 materiais na tabela principal.

## O que se mantém

A pré-híbrida é o modo inicial. A opção híbrida pode ser ativada sem abrir o painel. Uma cena intacta conserva o bake nos dois modos. Uma edição híbrida usa uma correção diferencial e capturas locais. Um novo bake no Blender continua disponível para o resultado final.

O leitor por partes funciona com os recursos locais extraídos em conjunto. Restrições do navegador a ficheiros locais ou a workers criados por Blob podem impedir parte da experiência. Para integrar diretamente módulos ES e carregar JSON por fetch, usa HTTP local ou HTTPS.

## Validação que continua em aberto

A simulação de DOM e comandos gráficos verifica o fluxo da aplicação. Os testes GLES verificam os shaders e os resultados por píxel. Falta medir a distribuição num navegador real em Windows e Android, com GPU física, incluindo arranque a frio, perda de contexto, pressão de memória e duração dos gestos. As medições de laboratório encontram-se em [BENCHMARKS.md](BENCHMARKS.md).
