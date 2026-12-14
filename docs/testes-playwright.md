# Testes de interface com Playwright

## Escopo e pré-condições

As histórias selecionadas são US-02 (permissões), US-03 (autenticação), US-05 (recuperação de senha) e US-08 (consulta de processos), descritas na Wiki em `Releases_MVP`. A suíte usa Chromium e dados fictícios. São oito testes locais: cinco cenários de interface que simulam a API e três testes focados do cliente HTTP. A suíte integrada inicia backend, PostgreSQL e MailDev reais dentro de um projeto Docker isolado e acrescenta dois cenários.

Pré-requisitos: Node.js compatível com o Next.js, Corepack e Yarn 4. A suíte integrada também requer Bash, Python 3, `curl`, Docker Compose com daemon ativo e as portas locais 3100 e 8000 disponíveis. Para os cenários de interface simulados, na pasta `frontend`:

```bash
corepack enable
yarn install --immutable
yarn playwright install --with-deps chromium
yarn test:e2e
```

Para executar também os fluxos com persistência e envio de e-mail reais em serviços locais descartáveis, a partir da raiz:

```bash
./scripts/run-playwright-integration.sh
```

O script gera credenciais temporárias, inicia PostgreSQL, Redis, backend e MailDev 2.2.1, cria dados fictícios e, ao terminar, remove os containers e volumes desse projeto. A versão do MailDev é fixada porque os testes usam a API `/email` da versão 2. O Next.js é iniciado pelo Playwright em `127.0.0.1:3100`. Traces e relatórios são gravados em `frontend/test-results/` e `frontend/playwright-report/`; o CI publica esses diretórios como artefato. Não use dados reais nos testes ou traces.

## Casos e procedimentos

Cada caso começa em contexto de navegador sem sessão prévia.

| ID / história | Procedimento e dados | Resultado esperado |
| --- | --- | --- |
| CT-01 / US-03 | Login de advogado com API simulada. | A interface confirma o acesso e apresenta as opções compatíveis com o perfil. |
| CT-02 / US-03 | Enviar credenciais inválidas à API simulada. | Erro de autenticação aparece e o formulário continua disponível. |
| CT-03 / US-03 | Simular primeiro acesso e enviar senhas diferentes. | A divergência é informada sem chamada para alteração de senha. |
| CT-04 / US-05 | Solicitar recuperação com API simulada. | A interface exibe a resposta genérica. |
| CT-05 / US-05 | Tentar redefinir senha sem token. | A interface informa que o token está ausente e não envia a redefinição. |
| CT-06 / US-02, US-03, US-08 | Autenticar dois advogados no backend real. O primeiro tem acesso a um processo fictício; o segundo tenta abrir seu ID diretamente. | O primeiro lista o processo; o segundo recebe 404 da API e não vê os dados. O cookie de sessão é HttpOnly. |
| CT-07 / US-05 | Solicitar redefinição para conta fictícia verificada, ler a mensagem real no MailDev, usar o token e entrar com a nova senha. | A API persiste a redefinição e a nova credencial autentica com sucesso. |
| CT-08 / cliente HTTP | Ler uma resposta JSON válida. | O JSON é decodificado corretamente. |
| CT-09 / cliente HTTP | Ler uma resposta com JSON inválido e status HTTP 200. | É lançado `ApiError` com mensagem clara e o texto bruto em `body.rawText`. |
| CT-10 / cliente HTTP | Ler resposta sem corpo com status 204. | O resultado é `undefined`. |

O CT-03 documenta apenas o comportamento da interface quando a API retorna `primeiro_acesso`; não afirma que este seja o fluxo de provisionamento em uso.

## Resultado e limitações

`yarn test:e2e` executa os oito testes locais e relata os dois cenários integrados como ignorados. `./scripts/run-playwright-integration.sh` executa os dez testes, incluindo backend, PostgreSQL, sessão, autorização e entrega de e-mail ao MailDev. Uma falha retorna código diferente de zero; no CI, traces e relatório HTML ficam disponíveis como artefatos. A suíte não substitui testes manuais, testes em outros navegadores ou validações com provedores judiciais reais.

Em 14/12/2026, os dez testes passaram no [CI mais recente da main](https://github.com/Lucasltx1/Projeto_SINDCOMB/actions/runs/49321764083), na revisão `68c3fd9`. Esse resultado não garante aprovação de revisões posteriores.
