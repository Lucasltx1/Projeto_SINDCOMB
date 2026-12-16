# Issue #26 — avaliação de riscos e falhas críticas conhecidas

**Data da revisão:** 16/12/2026  
**Status:** avaliação técnica preliminar; **não constitui aceite de liberação nem comprova ausência de falhas críticas**.  
**Fontes:** issues abertas do repositório, documentação de segurança e resultados da CI. Não foram analisados incidentes de produção, logs de implantação ou um inventário completo de vulnerabilidades.

## 1. Evidências disponíveis

- [PR #65](https://github.com/Lucasltx1/Projeto_SINDCOMB/pull/65) integrado à `main`: o pipeline do backend passou a executar `scripts/test-backup-restore.sh` em Compose e PostgreSQL 17 efêmeros.
- [CI do PR #65](https://github.com/Lucasltx1/Projeto_SINDCOMB/actions/runs/49867403835): conclusão `success`.
- O roteiro automatizado efetua `pg_dump -Fc`, `pg_restore` em banco temporário, compara contagem de usuários e verifica a tabela `processo`. **Não** valida a recuperação operacional completa de anexos, Redis, segredos ou todo o conjunto de dados.
- Registros anteriores da Issue #26 descrevem recuperação manual isolada com três registros fictícios, comparação MD5 dos dados e SHA-256 dos anexos; são evidências limitadas ao ambiente de ensaio.
- [PR #64](https://github.com/Lucasltx1/Projeto_SINDCOMB/pull/64) integrou testes adicionais de preservação de anexos; a CI reportou `Ran 108 tests` e `OK` em ambiente efêmero. Esses testes não demonstram conformidade de retenção em produção.
- [docs/aceite-final-issue-26.md](aceite-final-issue-26.md) e [docs/validacao-final-issue-26.md](validacao-final-issue-26.md) registram limitações de cobertura e critérios de aceite.

## 2. Registro de riscos abertos

| Referência | Evidência / consequência possível | Gravidade para decisão | Medida vigente ou proposta | Responsável / decisão pendente |
| --- | --- | --- | --- | --- |
| [#56](https://github.com/Lucasltx1/Projeto_SINDCOMB/issues/56) — separação de papéis PostgreSQL e RLS | Conta de aplicação proprietária das tabelas pode contornar RLS; não há política RLS efetiva como barreira independente. Comprometimento do backend ou credenciais poderia ampliar o impacto. | **Alta (prioridade de avaliação)**; criticidade e bloqueio de entrega não formalmente aprovados. | Manter banco em rede privada e autorização na API; implementar papéis mínimos e políticas testadas na issue própria. | Equipe de backend/segurança deve indicar responsável, prazo e se bloqueia o MVP. |
| [#57](https://github.com/Lucasltx1/Projeto_SINDCOMB/issues/57) — retenção de anexos | Arquivos físicos persistem após anonimização de usuários; risco de retenção desnecessária ou descarte sem critérios. | **Média sugerida na issue**; rever conforme dados e obrigações aplicáveis. | Preservar anexos e controle de acesso; proposta e testes documentados nos PRs #63 e #64, sem descarte automático. | Responsável pelos dados/equipe devem aprovar critérios e inventário. |
| [#27](https://github.com/Lucasltx1/Projeto_SINDCOMB/issues/27) — revisão frontend | Fluxos administrativos, documentos/petições/prazos e diferentes resoluções ainda carecem de revisão ampla; defeitos críticos de interface não foram formalmente descartados. | **Indeterminada** até testes de aceitação completos. | CI, build e cenários Playwright existentes; concluir verificação de ponta a ponta e registrar defeitos. | Responsável pelo frontend e equipe de aceite. |
| [#28](https://github.com/Lucasltx1/Projeto_SINDCOMB/issues/28) — versão final do MVP | Instalação limpa, correspondência entre requisitos e funções, resultados finais e decisão de release ainda pendentes. | **Risco de entrega / prontidão indeterminada**. | Documentação e CI disponíveis; revisão e aceite de release continuam necessários. | Responsável técnico e equipe de aceite. |
| [#42](https://github.com/Lucasltx1/Projeto_SINDCOMB/issues/42) — dívida técnica (guarda-chuva) | Agrega riscos das issues #56, #57, #26, #27, #28; **não contabilizar como falha independente**. | Acompanhamento. | Manter vínculos e prioridades atualizados. | Responsável pela gestão das issues. |

As classificações acima são **triagem técnica**, não classificação final de incidente. Issues abertas não provam que um defeito crítico esteja ocorrendo. Por outro lado, CI verde não comprova que ele inexista.

## 3. Limitações relevantes da revisão

1. Não foram inspecionados logs de produção, incidentes externos, análise dinâmica de segurança ou varredura exaustiva de código e dependências.
2. O backup lógico automatizado não inclui `backend_uploads`, Redis, segredos, chaves nem ensaio completo de recuperação em nova implantação.
3. Os cenários Playwright e testes de backend oferecem cobertura parcial; a revisão integral de frontend e a validação de desempenho sob carga representativa estão pendentes nas issues de aceite.
4. Não há decisão formal registrada da equipe sobre quais riscos são bloqueadores e quais podem ser aceitos temporariamente com mitigação.

## 4. Matriz de aceite para a equipe

Antes de marcar `Ausência documentada de falhas críticas conhecidas` na Issue #26, registrar:

- [ ] Responsável pela revisão e data.
- [ ] Confirmação de que issues abertas, registros de defeitos, logs disponíveis e incidentes relevantes foram revisados.
- [ ] Classificação final e justificativa do risco #56, com decisão explícita de bloqueio ou aceite temporário e medidas compensatórias.
- [ ] Avaliação do risco de privacidade #57 e condição de retenção.
- [ ] Resultado da revisão funcional #27 e da prontidão de entrega #28, com respectivos responsáveis.
- [ ] Escopo e lacunas de restauração (PostgreSQL **versus** volumes/anexos/segredos), incluindo decisão sobre testes adicionais.
- [ ] Declaração formal: `Não foram identificadas falhas críticas conhecidas no escopo revisado, considerando as limitações e os riscos aceitos`, **somente se sustentada pela avaliação**. Caso haja bloqueadores, listar e manter checkbox desmarcado.

## 5. Conclusão atual

**A revisão preliminar identificou pendências de segurança, privacidade, validação funcional e entrega. Não é possível atestar ausência de falhas críticas conhecidas a partir das evidências atuais.** A Issue #26 deve permanecer aberta e o último checkbox desmarcado até avaliação/aceite explícitos.

Este relatório é uma trilha de evidências para a decisão da equipe; não cria nem altera políticas operacionais, não fecha issues e não modifica código de produção.
