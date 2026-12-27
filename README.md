# Renderware · Casa Spatial · Step 3.2

Estudo de navegação contínua em primeira pessoa entre um corredor e uma sala de leitura. O cenário foi reconstruído de raiz a partir de duas referências. A porta fica aberta.

## Abrir

Extrai o ZIP e abre **Casa.html** num navegador com WebGL 2. O ficheiro contém a malha, as texturas e o código. Funciona sem servidor e sem rede. No Android, extrai primeiro e abre no navegador em vez de usar a pré-visualização do Drive.

- WASD para andar. Arrasta a imagem ou usa as setas para olhar. Shift acelera.
- Q e E alteram a altura. Baixa a câmara se estiver acima da porta.
- T inicia ou interrompe o percurso de 40 segundos. R volta ao início.
- No ecrã tátil usa o círculo à esquerda, arrasta com o outro dedo e usa as setas à direita para subir ou descer.

## O que é pré-calculado

A malha define a posição e a visibilidade de cada superfície. O programa em C++ calcula com Embree 4 a luz das janelas, a visibilidade do sol e a oclusão ambiente, em 8097 regiões de um atlas de 4096 × 4096. O shader combina estes dados com materiais procedurais, iluminação indireta aproximada e reflexos dependentes do observador. Há 28 746 triângulos. O exterior é um fundo com paralaxe aproximada, inacessível ao jogador.

A iluminação é fixa. Esta versão não reutiliza as capturas RGB-D do Step 2. Para medir a fidelidade ao Cycles é preciso recuperar o projeto original, alinhar as câmaras e confrontar capturas independentes. A validação abaixo deteta buracos e regressões de navegação, não mede equivalência fotográfica.

## Reproduzir

Linux x86-64 com Python 3, NumPy, SciPy, Pillow, GNU Make, G++ com OpenMP e libembree4.so.4. Para testar usa Node.js e Mesa com EGL e OpenGL ES 3.

```sh
make
make check
```

A saída é out/Casa.html. Para iterar só nos shaders, HTML ou controlos depois de uma compilação, usa python3 build.py. As imagens em out/ são geradas por verify.py com os mesmos shaders e dados do HTML. O teste desenha seis vistas e procura píxeis sem cobertura em 320 ângulos. test.cjs verifica o conteúdo integrado, o percurso e as colisões.

## Histórico Git

O ZIP inclui uma cópia Git autónoma. Para recuperar a branch main e a tag v3.2.0, executa na pasta extraída

```sh
git clone Casa-Spatial.bundle Casa-Spatial
cd Casa-Spatial
git log --oneline
```

## Repositório

O destino é [hubdev-breaker/Renderware](https://github.com/hubdev-breaker/Renderware). Para continuar o desenvolvimento depois da publicação, clona o repositório remoto. O ficheiro bundle preserva os commits locais da produção.
