import { expect, test, type Page } from '@playwright/test';
import { lowContrastText, smallTargets } from './a11y';
import { modelAvailable } from './check-fixture';

// About (owner decision, 24 Nov 2026): who built Molecula and the credits, reached from the footer.
// Credits appear only in this dialog, never on the landing or the check's steps.
const credits = ['Ivanna Kaceviča', '#BuildHybridAI 2026', 'generated with Gemini', 'National Institute on Aging',
  'public sector information licensed under the Open Government Licence v3.0'];
const creditWords = /Open Government Licence|public sector information|generated with Gemini|AI-generated|Kaceviča|BuildHybridAI|Devpost/;

async function openAbout(page: Page) {
  const about = page.getByRole('contentinfo').getByRole('button', { name: 'About', exact: true });
  await about.click();
  const dialog = page.getByRole('dialog', { name: 'About Molecula' });
  await expect(dialog).toBeVisible();
  for (const line of credits) await expect(dialog).toContainText(line);
  await expect(dialog.getByRole('link', { name: '#BuildHybridAI 2026' })).toHaveAttribute('href', 'https://firebasehybridaihackathon.devpost.com/');
  await expect(dialog.getByRole('link', { name: 'Open Government Licence v3.0' }))
    .toHaveAttribute('href', 'https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/');
  expect(await lowContrastText(page)).toEqual([]);
  await dialog.getByRole('button', { name: 'Close' }).click();
  await expect(dialog).toBeHidden();
  await expect(about).toBeFocused();
}

test('the landing footer opens About, and the landing itself shows no credits', async ({ page }) => {
  await modelAvailable(page);
  await page.goto('/');
  await expect(page.getByText(creditWords)).toHaveCount(0);
  await openAbout(page);
});

test('the check footer opens About from a step, and the step itself shows no credits', async ({ page }) => {
  await modelAvailable(page);
  await page.goto('/');
  await page.getByRole('button', { name: 'Start a private check' }).first().click();
  await expect(page.getByRole('navigation', { name: 'Check progress' }).locator('[aria-current="step"]')).toHaveText('1 Photo');
  await expect(page.getByText(creditWords)).toHaveCount(0);
  expect(await smallTargets(page)).toEqual([]);
  await openAbout(page);
});
