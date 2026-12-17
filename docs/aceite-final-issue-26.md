# Issue #26 — aceite final e riscos conhecidos

Esta verificação complementa os PRs #58, #59 e #60, sem afirmar que todas as pendências estão automaticamente aprovadas.

## Auditoria e arquivamento no PostgreSQL

Os testes em `backend/tests/test_issue26_audit_postgres.py` só são habilitados quando `SINDCOMB_TEST_POSTGRES_URL` aponta para o PostgreSQL **efêmero** utilizado no CI. Validam:

- Arquivamento de processo encerrado, exclusão da lista de ativos e inclusão na lista de arquivados.
- Registro de auditoria vinculado ao usuário e ao processo.
- Desarquivamento, restauração da visibilidade e registro da operação.
- Bloqueio de alteração de status em processo arquivado, sem alteração dos registros de auditoria.

A suíte executa em transação externa com `join_transaction_mode=create_savepoint`; o rollback externo remove os dados fictícios ao final. **Não utilizar em bases reais.**

Execução normal em `backend`:

```powershell
C:\venvs\sindcomb26\Scripts\python.exe -m unittest discover -s tests -p "test_issue26_audit_postgres.py" -v
```

Sem URL de PostgreSQL, os dois casos serão marcados como **skipped**, e não como aprovados. Com o Compose de CI, a URL de teste é injetada automaticamente.

## Evidências anteriores

- PR #58: cobertura adicional de fontes processuais com DataJud/DJEN simulados.
- PR #59: dez casos de cadastro, consulta e atualização.
- PR #60: dez cenários dos outros módulos, scripts de backup/restauração e benchmark sintético.
- Execução local comunicada em 15/12/2026: 101 testes identificados, 99 aprovados, 2 ignorados que exigiam PostgreSQL.
- Backup/restauração básicos em PostgreSQL 17 isolado: desenvolvedor relatou sucesso ao restaurar três registros fictícios. Saída completa da consulta não foi anexada.
- Medição local da consulta sintética PostgreSQL com 10.000 registros: `EXPLAIN ANALYZE` apontou Index Scan, execução 0,118 ms. **Não é teste de carga da aplicação.**

## Registro de riscos / falhas críticas

**Status: avaliação técnica concluída no escopo local; revisão formal da equipe ainda pendente.**

Não foram encontradas falhas críticas nos testes executados localmente e no perfil Docker:

- Backend pytest: 111 aprovados, 6 ignorados e 2 subtestes aprovados.
- Backend Docker: 117 executados, 112 aprovados e 5 ignorados por requisitos de PostgreSQL efêmero da CI.
- Frontend: 13 testes Playwright aprovados, 2 integrais ignorados sem ambiente MailDev/PostgreSQL dedicado.
- Build de produção e TypeScript aprovados.

O registro completo está em [`docs/registro-falhas-criticas-issue26.md`](registro-falhas-criticas-issue26.md).

Os riscos ainda conhecidos são registrados nas issues #56 (papéis/RLS) e #57 (retenção de anexos). Aprovação dos testes não comprova ausência absoluta de defeitos.

A equipe deve registrar antes do fechamento:

1. Revisão das issues abertas e falhas classificadas quanto a gravidade, impacto, mitigação e responsáveis.
2. Links dos workflows da `main` após os merges, incluindo Playwright e testes PostgreSQL habilitados.
3. Resultado do teste de restauração de banco e, se aplicável, dos anexos persistidos fora do PostgreSQL.
4. Resultado de testes HTTP e desempenho sob carga representativa, com ambiente e critérios de aceitação documentados.
5. Decisão explícita dos responsáveis sobre bloqueadores de liberação.

**Critérios da issue #26:** caso alguma dessas evidências falte, deixe o respectivo item desmarcado e a issue aberta.
