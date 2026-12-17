# Issue #57 — inventário técnico não destrutivo

**Status:** ferramenta de diagnóstico proposta; política de retenção permanece **não aprovada**.

## Finalidade e escopo

O inventário cruza registros da tabela `documento` com arquivos existentes em
`SINDCOMB_STORAGE_DIR` (volume `backend_uploads` no Compose).
Identifica quantidades de arquivos órfãos, referências sem arquivo,
caminhos inseguros, referências duplicadas e registros com autoria nula.
Somente contagens e IDs técnicos são impressos; nomes, caminhos internos,
conteúdo de arquivos e dados pessoais não são publicados.

O inventário **não** remove arquivos, atualiza registros, calcula hashes,
altera anexos ou consulta backups. Links simbólicos são ignorados.
Nenhuma referência órfã ou autoria nula autoriza descarte.

## Testes sem dados reais

Na raiz de `backend`, com dependências instaladas:

```powershell
python -m unittest discover -s tests -p "test_inventario_anexos_issue57.py" -v
```

Os testes utilizam apenas `TemporaryDirectory` e arquivos fictícios.

## Execução em ambiente autorizado

Executar apenas com autorização do responsável pelo ambiente e leitura
controlada de banco/volume. Na raiz de `backend`, com `DATABASE_URL` e
`SINDCOMB_STORAGE_DIR` apontando ao ambiente autorizado:

```powershell
python -m scripts.inventario_anexos_issue57 --autorizado
```

O Dockerfile de produção copia somente `app/`; executar este script
requer ambiente de desenvolvimento com `backend/scripts` disponível.
A ferramenta apenas apresenta um resumo JSON na saída padrão.
Não publicar relatórios de bases reais em issues públicas sem revisão.

## Critérios de avaliação

- Registrar execução e resultados dos testes automatizados.
- Avaliar diferenças detectadas com responsável pelos dados, **sem exclusão**.
- Inventariar separadamente escopo e rotação de backups.
- Somente após deliberação: definir prazos, categorias, autorizações,
  bloqueios e procedimentos de descarte com testes específicos.
- Não encerrar a Issue #57 nem afirmar política vigente nesta etapa.

Referências: `docs/proposta-retencao-anexos-issue-57.md`,
`docs/evidencias-testes-issue-57.md`.
