# Regressão da consulta DataJud e DJEN — issue #26

## Objetivo
Complementar a cobertura de testes do SINDCOMB para consultas a fontes públicas processuais, diferenciando ausência de registros, falhas de provedores e dados retornados por fontes diferentes. O escopo desta entrega é **somente testes automatizados**; nenhum endpoint, serviço ou esquema de banco foi alterado.

## Testes incluídos
Arquivo: `backend/tests/test_process_source_regressions.py`.

| Cenário | Comportamento esperado |
| --- | --- |
| DataJud HTTP 429 e DJEN sem publicações | Repropagar o erro 429 original, sem concluir que o processo inexiste. |
| DataJud HTTP 429 e DJEN indisponível | Preservar o erro HTTP 429 original. |
| DataJud HTTP 401 | Não consultar o DJEN como fallback e propagar o erro. |
| Nenhuma fonte encontra o processo | Retornar ausência sem falhas artificiais, registrando as fontes e a cobertura. |
| DataJud sem resultados, DJEN com publicação | Usar dados do DJEN e indicar sua proveniência. |
| DataJud retorna resultado de outro processo | Não associar os dados de outro número ao processo consultado. |
| Movimentação idêntica nas duas fontes | Não duplicar um mesmo evento com data e texto equivalentes. |

## Execução
Na pasta `backend` com dependências instaladas:

```bash
python -m unittest -v tests.test_process_source_regressions
```

A suíte também é descoberta pelo executor de testes do backend usado no CI do repositório, via `docker compose --profile tests run --rm backend-tests`.

Os provedores DataJud/DJEN são **substituídos por mocks** em todos os cenários; os dados e o número de processo são fictícios, não ocorrem requisições externas nem alterações de dados reais.

## Limitações
Estes testes **não** substituem a validação da API com PostgreSQL real nem comprovam a disponibilidade dos provedores externos. Os demais itens da issue #26 — CRUD integrado de processos, documentos, petições, prazos, notificações, auditoria, backup/restauração e desempenho — continuam pendentes até comprovação específica.

O resultado da execução desta branch deve ser confirmado no GitHub Actions antes de considerar a suíte validada.
