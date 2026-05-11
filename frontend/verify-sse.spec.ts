/**
 * SSE streaming verification script.
 * Run: npx playwright test verify-sse.spec.ts --reporter=line
 *
 * Uses page.route() to mock auth + SSE endpoint — no real login needed.
 * Checks:
 *   1. SSE fetch opens and receives all tokens
 *   2. No JSON parse errors (lineBuffer fix verified)
 *   3. Stream closes cleanly
 *   4. Final rendered text contains expected content
 */
import { test, expect } from "@playwright/test";

const API = "http://localhost:8000/api/v1";

const MOCK_TOKENS = ["Syarat ", "kelulusan ", "sarjana ", "di ITB ", "adalah..."];

test.use({ baseURL: "http://localhost:5173" });

test("SSE streaming: tokens received and rendered correctly", async ({ page }) => {
  // ── Mock /users/me so ProtectedRoute passes ───────────────────────────────
  await page.route(`${API}/users/me`, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: "test-user-id",
        full_name: "Test User",
        identity_number: "13522001",
        email: "test@mahasiswa.itb.ac.id",
        role: "mahasiswa",
        is_admin: false,
        is_active: true,
      }),
    }),
  );

  // ── Mock sessions list + create ───────────────────────────────────────────
  await page.route(`${API}/chat/sessions`, async (route) => {
    if (route.request().method() === "GET") {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ sessions: [], total: 0 }),
      });
    }
    return route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        id: "mock-session-id",
        title: "Test session",
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        message_count: 0,
      }),
    });
  });

  // ── Mock session messages (called after query invalidation) ───────────────
  await page.route(`${API}/chat/sessions/mock-session-id`, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ messages: [], session_id: "mock-session-id" }),
    }),
  );

  // ── Mock SSE stream ───────────────────────────────────────────────────────
  await page.route(`${API}/chat/stream`, async (route) => {
    const body = [
      `event: sources\ndata: []\n\n`,
      ...MOCK_TOKENS.map((t) => `event: token\ndata: ${JSON.stringify(t)}\n\n`),
      `event: done\ndata: {}\n\n`,
    ].join("");

    return route.fulfill({
      status: 200,
      headers: {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",
      },
      body,
    });
  });

  // ── Capture [SSE] console logs ────────────────────────────────────────────
  const consoleLogs: string[] = [];
  page.on("console", (msg) => {
    const text = msg.text();
    if (text.startsWith("[SSE]") || msg.type() === "error") {
      consoleLogs.push(`[${msg.type()}] ${text}`);
    }
  });

  // ── Navigate ──────────────────────────────────────────────────────────────
  await page.goto("/chat", { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(1500);

  const finalUrl = page.url();
  console.log("Final URL:", finalUrl);
  expect(finalUrl, "should not redirect to /login").not.toContain("/login");

  // ── Chat input ────────────────────────────────────────────────────────────
  const input = page.locator("textarea").first();
  await expect(input).toBeVisible({ timeout: 5000 });

  // ── Send message & wait for stream ───────────────────────────────────────
  await input.fill("Apa syarat kelulusan sarjana di ITB?");
  await page.keyboard.press("Enter");
  await page.waitForTimeout(3000);

  // ── Print diagnostics ─────────────────────────────────────────────────────
  console.log("\n=== SSE Console Logs ===");
  consoleLogs.forEach((l) => console.log(" ", l));

  // ── Evaluate ──────────────────────────────────────────────────────────────
  const sseOpened = consoleLogs.some((l) => l.includes("[SSE] Opening fetch stream"));
  const tokenLogs = consoleLogs.filter((l) => l.includes("[SSE] token #"));
  const parseErrors = consoleLogs.filter((l) => l.includes("Failed to parse"));
  const streamDone = consoleLogs.some(
    (l) => l.includes("stream done") || l.includes("Reader loop exited"),
  );

  const finalText = await page
    .locator('[class*="prose"]')
    .last()
    .textContent()
    .catch(() => "");

  console.log("\n=== Summary ===");
  console.log("  SSE fetch opened     :", sseOpened);
  console.log("  Tokens received      :", tokenLogs.length, "/ expected", MOCK_TOKENS.length);
  console.log("  Parse errors         :", parseErrors.length);
  console.log("  Stream closed cleanly:", streamDone);
  console.log("  Final rendered text  :", JSON.stringify(finalText?.trim() ?? ""));
  console.log("  Expected to contain  :", JSON.stringify(MOCK_TOKENS.join("")));

  expect(sseOpened, "fetch stream should have opened").toBe(true);
  expect(tokenLogs.length, `should receive ${MOCK_TOKENS.length} tokens`).toBe(MOCK_TOKENS.length);
  expect(parseErrors.length, "no parse errors").toBe(0);
  expect(streamDone, "stream should close cleanly").toBe(true);
  expect(finalText?.trim() ?? "", "rendered text should contain first token").toContain(
    MOCK_TOKENS[0].trim(),
  );
});
