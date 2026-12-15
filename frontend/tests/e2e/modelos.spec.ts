import { expect, test } from "@playwright/test";

test("mantém um único botão para salvar ao editar um modelo", async ({ page }) => {
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({
      json: { nome: "Advogada Teste", papel: "advogado", primeiro_acesso: false },
    }),
  );
  await page.route("**/api/v1/auth/csrf", (route) =>
    route.fulfill({ json: { csrf_token: "csrf-teste" } }),
  );
  await page.route("**/api/v1/peticoes/modelos", (route) =>
    route.fulfill({
      json: [
        {
          id_modelo: 1,
          nome: "Modelo de teste",
          tipo: "Inicial",
          conteudo_json: { type: "doc", content: [{ type: "paragraph" }] },
          ativo: true,
        },
      ],
    }),
  );

  await page.goto("/peticoes/modelos");
  await page.getByRole("button", { name: "Editar" }).click();

  await expect(page.getByRole("heading", { name: "Editar modelo" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Salvar", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Salvar modelo", exact: true })).toBeVisible();
});
