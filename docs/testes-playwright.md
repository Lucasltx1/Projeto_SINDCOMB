# Testes de interface com Playwright

## Escopo e pré-condições

As histórias selecionadas são US-03 (autenticação) e US-05 (recuperação de senha), descritas na Wiki em `Releases_MVP`. A suíte usa Chromium, dados fictícios e respostas simuladas para a API. Ela exercita o navegador e o frontend real, mas **não valida** backend, banco, cookies reais, envio de e-mail ou integração ponta a ponta completa.

Pré-requisitos: Node.js compatível com o Next.js, Corepack e Yarn 4. Na primeira execução, na pasta `frontend`:

```bash
corepack enable
yarn install --immutable
yarn playwright install --with-deps chromium
yarn test:e2e
```

O Playwright inicia o Next.js em `127.0.0.1:3100` e encerra o processo ao final; a porta precisa estar livre. Não é necessário iniciar o backend para esta suíte. Um erro faz o comando retornar código diferente de zero; traces de falhas ficam em `frontend/test-results/`. O CI também executa a suíte e guarda os resultados em caso de falha. Não use dados reais nos testes ou traces.

## Casos e procedimentos

Cada caso começa em contexto de navegador independente, sem sessão prévia. Nos casos com API, o Playwright intercepta a chamada e devolve a resposta descrita.

| ID / história | Procedimento e dados | Resultado esperado |
| --- | --- | --- |
| CT-01 / US-03 | Em `/login`, informar `advogado` e `senha-de-teste`; enviar. API simulada retorna advogado autenticado. | Requisição contém as credenciais; tela confirma o acesso e mostra modelos de petição, sem opção de administração. |
| CT-02 / US-03 | Informar usuário e senha inválidos; enviar. API simulada retorna 401. | Mensagem de credenciais inválidas aparece e o formulário continua disponível. |
| CT-03 / US-03 | Autenticar com resposta simulada de primeiro acesso; preencher senhas de 12 ou mais caracteres diferentes e salvar. | Mensagem de divergência aparece; nenhuma alteração de senha é enviada. |
| CT-04 / US-05 | Seguir “Esqueci minha senha”, informar `teste@example.com` e solicitar instruções. API simulada retorna mensagem genérica. | Requisição contém o e-mail e a mensagem de resposta aparece. |
| CT-05 / US-05 | Acessar `/redefinir-senha` sem token, preencher senhas iguais de 12 ou mais caracteres e enviar. | Mensagem de token ausente aparece; nenhuma redefinição é enviada. |

O CT-03 verifica o comportamento atualmente implementado quando a API retorna `primeiro_acesso`; não afirma que este seja o fluxo de provisionamento em uso.

## Registro de execução

Em 14/12/2026, os cinco casos passaram localmente em Chromium pelo comando `yarn test:e2e`. O resultado aplica-se à revisão que introduziu esta suíte, não garante resultados futuros ou aprovação de outros fluxos. Os testes simulam a API; a validação integrada permanece pendente.

## Critérios e próximos passos

A suíte passa quando todos os casos passam; qualquer falha deve ser investigada antes da entrega. Ampliar a cobertura com ambiente isolado de backend, banco e e-mail de teste e validar processos, permissões e demais histórias críticas. Complementar com testes em outros navegadores e com a revisão manual prevista na Wiki.
