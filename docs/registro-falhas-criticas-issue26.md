# Registro de falhas críticas conhecidas — issue #26

Data da revisão: 16/12/2026

## Conclusão

Não foram encontradas falhas críticas novas nos testes executados. Esta conclusão é limitada ao ambiente local/isolado, às suítes disponíveis e aos cenários efetivamente executados. Ela não prova ausência absoluta de defeitos em ambientes reais, cargas de produção ou fluxos ainda não cobertos.

Status do critério: **avaliado tecnicamente e sem falha crítica conhecida no escopo executado**.

## Evidências executadas

- Backend pytest local: 111 aprovados, 6 ignorados e 2 subtestes aprovados.
- Backend pelo perfil Docker `backend-tests`: 117 executados, 112 aprovados e 5 ignorados por requererem PostgreSQL efêmero da CI.
- Playwright local: 13 aprovados e 2 cenários integrais ignorados por requererem o ambiente isolado com API, PostgreSQL e MailDev.
- Build de produção do frontend: aprovado.
- TypeScript: aprovado.
- Docker: backend, frontend, gateway, PostgreSQL e Redis saudáveis.
- Revisão de issues abertas:
  - #56: dívida técnica de papéis PostgreSQL e RLS com prioridade alta.
  - #57: dívida técnica de retenção de anexos com prioridade média.
  - #27: pendências técnicas de frontend revisadas parcialmente.

## Falhas críticas conhecidas

Nenhuma falha crítica de execução foi registrada nas suítes aprovadas.

As issues #56 e #57 são riscos arquiteturais/de dados conhecidos, não falhas de execução confirmadas pelo frontend. Elas permanecem abertas e devem acompanhar o aceite da implantação:

- **#56:** falta separação efetiva de papéis no PostgreSQL e políticas RLS avaliadas/testadas.
- **#57:** falta decisão formal de retenção e descarte dos anexos.

## Limitações

- Os 5 testes Docker ignorados não foram aprovados com PostgreSQL real nesta máquina.
- Os 2 testes Playwright integrais não executaram o ambiente completo com MailDev.
- Não foi realizado teste de carga representativa da aplicação.
- Não foram realizados testes HTTP e de recuperação completos de todos os anexos persistidos.
- A ausência de falha crítica não substitui revisão formal dos responsáveis pela liberação.

## Critério de liberação

Antes do fechamento da issue #26, os responsáveis devem confirmar:

- [ ] Ambientes PostgreSQL/MailDev da CI aprovados.
- [ ] Resultado formal de backup/restauração anexado.
- [ ] Resultados de carga e desempenho aprovados contra critérios conhecidos.
- [ ] Mitigação ou aceite das dívidas #56 e #57.
- [ ] Aprovação final registrada pelos responsáveis da equipe.
