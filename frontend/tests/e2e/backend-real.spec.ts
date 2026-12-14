import { expect, test } from "@playwright/test";

const API_URL = "http://127.0.0.1:8000";
const PROCESS_NUMBER = "0000001-00.2026.8.19.0001";
const PASSWORD_INITIAL = "SenhaE2E-Forte-2026!";

test.describe("integração real com API, PostgreSQL e e-mail de teste", () => {
  test.describe.configure({ timeout: 60_000 });
  test.skip(
    !process.env.SINDCOMB_E2E_REAL_API,
    "Execute scripts/run-playwright-integration.sh para iniciar os serviços isolados.",
  );

  test("autentica e impede acesso direto a processo sem permissão", async ({ page }) => {
    async function entrar(usuario: string) {
      await page.goto("/login");
      await page.getByLabel("E-mail ou usuário").fill(usuario);
      await page.getByLabel("Senha", { exact: true }).fill(PASSWORD_INITIAL);
      await page.getByRole("button", { name: "Entrar", exact: true }).click();
      await expect(page.getByRole("status")).toContainText("Acesso autenticado");
    }

    await entrar("e2e-advogado-a");
    const cookie = (await page.context().cookies(`${API_URL}/api/v1/`)).find(
      (item) => item.name === "sindcomb_access_token",
    );
    expect(cookie?.httpOnly).toBe(true);

    const listaAutorizada = page.waitForResponse(
      (response) =>
        new URL(response.url()).pathname === "/api/v1/processos" &&
        response.request().method() === "GET",
    );
    await page.goto("/processos");
    const respostaLista = await listaAutorizada;
    expect(respostaLista.ok()).toBe(true);
    const processos = (await respostaLista.json()) as Array<{
      id: string;
      dados: { numero: string };
    }>;
    const processo = processos.find((item) => item.dados.numero === PROCESS_NUMBER);
    expect(processo).toBeDefined();
    if (!processo) {
      throw new Error("O processo fictício não foi retornado para o advogado autorizado.");
    }
    await expect(page.getByText(PROCESS_NUMBER, { exact: true })).toBeVisible();

    await page.context().clearCookies();
    await entrar("e2e-advogado-b");
    const detalheNegado = page.waitForResponse(
      (response) =>
        new URL(response.url()).pathname === `/api/v1/processos/${processo.id}` &&
        response.request().method() === "GET",
    );
    await page.goto(`/processos/${processo.id}`);
    const respostaNegada = await detalheNegado;
    expect(respostaNegada.status()).toBe(404);
    await expect(page.getByRole("main").getByRole("alert")).toContainText("Processo não encontrado.");
  });

  test("recupera senha com a mensagem recebida no MailDev e valida a credencial", async ({
    page,
    request,
  }) => {
    const maildevUrl = process.env.SINDCOMB_E2E_MAILDEV_URL;
    if (!maildevUrl) {
      throw new Error("SINDCOMB_E2E_MAILDEV_URL precisa apontar para o MailDev de teste.");
    }

    await page.goto("/login");
    await page.getByRole("link", { name: "Esqueci minha senha" }).click();
    await page.getByLabel("E-mail", { exact: true }).fill("e2e-recuperacao@example.test");
    await page.getByRole("button", { name: "Enviar instruções" }).click();
    await expect(page.getByRole("status")).toHaveText(
      "Se houver uma conta elegível para este e-mail, enviaremos instruções para redefinir a senha.",
    );

    await expect
      .poll(
        async () => {
          const resposta = await request.get(`${maildevUrl}/email`);
          if (!resposta.ok()) return 0;
          const mensagens = (await resposta.json()) as Array<{ id: string }>;
          return mensagens.length;
        },
        { timeout: 30_000 },
      )
      .toBeGreaterThan(0);

    const listaMensagens = await request.get(`${maildevUrl}/email`);
    const mensagens = (await listaMensagens.json()) as Array<{ id: string }>;
    if (!mensagens[0]) {
      throw new Error("MailDev não retornou a mensagem de recuperação esperada.");
    }
    const mensagem = await request.get(
      `${maildevUrl}/email/${encodeURIComponent(mensagens[0].id)}`,
    );
    expect(mensagem.ok()).toBe(true);
    const conteudo = (await mensagem.json()) as { text?: string; html?: string };
    const textoMensagem = [conteudo.text, conteudo.html].filter(Boolean).join("\n");
    const token = textoMensagem.match(/\/redefinir-senha#token=([A-Za-z0-9_%+-]+)/)?.[1];
    if (!token) {
      throw new Error("A mensagem do MailDev não contém um link de redefinição válido.");
    }

    await page.goto(`/redefinir-senha#token=${encodeURIComponent(decodeURIComponent(token))}`);
    await page.getByLabel("Nova senha", { exact: true }).fill("SenhaE2E-Nova-2026!");
    await page.getByLabel("Confirme a nova senha").fill("SenhaE2E-Nova-2026!");
    await page.getByRole("button", { name: "Redefinir senha" }).click();
    await expect(page.getByRole("status")).toHaveText(
      "Senha redefinida. Entre novamente com a nova senha.",
    );

    await page.goto("/login");
    await page.getByLabel("E-mail ou usuário").fill("e2e-recuperacao");
    await page.getByLabel("Senha", { exact: true }).fill("SenhaE2E-Nova-2026!");
    await page.getByRole("button", { name: "Entrar", exact: true }).click();
    await expect(page.getByRole("status")).toContainText("Acesso autenticado");
  });
});
