# Few-shot com normas CONTRAN (abandonado)

Tentativa de alimentar o VLM de classificação com imagens/texto do
Manual Brasileiro de Sinalização de Trânsito (CONTRAN, Volume IV) como
few-shot. Outubro de 2026.

## O que ficou validado (reaproveitável)

- **Padrão correto de few-shot**: reconstruir o mesmo conjunto fixo de
  exemplos do zero a cada chamada, nunca reaproveitar um `history` de
  chat que cresce a cada detecção.
- **Decisão mantida independente da fonte da imagem**: só descartar
  `FALSO`, nunca corrigir a classe do YOLO automaticamente - a
  subclassificação do VLM ainda erra demais pra confiar sem revisão
  humana.

## O que travou a máquina

Rodar com 5 imagens de referência no lote completo travou um Mac de
8GB sem GPU dedicada. Virou um problema à parte (vazamento de memória
do MLX, não específico dessa fonte de imagem) - ver
`prevencao_vazamento_memoria_mlx.md`.
