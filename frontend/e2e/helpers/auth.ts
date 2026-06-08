import type { BrowserContext, Page } from '@playwright/test';

export async function injectAuthCookie(context: BrowserContext, page: Page): Promise<void> {
  const response = await fetch('http://localhost:8000/api/v1/auth/test-token', {
    method: 'POST',
  });

  if (!response.ok) {
    throw new Error(`Failed to get test token: ${response.status} ${response.statusText}`);
  }

  const { access_token } = await response.json() as { access_token: string };

  await context.addCookies([
    {
      name: 'access_token',
      value: access_token,
      domain: 'localhost',
      path: '/',
      httpOnly: true,
      secure: false,
      sameSite: 'Lax',
    },
  ]);

  await page.goto('/');
}
