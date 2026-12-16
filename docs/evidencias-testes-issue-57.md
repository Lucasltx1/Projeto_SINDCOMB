# Evidências técnicas — Issue #57 (16/12/2026)

## Escopo

Testes adicionais para confirmar o **comportamento conservador atual**: a anonimização/desvinculação de pessoas não apaga os arquivos anexados a processos. A política de retenção ainda **não foi aprovada** e nenhum descarte automático foi implementado.

## Testes introduzidos

Arquivo: `backend/tests/test_privacy_cleanup.py`

- `test_anonimizacao_preserva_anexo_fisico_e_metadados_essenciais`: cria arquivo fictício em diretório temporário, calcula SHA-256, chama `limpar_referencias_pessoa` para advogado/associado e verifica que o registro do documento, vínculo com processo, caminho e conteúdo físico são preservados, enquanto a autoria é desvinculada.
- `test_anonimizacao_de_associado_nao_remove_anexo`: verifica que a anonimização de associado também conserva o anexo físico e registro do documento.

Os testes usam SQLite em memória, conteúdo fictício e `TemporaryDirectory`; não acessam volumes reais e não executam descarte.

## Execução/reprodução

Na raiz do backend, com dependências instaladas:

```powershell
python -m unittest discover -s tests -p "test_privacy_cleanup.py" -v
```

O repositório utiliza `unittest` nesta suíte.

## Resultado da execução no GitHub Actions — 16/12/2026

- **CI backend**: `success`, execução [49864455324](https://github.com/Lucasltx1/Projeto_SINDCOMB/actions/runs/49864455324), job `verify`.
- **Suíte backend**: `Ran 108 tests in 20.458s` — `OK` (108 aprovados, sem falhas reportadas).
- **Casos específicos da issue #57**: `test_anonimizacao_de_associado_nao_remove_anexo` e `test_anonimizacao_preserva_anexo_fisico_e_metadados_essenciais` retornaram `ok`.
- **CI frontend**: `success`, execução [49864455426](https://github.com/Lucasltx1/Projeto_SINDCOMB/actions/runs/49864455426).
- A execução automática valida os testes fictícios previstos neste PR, **não** comprova inventário dos volumes reais, política aprovada ou descarte operacional.

## Inventário de anexos e backups — pendente de execução autorizada

A documentação `docs/proposta-retencao-anexos-issue-57.md` inclui uma consulta `SELECT` somente de leitura para inventário dos metadados em `public.documento`.

Ainda é necessário, com ambiente autorizado e proteção de dados:
1. Obter inventário dos metadados em ambiente de teste representativo, sem publicar dados sensíveis.
2. Comparar arquivos físicos referenciados vs. presentes no armazenamento (`backend_uploads`) e registrar órfãos, ausências e compartilhamentos.
3. Levantar política e abrangência de backups/rotação, sem remover nem expor arquivos.
4. Registrar responsáveis e aceite do inventário; evitar qualquer ação destrutiva.

## Critérios que continuam pendentes

- Decisão da equipe sobre categorias, fundamento, prazos, exceções e responsáveis de retenção e descarte.
- Inventário efetivo de arquivos e backups.
- Implementação e testes do tratamento aprovado, quando aplicável (incluindo autorizações, bloqueios, auditabilidade e dry-run).
- Aprovação final e registro das evidências na Issue #57.

Este documento é **um relatório de escopo e reprodução dos testes adicionados**, não declaração de testes aprovados ou conclusão da issue.
