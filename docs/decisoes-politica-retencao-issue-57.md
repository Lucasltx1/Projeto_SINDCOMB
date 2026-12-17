# Issue #57 — formulário de decisão da política de retenção (NÃO VIGENTE)

> **Documento para deliberação e aceite.** Não define prazos legais, não autoriza descarte,
> não cria automações e não substitui validação pelo responsável pelos dados ou assessoria jurídica.

## Matriz de classificação e decisão

Preencher **por categoria de documento**, antes de qualquer ação:

| Campo | Informação a aprovar |
|---|---|
| Categoria / finalidade | [Definir: documento processual, petição, evidência operacional etc.] |
| Fundamento jurídico ou obrigação de guarda | [Justificativa e referência normativa, se aplicável] |
| Responsável pelos dados | [Nome/função e contato institucional] |
| Prazo de retenção | [A definir; nenhum prazo estabelecido] |
| Marco inicial | [Data/evento que inicia o prazo] |
| Preservação obrigatória (legal hold) | [Litígio, auditoria, investigação, recurso, outras hipóteses] |
| Documentos compartilhados | [Verificação de vínculos antes de decidir] |
| Solicitação, revisão e aprovação | [Papéis distintos e evidência de autorização] |
| Destino ao fim da retenção | [Preservar, revisar ou descartar, conforme decisão fundamentada] |
| Backups/cópias e restaurações | [Rotação, acesso, reconciliação e exceções aprovadas] |
| Auditoria e evidências | [Identificadores, motivo, aprovação, data, resultado e falhas sem conteúdo sensível] |

## Fluxo operacional proposto (ainda não aprovado)

1. **Classificar** o documento e identificar todos os vínculos processuais e autorias.
2. **Inventariar** banco, arquivos e backups em ambiente autorizado, somente leitura.
3. **Bloquear descarte** enquanto houver prazo não definido, dúvida sobre titularidade,
   vínculo compartilhado, preservação obrigatória ou decisão pendente.
4. **Solicitar autorização formal** do responsável pelos dados, com justificativa e escopo.
5. **Revisar previamente** simulação (`dry-run`) e medidas de contenção/recuperação.
6. **Executar somente o tratamento expressamente aprovado**, com validação de permissão,
   limites de caminho, comportamento idempotente, logs mínimos e tratamento de falhas parciais.
7. **Conferir** metadados, armazenamento, backups/rotação e evidências; registrar aceite.

**Padrão enquanto não houver aceite:** preservar anexos, não remover arquivos automaticamente
na exclusão/anonimização de usuários. Documento órfão ou sem autoria **não** é evidência
suficiente para descarte. Não acessar dados reais sem autorização do responsável.

## Registro formal de decisão

- Data da reunião:
- Participantes / responsáveis:
- Categoria(s) discutida(s):
- Decisão e fundamento:
- Prazo e marco inicial (se aprovados):
- Exceções / bloqueios:
- Tratamento dos backups:
- Responsável técnico pela execução:
- Evidências de testes / análise de riscos:
- Aprovação expressa:
- Pendências e próxima revisão:

## Critérios de aceite da Issue #57

- [ ] Política definida e aprovada pela equipe e pelo responsável pelos dados.
- [ ] Inventário autorizado de anexos, metadados e backups afetados, com riscos classificados.
- [ ] Tratamento aprovado implementado e testado, **se aplicável**.
- [ ] Evidências operacionais, controles, documentação e aceite final registrados.

**Status:** preparação técnica; a Issue #57 permanece aberta até esses critérios serem comprovados.
