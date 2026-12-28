# Renderware · Plano técnico após a 3.10

O objetivo é transformar cenas offline em experiências interativas para a Web. A Casa é a primeira cena de teste. A 4.0 fica reservada à compilação de cinco cenas distintas sem alterações ao renderer.

## 3.10 · Adaptive Radiance

O [módulo](RADIANCE.md) passou da simulação offline à leitura direta no shader WebGL 2. O resultado comprovado na Casa é a redução de 66,6% dos bytes RGB8 nas sondas, ou 41,8% relativamente ao controlo por rugosidade. A correção de sRGB melhorou os materiais do quarto. A opção adaptativa permanece separada da compactação solar e do seletor de perfil. [Imagens e erros](evaluation.json) · [Tempos](timing.json).

Otimizar a resolução de ambientes pré-filtrados já é uma prática conhecida, por exemplo no [PMREM do Three.js](https://github.com/mrdoob/three.js/blob/dev/docs/pages/PMREMGenerator.html.md). A hipótese específica a testar é que a escolha separada por sonda, rugosidade e eixo, com verificação das grelhas de interpolação e partilha entre faixas, pode melhorar a relação entre erro e memória em cenas diversas. Ainda não existe uma comparação direta com esse motor.

## 3.11 · Iluminação indireta, penumbras e custo real

1. Exportar do Cycles passes separados de luz direta e indireta. Medir erro por região e por luminância, largura das penumbras, fugas de luz em contactos, comportamento em movimento e percentis altos do erro.
2. Testar resolução variável para a iluminação difusa e visibilidade com fronteiras determinadas pelas ilhas UV. Conservar as margens entre ilhas e avaliar ângulos rasantes. Na 3.10 um ensaio de redução 4K → 2K com projeção do resíduo piorou o corredor e a entrada. O Light mantém a integração anterior em espaço linear.
3. Comparar o custo do acesso aos retângulos em Android e desktop com o campo integral, a resolução comum por rugosidade e um PMREM de referência. Medir tempos GPU quando disponíveis, mediana e p95, memória total, pico durante a troca de perfil, tamanho transferido e tempo de compilação.
4. Publicar os casos piores e as sequências de teste. Manter o modo direto sempre que a técnica aumentar o custo para o perfil pretendido. Não usar filtros de pós-processamento para ocultar erros.

## 3.12 · Materiais e contrato de cena

Criar uma biblioteca de testes de pele, cera, folhas, vidro, metal escovado e verniz. Comparar com Cycles sob fontes largas e estreitas. Explicitar no contrato a transferência de cor, unidades, normais, camadas, absorção e o que o compilador não suporta. O mapeamento de normais, rugosidade e metal da cama é uma primeira amostra. Dispersão subsuperficial, transmissão, refração, anisotropia e clearcoat continuam em aberto.

## 4.0 · Compilador universal

Separar importação, validação, UVs, transporte, alocação e emissão do pacote. Remover os pressupostos das três divisões, as colisões específicas e a grelha fixa. Compilar cinco cenas substancialmente diferentes, incluindo interiores, exterior com vegetação, iluminação noturna e geometria complexa, sem código por cena. Publicar a matriz de funcionalidades, erros e limites.

## 4.5 · Dinâmica

Integrar personagens animadas, objetos e luzes móveis. Avaliar oclusão local, reflexos, sombras dinâmicas e coerência com GI estática durante movimentos e alterações do ambiente.

## 5.0 · Distribuição pública

Disponibilizar formato versionado, API, exemplos, documentação, perfis desktop e mobile, WebGPU e WebGL 2. O critério é que programadores externos consigam compilar cenas próprias e reproduzir os resultados em hardware real.
