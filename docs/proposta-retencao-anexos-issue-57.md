# Proposta de política de retenção de anexos — Issue #57

> **STATUS: PROPOSTA PARA APROVAÇÃO — NÃO VIGENTE.** Este documento não autoriza exclusão física, descarte de backups ou tratamento automático de arquivos. A equipe e o responsável pelos dados devem deliberar antes de ativar qualquer procedimento.

## 1. Problema e comportamento existente

O SINDCOMB conserva anexos de processos no volume Docker `backend_uploads:/app/storage`; a tabela `documento` armazena metadados (incluindo `id_processo`, `id_usuario`, `local_armazenamento`, tamanho e hash). A função `limpar_referencias_pessoa` anonimiza referências textuais e desvincula autoria ao excluir advogados/associados, **mas não edita nem apaga o conteúdo binário dos anexos**. O conteúdo de um arquivo pode conter dados pessoais mesmo após a anonimização dos metadados. A exclusão da conta não deve ser interpretada como exclusão dos documentos do processo.

Há uma operação distinta `DELETE /api/v1/documentos/{documento_id}` que remove o registro e tenta apagar o arquivo, mediante autorização para editar o processo. O procedimento administrativo de exclusão de pessoa não deve acionar essa rota automaticamente.

## 2. Decisões obrigatórias antes da implementação

A equipe, com o responsável pelo tratamento de dados e eventual assessoria jurídica, deve aprovar e registrar:

1. **Finalidade/base legal e titularidade:** quais categorias de arquivos são documentos processuais, evidências operacionais ou anexos sem necessidade de conservação; quem decide a destinação de cada categoria.
2. **Prazo e marco inicial por categoria:** data de início de contagem e prazo de guarda, incluindo eventuais deveres legais, contratuais, judiciais e regras de prescrição. **Nenhum prazo numérico é estabelecido nesta proposta.**
3. **Suspensão de descarte:** retenção por litígio, investigação, auditoria, recurso, obrigação de preservação ou outra restrição aprovada.
4. **Responsáveis e autorizações:** quem solicita, revisa, aprova e executa descarte; como tratar direitos dos titulares e documentos compartilhados por múltiplos usuários/processos.
5. **Backups e cópias:** retenção e expurgo em cópias de segurança, prazo técnico de rotação, restauração e tratamento de registros já descartados ao recuperar um backup.
6. **Rastreabilidade:** quais metadados mínimos de decisão, motivo, autorização e execução podem ser preservados sem reter desnecessariamente dados pessoais.

Registrar decisão final na issue #57 com responsável, data, justificativa e evidências de aceite. Não classificar a política como aprovada apenas pelo merge deste documento.

## 3. Política operacional proposta (dependente de aprovação)

- **Padrão conservador:** exclusão de usuário/associado não remove automaticamente arquivos anexados a processos. Preservar controle de acesso por processo e manter restrições de acesso a volumes e backups.
- **Inventário antes de agir:** identificar documentos por `id_documento`, `id_processo`, `id_usuario`, data de upload, caminho relativo, hash e tamanho; verificar vínculo com petição/processo, origem, cópias e condição de arquivamento. O inventário deve ser protegido, não publicado em issues públicas.
- **Classificação:** aplicar a categoria e o prazo aprovados; sinalizar itens que exijam revisão humana, bloqueio jurídico ou tenham vinculação compartilhada. Não tratar `id_usuario IS NULL` como prova de que o arquivo pode ser apagado.
- **Solicitação e aceite:** somente responsável autorizado pode aprovar a operação, com rastreio de data, motivo e escopo. É necessária revisão humana antes de qualquer descarte.
- **Execução controlada:** quando autorizada, implementar processo que valide vínculo, bloqueios, escopo e caminho seguro dentro do armazenamento, seja idempotente e registre falhas parciais de banco/arquivo sem declarar sucesso indevido. Executar inicialmente em modo de simulação (dry-run). Não criar um job automático de remoção antes da aprovação e dos testes.
- **Backup:** cópias antigas podem ainda conter conteúdo descartado. Documentar política de rotação, acesso restrito e reconciliação após restauração; não prometer apagamento imediato de backups imutáveis.
- **Auditoria:** registrar identificadores, decisão, responsável, data, resultado e falhas, sem incluir conteúdo dos documentos ou dados sensíveis em logs.

## 4. Ensaios mínimos de aceitação (dados fictícios e ambiente descartável)

- [ ] Exclusão de advogado anonimiza referências/autoria, mas **não apaga automaticamente** o arquivo físico ou documento processual preservado.
- [ ] Exclusão de associado não apaga anexos ligados a processos.
- [ ] Documento associado a processo/usuários distintos permanece protegido por autorização existente.
- [ ] Inventário identifica arquivos do volume e seus vínculos, incluindo órfãos e referências que não encontram arquivos, sem modificar dados.
- [ ] Simulação de retenção/descarte respeita categoria, prazo e bloqueio de preservação definidos pela equipe.
- [ ] Tentativas sem autorização, arquivos fora do diretório permitido e bloqueios de retenção são recusados.
- [ ] Falhas de I/O e de banco são reportadas, auditadas e permitem reconciliação.
- [ ] Backup/restauração e procedimento de rotação/reconciliação são validados em ambiente isolado.
- [ ] Política aprovada, responsáveis e resultados são documentados; revisões de privacidade e segurança concluídas.

## 5. Procedimento de levantamento sem destruição

Executar **somente em ambiente autorizado**, com permissão e proteção de dados. Para metadados, usar consulta SQL de leitura semelhante a:

```sql
SELECT id_documento, id_processo, id_usuario,
       nome, data_upload, local_armazenamento,
       tamanho, hash_arquivo
FROM public.documento
ORDER BY id_processo, id_documento;
```

Esta consulta não inspeciona conteúdo dos arquivos nem identifica, por si só, arquivos órfãos presentes no volume. Cruzar as referências com o armazenamento exige utilitário separado, com verificação de caminho seguro e execução apenas de leitura. Não colar inventários reais em issues públicas.

## 6. Escopo desta entrega

Esta alteração é **somente uma proposta documentada**. Não altera código de produção, migração de banco, arquivos anexados, retenção efetiva ou backups. A issue #57 **permanece aberta** até a equipe aprovar a política, determinar quais implementações são necessárias e concluir os testes e evidências do tratamento aprovado.

Referências no projeto:
- Issue #57: https://github.com/Lucasltx1/Projeto_SINDCOMB/issues/57
- `backend/app/modulos/processos/repository.py` — `limpar_referencias_pessoa`
- `backend/app/modulos/processos/documentos_router.py`
- `backend/tests/test_privacy_cleanup.py`
- `docs/monitoramento-processos.md`
