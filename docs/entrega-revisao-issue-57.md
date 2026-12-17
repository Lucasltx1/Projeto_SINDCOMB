# Issue #57 — entrega técnica para revisão e aceite

**Status:** preparação documental e ensaios fictícios; sem autorização de retenção/descarte.
**Branch/PR:** atualização complementar à documentação dos PRs #63, #64, #67, #68 e #69.

## Entregas desta etapa

1. **Política pronta para deliberação:** [matriz de decisão](decisoes-politica-retencao-issue-57.md), sem inventar prazos, fundamento legal ou nomes de aprovadores. Orienta classificação, bloqueios, autorizações, exceções, tratamento de backups, auditoria e registro formal de aceite.
2. **Ensaio fictício de integridade e inventário:** `backend/tests/test_ensaio_backup_anexos_issue57.py`. Cria anexos fictícios em `TemporaryDirectory`, monta cenário com arquivo ausente, órfão e referência duplicada, produz ZIP temporário, recupera arquivos em outro diretório, compara SHA-256 de origem e recuperado e confirma o mesmo relatório de inventário.
3. **Orientação de fechamento:** esta documentação reúne evidências disponíveis, limites e checklist para Felipe/equipe, sem validar bases reais nem encerrar a Issue #57.

## Escopo e limitações técnicas

- O ZIP do teste é apenas **cópia fictícia de anexos**, não backup de banco, Redis, configurações ou segredos e não comprova recuperação operacional integral.
- Os registros fictícios são dicionários de metadados, sem escrita em PostgreSQL. O teste de leitura PostgreSQL efêmero anterior, no PR #68, continua separado.
- Não se acessam volumes `backend_uploads`, bancos reais, repositórios externos de backup ou dados pessoais.
- Nenhuma política automática, exclusão de documento, migração ou prazo de retenção é ativado.
- A aprovação de base legal/prazos/retenção compete à equipe e responsável pelos dados.

## Validação automatizada

O workflow `.github/workflows/docker-backend.yml` inclui por descoberta os arquivos `backend/tests/test_*.py`; este teste usa somente arquivos fictícios e a biblioteca padrão Python.

**Evidência desta alteração:** preencher **somente depois** que a CI do PR terminar:

- Link da execução GitHub Actions:
- Status final da CI backend:
- Número de testes executados:
- Caso `test_inventario_e_copia_isolada_sem_perda_de_integridade`: `ok` ou falhou:
- Revisor e data:

Referências anteriores: [PR #68](https://github.com/Lucasltx1/Projeto_SINDCOMB/pull/68), [CI anterior](https://github.com/Lucasltx1/Projeto_SINDCOMB/actions/runs/49950502875) (116 testes backend aprovados), [PR #69](https://github.com/Lucasltx1/Projeto_SINDCOMB/pull/69).

## Checklist para Felipe e equipe

- [ ] Revisar e aprovar fundamentação, categorias, responsáveis, prazos e exceções na matriz.
- [ ] Autorizar e supervisionar inventário dos anexos, metadados e backups em ambiente representativo.
- [ ] Classificar riscos, inconsistências e medidas de mitigação, sem presumir descarte por arquivo órfão ou autoria nula.
- [ ] Definir procedimentos de backups, rotação, retenção, restauração e reconciliação.
- [ ] Decidir se há necessidade de código adicional de descarte; caso sim, executar dry-run, autorização, testes de falha e auditoria antes de ativar.
- [ ] Registrar evidências operacionais, responsáveis e aceite formal.
- [ ] Só então reavaliar os quatro checkboxes e o fechamento da [Issue #57](https://github.com/Lucasltx1/Projeto_SINDCOMB/issues/57).

## Texto curto sugerido para atualização da Wiki (após revisão)

A Issue #57 possui proposta de política, testes de preservação de anexos, inventário somente leitura e validação integrada com PostgreSQL temporário. Esta etapa acrescenta uma matriz de decisão para aprovação e um ensaio fictício de backup de anexos ZIP/restauração, comparando SHA-256 e resultados do inventário. A política ainda não foi aprovada e nenhum anexo real foi removido. Restam aprovação formal, inventário autorizado de arquivos e backups, definição do tratamento definitivo e evidências/aceite da equipe.
