# Renderware · Plano técnico após a 3.12

O objetivo é transformar cenas offline em experiências interativas para a Web. A Casa é a primeira cena de teste. A 4.0 fica reservada à compilação de cinco cenas distintas sem alterações ao renderer.

## 3.10 · Adaptive Radiance

O [módulo](RADIANCE.md) passou da simulação offline à leitura direta no shader WebGL 2. O resultado comprovado na Casa é a redução de 66,6% dos bytes RGB8 nas sondas, ou 41,8% relativamente ao controlo por rugosidade. A correção de sRGB melhorou os materiais do quarto. A opção adaptativa permanece separada da compactação solar e do seletor de perfil. [Imagens e erros](evaluation.json) · [Tempos](timing.json).

Otimizar a resolução de ambientes pré-filtrados já é uma prática conhecida, por exemplo no [PMREM do Three.js](https://github.com/mrdoob/three.js/blob/dev/docs/pages/PMREMGenerator.html.md). A hipótese específica a testar é que a escolha separada por sonda, rugosidade e eixo, com verificação das grelhas de interpolação e partilha entre faixas, pode melhorar a relação entre erro e memória em cenas diversas. Ainda não existe uma comparação direta com esse motor.

## 3.11 e 3.12 · Entrega conjunta

A [3.12](README.md) separa os passes de luz, aumenta a amostragem solar e testa a reconstrução da penumbra. O estúdio compara quatro materiais com Cycles. O compilador extrai parâmetros de nós compatíveis e gera código para materiais constantes. Os testes de malha verificam funcionamento e cobertura. A paridade fotográfica dessas malhas precisa de mais referências.

## 3.13 · Próximos critérios

1. Repetir os tempos em GPU física, medir p95, consumo e picos na troca de perfis. Investigar a regressão no quarto em Maximum e o custo de indexação do atlas adaptativo.
2. Medir sombras de contacto e penumbras por largura e contraste noutras geometrias. Investigar a diferença na parede e no apoio de braço sem regras por objeto ou câmara.
3. Testar um segundo conjunto de referências com folhas, pele, vidro irregular e metal escovado sob várias luzes. Medir o desvio da espessura por material face a um campo de espessura por texel. Validar o efeito da transmissão nas sombras.
4. Extrair do renderer as últimas suposições da Casa, incluindo o portal, a ordem de objetos, o conjunto de texturas, as áreas luminosas e a grelha de sondas.

## 4.0 · Compilador universal

Separar importação, validação, UVs, transporte, alocação e emissão do pacote. Remover os pressupostos das três divisões, as colisões específicas e a grelha fixa. Compilar cinco cenas substancialmente diferentes, incluindo interiores, exterior com vegetação, iluminação noturna e geometria complexa, sem código por cena. Publicar a matriz de funcionalidades, erros e limites.

## 4.5 · Dinâmica

Integrar personagens animadas, objetos e luzes móveis. Avaliar oclusão local, reflexos, sombras dinâmicas e coerência com GI estática durante movimentos e alterações do ambiente.

## 5.0 · Distribuição pública

Disponibilizar formato versionado, API, exemplos, documentação, perfis desktop e mobile, WebGPU e WebGL 2. O critério é que programadores externos consigam compilar cenas próprias e reproduzir os resultados em hardware real.
