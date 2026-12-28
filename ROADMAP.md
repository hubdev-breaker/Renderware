# Renderware · Roadmap

A versão publicada e o grau de maturidade técnica são medidas diferentes. A Casa é uma demonstração especializada de um compilador offline para WebGL 2. O objetivo é tornar o compilador utilizável por outros criadores em cenas arbitrárias.

| Etapa | Evidência atual | Critério ainda em aberto |
|---|---|---|
| 3.6 · Sombras e contactos | Visibilidade solar separada, atlas 4K, poltrona revista, métricas por região | Resolver artefactos locais sem piorar vistas anteriores |
| 3.7 · Luz e reflexos | Iluminação estática, AgX, sondas GGX, comparações diretas e duas câmaras adicionais | Validar materiais e iluminação em novas cenas e dispositivos |
| 3.8 · Materiais | A cama usa cor, normais e mapas de rugosidade e metal | Criar uma biblioteca de testes Cycles para dispersão subsuperficial, transmissão, absorção, anisotropia e camadas |
| 3.9 · Radiância adaptativa | Visibilidade solar compacta opcional e ensaio isolado de resolução angular | Medir tempo de GPU, consumo total, estabilidade em Android e generalização |
| 4.0 · Compilador universal | Trabalho futuro | Compilar cinco cenas diferentes sem ajustes no renderer, com UV, atlas, sondas e relatório de capacidades automáticos |
| 4.5 · Dinâmica | Trabalho futuro | Integrar luzes móveis, personagens, sombras e reflexos locais com a iluminação estática |
| 5.0 · Comunidade | Trabalho futuro | API, formato versionado, WebGPU e WebGL 2, testes em dispositivos e utilização independente |

## Próximos testes

1. Isolar um contrato de cena com materiais e iluminação explícitos. Remover da compilação as três zonas, a grelha e as dimensões específicas da Casa.
2. Comparar materiais Blender em interiores, exteriores, personagens, noite e geometria complexa. Manter câmaras independentes das usadas para afinação.
3. Medir erro por região, estabilidade temporal, tempo de compilação, bytes distribuídos e custo real na GPU. Publicar casos piores e médias.

Não usar pós-processamento para disfarçar erros. Cada experiência deve ter uma referência reproduzível e uma vantagem mensurável. A originalidade científica da técnica ainda não foi demonstrada.
