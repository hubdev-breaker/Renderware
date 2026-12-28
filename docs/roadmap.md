# Renderware depois da 3.14

O [histórico até à 3.13](https://github.com/hubdev-breaker/Renderware/tree/release/3.13) preserva os estudos de radiância adaptativa, os testes de desempenho e as ferramentas da cena original. O compilador desta versão usa um manifesto por cena.

## A seguir

1. Medir o primeiro arranque, o tempo por fotograma no percentil 95 e os picos de memória em Android e numa GPU de computador. Comparar o custo das sondas no perfil Light com a versão anterior.
2. Avaliar os reflexos de objetos próximos no chão e na mesa. Usar a mesma pose em Cycles, com medições em zonas de contacto, sombras e contornos da janela.
3. Introduzir transmissão difusa em tecidos finos e testar as pregas do cortinado em contraluz. Comparar com outra cena que use o mesmo material.
4. Testar grafos mais complexos, espessura a ângulos oblíquos e dispersão em pele. Documentar os nós aceites e rejeitar ligações que o importador ainda não consiga reproduzir.

## 4.0

Compilar cinco cenas substancialmente diferentes sem alterar o núcleo. Incluir exterior com vegetação, iluminação noturna e geometria complexa. Publicar uma matriz de funcionalidades, erros e limites. A cena mínima de teste não conta como ambiente de produção.

## 4.5 e 5.0

Avaliar personagens, objetos e luzes móveis em conjunto com a iluminação estática. Para distribuição pública, estabilizar o formato e a API, documentar WebGL 2 e avaliar WebGPU com medições em dispositivos reais e projetos externos.
