# Biblioteca de recursos da 3.24

O manifesto de autoria descreve o projeto Blender. O ficheiro `.rw` identifica uma cena compilada. A pasta `objects/` ao lado dos manifestos guarda os recursos partilhados. Uma cópia completa desse diretório de trabalho pode alimentar vários leitores. A distribuição para o navegador é gerada numa pasta separada.

## Começar

Na raiz do projeto completo, instala as dependências do guia de [programação](PROGRAMMING.md). Para recompilar as duas cenas a partir das fontes e da cache de transporte verificada, executa os primeiros dois comandos. Se já tens os dois manifestos e a pasta de objetos, extrai-os para `build/scenes/` e começa no terceiro comando.

```sh
python3 restore.py
make scenes
python3 -m assets build/scenes/Casa.rw
make publish
```

Para distribuir uma cena sem os exemplos, a galeria nem o Blender, basta ter o manifesto compilado, os objetos de que ele depende, Python, NumPy e os diretórios `assets/`, `contracts/`, `distribution/`, `player/` e `runtime/`. Omitir `--no-inspector` requer também as ferramentas.

```sh
python3 -m assets build/scenes/Casa.rw --copy build/subset/Casa.rw
python3 -m distribution.web_package build/subset/Casa.rw build/client --no-inspector
python3 -m distribution.web_package build/subset/Casa.rw build/offline --no-inspector --portable
```

O primeiro comando copia apenas o conjunto necessário. O segundo gera HTML e partes externas. O último produz um ficheiro portátil autónomo. Para acrescentar as referências do autor, fornece `--manifest examples/atrium/scene.json` ao publicador com os recursos de autoria disponíveis.

## Formato de armazenamento v1

| Unidade | Responsabilidade | Quando volta a ser usada |
| --- | --- | --- |
| Manifesto `.rw` | Versão, título, vistas, navegação e referências para a disposição, iluminação e programas | Outra aplicação ou conjunto de câmaras |
| `geometry` | Vértices, índices locais e número de slots da malha | Outro projeto usa o objeto, inclusive com materiais distintos |
| `material` | Parâmetros PBR, referências de imagem e acabamento aplicável | O mesmo material pode ocupar outro índice |
| `recipe` | Nome, algoritmo, semente, resolução e resultado RGBA8 | O mesmo acabamento pode servir vários materiais |
| `placement` | Ordem dos objetos, limites, nomes, páginas, associação de materiais e das camadas | O conteúdo compilado mantém a mesma disposição |
| `lighting` | Mapas, parâmetros, UV de atlas, bandas de reflexão, volumes e correções | A identidade da disposição é compatível |
| `frame` | Origem e orientação do sistema de coordenadas local no manifesto | Translação e rotação em torno de Z |
| `variant` | Rig local verificado contra a luz e os pivôs de origem | A mesma edição em qualquer referencial rígido |
| `correction` | Atlas diferencial esparso e região de oclusão opcional, associados à variante | Arranque e restauro da edição preparada |
| `programs` | GLSL, perfis e transformação de cor ligados à iluminação | A mesma compilação serve diferentes apresentações |

Cada identificador tem o tipo e um SHA-256 calculado sobre a versão, o tipo e os bytes. Os caminhos são resolvidos exclusivamente pelo armazenamento. Números de slot globais e índices de página são reconstruídos na ligação. As posições dos vértices estão em metros no espaço do mundo de origem. Os índices e slots são locais ao objeto. O registo de 36 bytes contém posição e normal em seis float32, UV de detalhe em dois float32, RGB e slot em quatro bytes. A ligação intercala a UV do bake e produz o registo de 44 bytes da GPU. As componentes numéricas multibyte usam little-endian.

Os objetos existentes são verificados antes da reutilização. A gravação troca o manifesto apenas depois de preparar os objetos. Uma interrupção pode deixar ficheiros sem referências. Esta versão preserva-os porque outros manifestos ou leitores abertos podem ainda precisar deles. Para obter uma pasta mínima, usa `--copy` com um destino vazio. O formato verifica integridade e compatibilidade. Usa apenas código, shaders e projetos de autoria fidedigna.

## Reutilizar iluminação sem um novo bake

```python
from pathlib import Path
from assets.scene import manifest, export_scene

path = Path("build/scenes/Casa.rw")
original = manifest(path)
export_scene(path, path.with_name("Visita.rw"),
             title="Visita", views=original["views"][:2])
assert manifest(path.with_name("Visita.rw"))["lighting"] == original["lighting"]
```

As vistas, a navegação e o referencial podem mudar. Para alterar objetos e fontes de área usa [variantes de iluminação](VARIANTS.md). Quando a geometria ou o material de base muda, recompila a partir da cena de autoria. Os campos compilados têm dependências espaciais. O leitor rejeita combinações incompatíveis de disposição, iluminação ou programas. O formato de edições continua a validar o título da cena de destino.

## Copiar uma malha ou um material

```python
from pathlib import Path
from assets.scene import manifest
from assets.store import Store

source = Path("build/scenes/Casa.rw")
store = Store(source.parent)
layout = store.read(manifest(source)["placement"], "placement")
piece = layout["objects"][0]
print(piece["info"]["label"], piece["geometry"])
target = Store("build/selected")
store.closure(piece["geometry"], target)
table = "local" if piece["gate"] == "local" else "main"
for slot in piece["bindings"]:
    link = layout["surface"]["tables"][table][slot]
    store.closure(link["material"], target)
```

A mesma operação está disponível na linha de comandos com `python3 -m assets build/scenes/Casa.rw --resource ID --copy build/selected`. Substitui `ID` pelo identificador completo. A consulta fica limitada aos objetos da pasta partilhada. Um material com mapas copia as imagens referenciadas e a receita. Uma malha isolada leva apenas o seu descritor, os vértices e os índices.

## Voltar a usar no Blender

O módulo [library.py](../compiler/blender/library.py) permite criar um objeto num projeto diferente, escolher novos materiais locais e atribuir um acabamento. Este exemplo pode ser executado na consola do Blender com a raiz do repositório no caminho de importação e no diretório de trabalho.

```python
import bpy
from assets.scene import manifest
from assets.store import Store
from compiler.blender.library import mesh, material

store = Store("build/scenes")
first = store.read(manifest("build/scenes/Casa.rw")["placement"], "placement")
second = store.read(manifest("build/scenes/Aurea.rw")["placement"], "placement")
source = next(o for o in first["objects"] if o["info"]["label"] == "Tapete")
fabric = second["surface"]["tables"]["main"][14]["material"]
ob = mesh(store, source["geometry"], "Estudo", [material(store, fabric, "Tecido")])
bpy.context.collection.objects.link(ob)
ob.location = tuple(-x for x in source["bounds"][:3])
```

Guarda o novo projeto e cria o seu manifesto com uma câmara. A primeira compilação calcula a iluminação nova. O teste [reuse.py](../tests/reuse.py) executa o percurso completo com três atribuições de material, incluindo mapas PBR e uma troca de receita.

A malha reutilizada é a malha estática avaliada. Conserva os detalhes geométricos e UV exportados. Não recupera modificadores, rig ou Geometry Nodes editáveis. O adaptador reconstrói entradas Principled representáveis, emissão constante e mapas PBR empacotados. Para superfícies personalizadas cuja descrição compilada é insuficiente para reconstruir o grafo Blender, fornece o material de autoria ou escolhe outro material explicitamente. Os quatro acabamentos procedurais são determinísticos e têm algoritmo versionado. Uma receita externa arbitrária precisa de um gerador compatível ou de mapas preparados antes da compilação.
