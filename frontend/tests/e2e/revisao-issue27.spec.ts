import { expect, test } from "@playwright/test";

test.describe("Revisão da issue 27", () => {
  test("valida CPF e executa o cadastro administrativo de associado", async ({ page }) => {
    await page.route("**/api/v1/auth/me", (route) =>
      route.fulfill({
        json: { id_usuario: 1, nome: "Administrador", papel: "administrador" },
      }),
    );
    await page.route("**/api/v1/auth/csrf", (route) =>
      route.fulfill({ json: { csrf_token: "csrf-teste" } }),
    );
    await page.route("**/api/v1/admin/advogados", (route) =>
      route.fulfill({ json: [] }),
    );
    await page.route("**/api/v1/admin/associados", (route, request) => {
      if (request.method() === "POST") {
        return route.fulfill({
          status: 201,
          json: { id: 10, nome: "Associado Teste", cpf: null, email: "teste@example.com", telefone: null },
        });
      }
      return route.fulfill({ json: [] });
    });

    await page.goto("/admin");
    await page.locator("#assoc-nome").fill("Associado Teste");
    await page.locator("#assoc-cpf").fill("11111111111");
    await page.locator("#assoc-email").fill("teste@example.com");
    await page.locator("form").filter({ has: page.locator("#assoc-nome") }).getByRole("button", { name: "Cadastrar", exact: true }).click();
    await expect(page.getByRole("main").getByRole("alert")).toContainText("CPF inválido");

    await page.locator("#assoc-cpf").fill("");
    await page.locator("form").filter({ has: page.locator("#assoc-nome") }).getByRole("button", { name: "Cadastrar", exact: true }).click();
    await expect(page.getByRole("main").getByRole("status")).toContainText("Associado cadastrado com sucesso");
  });

  test("conclui um prazo pendente pela interface", async ({ page }) => {
    let prazoStatus: "pendente" | "concluido" = "pendente";

    await page.route("**/api/v1/auth/csrf", (route) =>
      route.fulfill({ json: { csrf_token: "csrf-teste" } }),
    );
    await page.route("**/api/v1/prazos?*", (route) => {
      return route.fulfill({
        json: [{
          id_prazo: 1,
          id_processo: 101,
          descricao: "Audiência de instrução",
          data_vencimento: "2026-12-20",
          status: prazoStatus,
          atrasado: false,
          dias_restantes: 4,
        }],
      });
    });
    await page.route("**/api/v1/prazos/1", async (route) => {
      expect(route.request().method()).toBe("PATCH");
      expect(route.request().postDataJSON()).toEqual({ status: "concluido" });
      prazoStatus = "concluido";
      await route.fulfill({
        json: {
          id_prazo: 1,
          id_processo: 101,
          descricao: "Audiência de instrução",
          data_vencimento: "2026-12-20",
          status: "concluido",
          atrasado: false,
          dias_restantes: 4,
        },
      });
    });

    await page.goto("/prazos");
    await expect(page.getByText("Audiência de instrução")).toBeVisible();
    await page.getByRole("button", { name: "Concluir", exact: true }).click();
    await expect(page.getByText("Concluído", { exact: true })).toBeVisible();
  });

  test("não apresenta overflow horizontal em telas móveis", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.route("**/api/v1/auth/me", (route) =>
      route.fulfill({
        json: { id_usuario: 1, nome: "Administrador", papel: "administrador" },
      }),
    );
    await page.route("**/api/v1/auth/csrf", (route) =>
      route.fulfill({ json: { csrf_token: "csrf-teste" } }),
    );
    await page.route("**/api/v1/admin/advogados", (route) => route.fulfill({ json: [] }));
    await page.route("**/api/v1/admin/associados", (route) => route.fulfill({ json: [] }));
    await page.route("**/api/v1/prazos?*", (route) => route.fulfill({ json: [] }));

    await page.goto("/admin");
    await expect(page.getByRole("heading", { name: "Painel Administrativo - SINDCOMB" })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);

    await page.goto("/prazos");
    await expect(page.getByRole("heading", { name: "Prazos" })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
  });
});
