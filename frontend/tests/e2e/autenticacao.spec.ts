import { expect, test } from "@playwright/test";

test.describe("US-03 e US-05: acesso e recuperação", () => {
  test("autentica um advogado e apresenta suas opções", async ({ page }) => {
    await page.route("**/api/v1/auth/login", async (route) => {
      expect(route.request().method()).toBe("POST");
      expect(route.request().postDataJSON()).toEqual({ usuario: "advogado", senha: "senha-de-teste" });
      await route.fulfill({
        json: { csrf_token: "csrf-teste", usuario: { nome: "Advogada Teste", papel: "advogado", primeiro_acesso: false } },
      });
    });
    await page.goto("/login");
    await page.getByLabel("E-mail ou usuário").fill("advogado");
    await page.getByLabel("Senha", { exact: true }).fill("senha-de-teste");
    await page.getByRole("button", { name: "Entrar", exact: true }).click();
    await expect(page.getByRole("status")).toContainText("Acesso autenticado para Advogada Teste (advogado)");
    await expect(page.getByRole("link", { name: "Modelos de petição" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Administração" })).toHaveCount(0);
  });

  test("apresenta erro para credenciais inválidas", async ({ page }) => {
    await page.route("**/api/v1/auth/login", (route) =>
      route.fulfill({ status: 401, json: { detail: "Credenciais inválidas." } }),
    );
    await page.goto("/login");
    await page.getByLabel("E-mail ou usuário").fill("invalido");
    await page.getByLabel("Senha", { exact: true }).fill("senha-incorreta");
    await page.getByRole("button", { name: "Entrar", exact: true }).click();
    await expect(page.getByRole("main").getByRole("alert")).toHaveText("Credenciais inválidas.");
    await expect(page.getByLabel("Senha", { exact: true })).toBeVisible();
  });

  test("exige confirmação igual no primeiro acesso sem enviar alteração", async ({ page }) => {
    let alteracoes = 0;
    await page.route("**/api/v1/auth/login", (route) =>
      route.fulfill({ json: { csrf_token: "csrf-teste", usuario: { nome: "Teste", papel: "advogado", primeiro_acesso: true } } }),
    );
    await page.route("**/api/v1/auth/alterar-senha", async (route) => {
      alteracoes += 1;
      await route.abort();
    });
    await page.goto("/login");
    await page.getByLabel("E-mail ou usuário").fill("advogado");
    await page.getByLabel("Senha", { exact: true }).fill("senha-de-teste");
    await page.getByRole("button", { name: "Entrar", exact: true }).click();
    await page.getByLabel("Nova senha (mínimo de 12 caracteres)").fill("senha-nova-123");
    await page.getByLabel("Confirme a nova senha").fill("senha-outra-123");
    await page.getByRole("button", { name: "Salvar nova senha" }).click();
    await expect(page.getByRole("main").getByRole("alert")).toHaveText("As senhas não coincidem.");
    expect(alteracoes).toBe(0);
  });

  test("solicita recuperação e exibe resposta da API", async ({ page }) => {
    await page.route("**/api/v1/auth/solicitar-recuperacao-senha", async (route) => {
      expect(route.request().method()).toBe("POST");
      expect(route.request().postDataJSON()).toEqual({ email: "teste@example.com" });
      await route.fulfill({ json: { mensagem: "Se a conta estiver ativa, enviaremos instruções." } });
    });
    await page.goto("/login");
    await page.getByRole("link", { name: "Esqueci minha senha" }).click();
    await page.getByLabel("E-mail", { exact: true }).fill("teste@example.com");
    await page.getByRole("button", { name: "Enviar instruções" }).click();
    await expect(page.getByRole("status")).toHaveText("Se a conta estiver ativa, enviaremos instruções.");
  });

  test("não redefine senha sem token", async ({ page }) => {
    let alteracoes = 0;
    await page.route("**/api/v1/auth/redefinir-senha", async (route) => {
      alteracoes += 1;
      await route.abort();
    });
    await page.goto("/redefinir-senha");
    await page.getByLabel("Nova senha", { exact: true }).fill("senha-nova-123");
    await page.getByLabel("Confirme a nova senha").fill("senha-nova-123");
    await page.getByRole("button", { name: "Redefinir senha" }).click();
    await expect(page.getByRole("main").getByRole("alert")).toContainText("O link não contém um token válido.");
    expect(alteracoes).toBe(0);
  });
});
