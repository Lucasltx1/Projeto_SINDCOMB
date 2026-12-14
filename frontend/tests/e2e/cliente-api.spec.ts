import { expect, test } from "@playwright/test";

import { readResponsePayload } from "../../src/lib/api";

test.describe("cliente HTTP", () => {
  test("decodifica JSON válido uma única vez", async () => {
    const response = new Response(JSON.stringify({ mensagem: "ok" }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });

    await expect(Promise.resolve(readResponsePayload(response))).resolves.toEqual({
      mensagem: "ok",
    });
  });

  test("informa JSON inválido de forma rastreável", async () => {
    const response = new Response("{corpo-invalido", {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });

    await expect(readResponsePayload(response)).rejects.toMatchObject({
      name: "ApiError",
      status: 200,
      message: "Resposta JSON inválida da API",
      body: { rawText: "{corpo-invalido" },
    });
  });

  test("retorna indefinido para resposta 204", async () => {
    const response = new Response(null, { status: 204 });

    await expect(Promise.resolve(readResponsePayload(response))).resolves.toBeUndefined();
  });
});
