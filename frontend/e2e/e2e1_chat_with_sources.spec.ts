import { test, expect } from '@playwright/test';
import { injectAuthCookie } from './helpers/auth';

test('E2E-1: Chat dengan sumber dokumen muncul setelah jawaban', async ({ context, page }) => {
  await injectAuthCookie(context, page);

  await page.goto('/chat');

  const chatInput = page.getByTestId('chat-input');
  await chatInput.fill('Apa syarat kelulusan program sarjana di ITB?');
  await page.getByTestId('chat-submit-button').click();

  // Wait for streaming to finish and source panel to appear (up to 90s for AI response)
  await page.waitForSelector('[data-testid="source-document-panel"]', { timeout: 90000 });

  const sourcePanel = page.getByTestId('source-document-panel');
  await expect(sourcePanel).toBeVisible();

  // Click the expand button inside the panel to reveal source items
  await sourcePanel.getByRole('button').click();

  await page.waitForSelector('[data-testid="source-document-item"]');

  const sourceItems = page.getByTestId('source-document-item');
  const count = await sourceItems.count();
  expect(count).toBeGreaterThanOrEqual(1);

  const firstText = await sourceItems.first().textContent();
  expect(firstText?.trim()).toBeTruthy();

  await page.screenshot({ path: 'playwright-report/e2e1-chat-with-sources.png', fullPage: false });
});
