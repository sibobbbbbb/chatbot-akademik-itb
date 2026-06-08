import { test, expect } from '@playwright/test';
import { injectAuthCookie } from './helpers/auth';

test('E2E-2: Sumber dokumen tetap tampil saat riwayat percakapan dibuka kembali', async ({ context, page }) => {
  await injectAuthCookie(context, page);

  await page.goto('/chat');

  await page.getByTestId('chat-input').fill('Apa syarat kelulusan program sarjana di ITB?');
  await page.getByTestId('chat-submit-button').click();

  // Wait for AI to finish responding and source panel to appear
  await page.waitForSelector('[data-testid="source-document-panel"]', { timeout: 90000 });

  const sourcePanel = page.getByTestId('source-document-panel');
  await expect(sourcePanel).toBeVisible();

  // Expand sources and record count
  await sourcePanel.getByRole('button').click();
  await page.waitForSelector('[data-testid="source-document-item"]');
  const originalCount = await page.getByTestId('source-document-item').count();
  expect(originalCount).toBeGreaterThanOrEqual(1);

  // Navigate to new chat (simulates going back to home)
  await page.goto('/chat');

  // Wait for chat-history-item to appear in sidebar (most recent session)
  await page.waitForSelector('[data-testid="chat-history-item"]', { timeout: 10000 });

  // Click the first (most recent) history item
  await page.getByTestId('chat-history-item').first().click();

  // Wait for the session's messages to load and source panel to appear
  await page.waitForSelector('[data-testid="source-document-panel"]', { timeout: 15000 });

  const historySourcePanel = page.getByTestId('source-document-panel');
  await expect(historySourcePanel).toBeVisible();

  // Expand sources in history view
  await historySourcePanel.getByRole('button').click();
  await page.waitForSelector('[data-testid="source-document-item"]');

  const historyItems = page.getByTestId('source-document-item');
  const historyCount = await historyItems.count();
  expect(historyCount).toBe(originalCount);

  const firstText = await historyItems.first().textContent();
  expect(firstText?.trim()).toBeTruthy();

  await page.screenshot({ path: 'playwright-report/e2e2-history-persistence.png', fullPage: false });
});
