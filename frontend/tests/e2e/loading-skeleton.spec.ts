import { expect, test } from "@playwright/test";

test("shows a skeleton instead of loading text while processes are loading", async ({ page }) => {
  let releaseProcessos!: () => void;
  const processosCarregados = new Promise<void>((resolve) => {
    releaseProcessos = resolve;
  });

  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({ json: { nome: "Advogado Teste", papel: "advogado" } }),
  );
  await page.route("**/api/v1/auth/csrf", (route) =>
    route.fulfill({ json: { csrf_token: "csrf-teste" } }),
  );
  await page.route("**/api/v1/processos*", async (route) => {
    await processosCarregados;
    await route.fulfill({ json: [] });
  });

  await page.goto("/processos");
  await expect(page.getByRole("status", { name: "Carregando processos" })).toBeVisible();
  await expect(page.locator('[data-slot="skeleton"]')).toHaveCount(2);

  releaseProcessos();
  await expect(page.getByText("Não há processos ativos.")).toBeVisible();
});
