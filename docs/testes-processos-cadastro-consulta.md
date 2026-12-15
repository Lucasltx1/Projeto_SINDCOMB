# Testes de cadastro, consulta e atualização de processos — issue #26

## Escopo
Adiciona dez casos de regressão para os fluxos atuais do módulo de processos, sem alterar endpoints nem código de produção. A entrada via HTTP coloca uma solicitação na **fila de triagem**; o registro processual é persistido posteriormente pelo serviço. Os testes cobrem a criação no repositório e o enfileiramento na rota, sem afirmar que a fila tenha sido consumida.

| Caso | Verificação |
| --- | --- |
| Criação no repositório | Persistência dos dados, status inicial, permissão do criador e consulta por ID |
| Listagem e detalhe | Somente o advogado autorizado pode listar e consultar o processo |
| IDs inexistentes | Retorno HTTP 404 para identificador inválido ou ausente |
| Atualização de status | Persistência, histórico, auditoria e acionamento da notificação |
| Status inalterado | Não duplica histórico nem envia nova notificação |
| Permissão de leitura | Bloqueio da atualização com HTTP 403 |
| Triagem assíncrona | Job criado como pendente, visível só ao usuário solicitante |
| Tribunal sem alias disponível | Rejeição HTTP 422 sem enfileirar job |
| Número CNJ inválido | Rejeição na validação de entrada |
| Número processual duplicado | Restrição de unicidade não sobrescreve processo existente |

## Como executar
Na pasta `backend`, com as dependências instaladas:

```bash
python -m unittest discover -s tests -p 'test_process_crud_regressions.py' -v
```

Os casos usam **SQLite em memória** e usuários/processos fictícios. Nenhum provedor externo é consultado; notificações de status são substituídas por mocks.

## Limites de cobertura
- A persistência é testada pelo repositório e a fila pela função de rota; isto **não é** um teste HTTP ponta a ponta em PostgreSQL 17.
- O processamento do job de triagem e a sincronização oficial não são executados nesta suíte.
- A notificação é verificada quanto à chamada, não quanto à entrega efetiva do e-mail.
- Os demais módulos da issue #26 permanecem em aberto.
- A aprovação da suíte depende da execução local ou no CI; adição dos testes, isoladamente, não significa aprovação.
