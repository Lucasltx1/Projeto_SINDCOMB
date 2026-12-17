# Issue #57 — validação técnica do inventário de anexos (PR #68)

**Data da validação:** 16/12/2026 (Brasília), com execução registrada no GitHub Actions em 17/12/2026 UTC.

**Situação:** validação automatizada concluída, política de retenção **não aprovada**. A issue permanece aberta.

## Implementações e referências

- [PR #63](https://github.com/Lucasltx1/Projeto_SINDCOMB/pull/63): proposta documental de política de retenção; **não é política vigente**.
- [PR #64](https://github.com/Lucasltx1/Projeto_SINDCOMB/pull/64): testes de preservação de anexos durante a anonimização.
- [PR #67](https://github.com/Lucasltx1/Projeto_SINDCOMB/pull/67): implementação do inventário somente leitura, testes básicos e documentação.
- [PR #68](https://github.com/Lucasltx1/Projeto_SINDCOMB/pull/68): casos de teste adicionais e consulta integrada com PostgreSQL efêmero, integrado à `main`.

## Casos validados no PR #68

`backend/tests/test_inventario_anexos_issue57.py` cobre:

- Diretório de armazenamento vazio, sem registros.
- Referências ausentes, arquivos órfãos, referências duplicadas e autoria nula.
- Caminhos absolutos, traversal (`..`), segmentos `.`, barras duplicadas, vazio e contrabarras.
- Links simbólicos apontando para fora do storage, sem seguir os links.
- Ausência de nomes de arquivos, caminhos e conteúdo fictício no relatório de resumo.
- Verificação de não alteração de arquivos fictícios após o inventário.

`backend/tests/test_inventario_postgresql_issue57.py`:

- Abre conexão com PostgreSQL 17 **efêmero da CI**.
- Ativa `SET TRANSACTION READ ONLY` e verifica `SHOW transaction_read_only = on`.
- Consulta somente `id_documento`, `id_usuario`, `local_armazenamento` da tabela `documento`.
- Compara os metadados encontrados com um `TemporaryDirectory` descartável.
- Não altera tabelas, anexos, backups ou arquivos reais.

**Limitação importante:** o teste integrado não cria anexos reais ou registros de documento específicos; verifica a consulta read-only e o comportamento em diretório temporário diante dos metadados disponíveis na base efêmera. Não representa ensaio operacional completo de conciliação de anexos existentes.

## Evidência da CI

- [Execução CI backend #49950502875](https://github.com/Lucasltx1/Projeto_SINDCOMB/actions/runs/49950502875): `success`, job `verify`.
- Saída da suíte backend: **`Ran 116 tests in 16.370s` — `OK`**.
- O caso `test_consulta_metadados_readonly_e_cruzamento_em_storage_descartavel` retornou `ok` (executado, não ignorado).
- Os casos adicionais de diretório vazio, caminho inválido, symlink e privacidade do relatório retornaram `ok`.
- [Execução CI frontend #49950503023](https://github.com/Lucasltx1/Projeto_SINDCOMB/actions/runs/49950503023): `success`.
- No PR #68, Playwright e GitGuardian também constaram como aprovados.

## Como reproduzir testes de código

Na raiz de `backend`, com as dependências do projeto:

```powershell
python -m unittest discover -s tests -p "test_inventario_anexos_issue57.py" -v
```

O caso de PostgreSQL está integrado à suíte do workflow
`.github/workflows/docker-backend.yml` e depende de `SINDCOMB_TEST_POSTGRES_URL`.
O GitHub Actions fornece uma instância PostgreSQL temporária. Não é necessário
rodar o Docker local para comprovar o resultado registrado acima.

## O que permanece pendente

1. A equipe e o responsável pelos dados precisam definir e aprovar formalmente base legal, categorias, prazos, marco inicial, exceções, bloqueios, responsáveis e procedimentos de descarte.
2. Executar inventário autorizado em ambiente representativo, abrangendo registros, arquivos físicos, órfãos, ausências e backups. Proteger dados e relatórios operacionais.
3. Avaliar rotação e restauração dos backups, sem apagar arquivos antes da política aprovada.
4. Implementar e testar o tratamento aprovado, **se aplicável**; registrar trilha de auditoria, resultados, riscos e decisão de aceite.
5. Atualizar a documentação operacional e colher a aprovação final antes de encerrar a Issue #57.

**Nenhum documento, backup ou volume real foi apagado nesses testes.** Não interpretar `id_usuario IS NULL` ou arquivo órfão como permissão de exclusão.

## Links

- [Issue #57](https://github.com/Lucasltx1/Projeto_SINDCOMB/issues/57)
- [Inventário não destrutivo](inventario-anexos-issue-57.md)
- [Proposta de retenção](proposta-retencao-anexos-issue-57.md)
- [Evidências anteriores](evidencias-testes-issue-57.md)
