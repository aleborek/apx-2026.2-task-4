# Vazamento de memória do MLX em lote

Diagnóstico e prevenção em `classificar_deteccoes_qwen.py`. Outubro de 2026.

## Observado

| Referências | Detecções | Resultado |
|---|---|---|
| 1 | 3 | OK |
| 3 | 10 | OK |
| 5 | 30 (lote completo) | Travou (3% memória livre) |
| 3 | 30 (lote completo) | Travou de novo (6% livre) |

O mesmo parâmetro (3 referências) passou com 10 detecções e travou com
30 - o problema cresce com o **nº de chamadas em sequência**, não só
com o tamanho de cada chamada.

## Causa

O cache interno do MLX (`mx.get_cache_memory()`) não é liberado
sozinho entre chamadas de `generate()`. Em muitas detecções seguidas,
numa máquina já perto do limite de 8GB, esse cache cresce até não
sobrar memória livre.

## Prevenção implementada

Em `classificar_deteccoes_qwen.py`:

1. `mx.set_cache_limit()` ao carregar o modelo.
2. `mx.clear_cache()` depois de cada detecção.
3. `--teto-memoria-gb` (padrão 3GB): se a memória do MLX passar disso
   mesmo depois do `clear_cache()`, para o loop e salva o CSV parcial,
   em vez de travar a máquina.

## Limitação

Não validado ao vivo depois da mudança - rodar de novo o cenário que
travava (3 referências, lote completo) e conferir se a memória
(impressa por linha) fica estável.
