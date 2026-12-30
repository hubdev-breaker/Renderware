# Programar para o Renderware

## Primeiros passos

Instala as dependências de Python em `requirements.txt` e disponibiliza Blender e g++ no PATH. A compilação de referência usa Linux. Na raiz do projeto, gera uma cena mínima e duas apresentações a partir dos mesmos dados.

```sh
python3 restore.py
python3 compile.py examples/fixture/scene.json build/unit.json --data-only --size 256 --spp 4
python3 -m distribution.bundle build/unit.json build/unit.html
python3 -m distribution.bundle build/unit.json build/viewer.html --no-inspector
```

O primeiro HTML contém o visor. O segundo contém a navegação e a escolha de GI. É possível gerar o segundo sem a pasta `tools/`. Para gerar só os dados, bastam `compile.py`, `compiler/`, `contracts/`, as dependências de compilação e o conteúdo da cena.

Para repetir o processo com as referências opcionais do autor, passa o manifesto ao publicador.

```sh
python3 compile.py examples/aurea/scene.json build/Aurea.json --cached --data-only
python3 -m distribution.web_package build/Aurea.json dist --manifest examples/aurea/scene.json
python3 -m distribution.web_package build/Aurea.json build/portable --manifest examples/aurea/scene.json --portable
```

A CLI aceita também `python3 compile.py examples/aurea/scene.json build/Aurea.html --cached`. Esse caminho executa as duas etapas e associa automaticamente as referências. O modo por partes mantém os HTML e a pasta de recursos juntos. A edição portátil reúne tudo num ficheiro.

## A primeira integração JavaScript

Depois de gerar `build/unit.json`, serve a raiz por HTTP local. O exemplo é um módulo JavaScript de uma página na raiz com um elemento `<canvas width="960" height="640"></canvas>`. Usa o adaptador de descodificação do navegador. O resto do leitor e o inspetor ficam fora da aplicação.

```js
import {createEngine} from './runtime/engine.mjs';
import {projectionFor} from './runtime/camera.mjs';
import {createResources} from './player/resources.mjs';

const data = await (await fetch('./build/unit.json')).json();
const canvas = document.querySelector('canvas');
const gl = canvas.getContext('webgl2', {alpha: false, antialias: true});
const engine = await createEngine(gl, data, createResources(data.folder));
const [x,y,z,a,b,...lens] = data.views[0].pose;
const view = {
  pose: {x,y,z,a,b},
  projection: projectionFor(canvas.width, canvas.height, lens)
};

function tick() {
  if (engine.needsFrame()) engine.frame(view);
  requestAnimationFrame(tick);
}
tick();
```

A aplicação é dona do relógio e da câmara. Depois de mover a câmara, chama `engine.frame(view, {dirty:true})`. Quando a resolução mudar, atualiza também `view.projection`. Mantém o ciclo ativo enquanto o worker calcula a iluminação e as sondas são recapturadas.

## Editar sem painel

```js
const {scene, setHybrid, status} = engine.controls;
setHybrid(true);
if (scene.snapshot().lights.length) {
  scene.preview('lights', 0, 'gain', 0.5);
  scene.commit();
}
console.log(status().state);
const edits = scene.exportRig();
```

Uma sequência de `preview` seguida de `commit` cria uma única entrada no histórico. Usa `cancel` para abandonar um gesto e `undo` para desfazer uma alteração já confirmada. Uma aplicação pode apresentar a própria interface usando `scene.catalog`, `scene.material` e o [contrato da cena](CONTRACT.md).

## Linguagens e limites

| Tarefa | Linguagem ou formato | Onde colocar o código |
| --- | --- | --- |
| Aplicação web e controlos | JavaScript ES modules | Aplicação do consumidor ou `player/` |
| Projeto TypeScript | TypeScript compilado para JavaScript pelo consumidor | Fora do empacotador interno |
| Descrição da cena e edições | JSON | Projeto de conteúdo |
| Geradores de modelos e materiais | Python do Blender, Geometry Nodes ou outra ferramenta que produza a entrada admitida | Projeto de conteúdo |
| Normalização e compilação | Python | `compiler/` |
| Núcleos de cálculo offline | C++17 com OpenMP | `compiler/lighting/` |
| Shading | GLSL ES 3.00 | `compiler/shaders/` |

O empacotador interno aceita importações relativas estáticas numa linha, com nomes entre chavetas, e exportações nomeadas de funções ou constantes. Um projeto externo pode consumir diretamente os módulos ES. O worker do navegador executa JavaScript. C++ é usado na compilação offline. Esta versão não fornece uma API WebAssembly, WebGPU ou um SDK TypeScript.
