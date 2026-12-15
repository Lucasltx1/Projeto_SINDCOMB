# Validação consolidada do MVP — issue #26

Este pacote reúne testes e procedimentos para as seis categorias ainda listadas na issue #26 em 15/12/2026. **O PR não deve ser integrado antes de suas verificações serem aprovadas.**

## 1. Documentos, petições, prazos e notificações

Arquivo `backend/tests/test_mvp_modules_regressions.py`: dez casos com SQLite em memória e dados fictícios. São verificadas: criação/edição/versões de petição, autorização, criação/atualização de prazos, listagem de documentos com isolamento por processo, consulta de documento inexistente, leitura idempotente de notificação e sua proteção entre usuários. O último caso verifica auditoria de arquivamento e bloqueio de edição de processo arquivado.

Executar dentro de `backend`:

```powershell
C:\venvs\sindcomb26\Scripts\python.exe -m unittest discover -s tests -p "test_mvp_modules_regressions.py" -v
```

A suíte **não** testa armazenamento físico de documentos, entrega real de e-mails ou o ciclo HTTP completo com PostgreSQL.

## 2. Regressão geral

No backend:

```powershell
C:\venvs\sindcomb26\Scripts\python.exe -m unittest discover -s tests -v
```

Na CI, `backend-tests` executa a suíte contra ambiente Docker efêmero que também dispõe de PostgreSQL 17 para migrações e testes específicos. Verifique também as execuções do frontend/Playwright e registre suas URLs antes de fechar a issue.

## 3. Backup/restauração

O script `scripts/test-backup-restore.sh` faz um `pg_dump -Fc` do banco de teste do Compose, restaura em banco temporário `sindcomb_restore_issue26`, compara o número de usuários e verifica a presença da tabela de processos. Ele apaga o banco temporário ao encerrar.

**ATENÇÃO:** execute somente em ambiente de teste descartável com dados fictícios. Embora o script não modifique o banco de origem, ele usa o nome fixo `sindcomb_restore_issue26` e **remove esse banco, se existir**. Nunca execute sobre instalações com dados reais, homologação compartilhada ou produção. O backup temporário é excluído ao final. Este ensaio cobre apenas restauração lógica do PostgreSQL; arquivos anexados, Redis, segredos e recuperação operacional completa requerem testes próprios.

Exemplo a partir da raiz, com Compose de testes configurado:

```bash
bash scripts/test-backup-restore.sh /caminho/para/ambiente-de-teste.env
```

## 4. Medição de desempenho

O script `scripts/benchmark-processos-issue26.py` realiza consultas pontuais sobre registros fictícios no SQLite, em memória. É um *microbenchmark sintético* e **não equivale a um teste de desempenho do backend SINDCOMB** ou PostgreSQL, nem estabelece um SLA.

```powershell
python scripts/benchmark-processos-issue26.py --registros 1000 --consultas 500 --saida benchmark-issue26.json
```

Registre ambiente de hardware, versões do Python, execução, tempos médio/p95 e carga representativa adicional no PostgreSQL/HTTP antes de marcar testes locais de desempenho como completamente aprovados.

## 5. Controle de liberação

Use os seguintes critérios antes de fechar a issue:

- [ ] Novos testes concluídos no ambiente local e na CI (backend, frontend e Playwright).
- [ ] Casos dos módulos cobertos, com registros de testes integrados.
- [ ] Arquivamento e trilha de auditoria verificados em ambiente integrado com PostgreSQL.
- [ ] Backup/restauração **de banco descartável** executado e documentado; completar ensaio de anexos e configurações quando necessário.
- [ ] Desempenho da aplicação medido com critérios de aceitação combinados com a equipe.
- [ ] Nenhuma falha crítica conhecida sem mitigação; problemas encontrados registrados e avaliados pela equipe.
- [ ] Evidências de execução anexadas à issue #26 e revisão final aprovada.

**Não marcar todos os itens automaticamente pelo merge**: scripts e testes adicionados são instrumentos de validação, não provas de que todos os critérios de entrega foram atendidos.
