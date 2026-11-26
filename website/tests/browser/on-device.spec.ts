import { expect, test } from '@playwright/test';
import { choosePng } from './photo';

test('unsupported local inference fails closed and sends nothing', async ({page}) => {
  const remote: string[] = [];
  page.on('request', req => { if (req.url().startsWith('https:')) remote.push(new URL(req.url()).hostname); });
  await page.addInitScript(() => Object.defineProperty(window,'LanguageModel',{ value: undefined, configurable:true }));
  await page.route(/^https:\/\//, route => route.abort());
  await page.goto('/?on-device');
  await choosePng(page);
  await page.getByRole('button',{name:'Analyze photo locally'}).click();
  await expect(page.getByText(/built-in AI isn’t available in this browser/)).toBeVisible();
  expect(remote).toEqual([]);
});

test('renders bounded A/B/C through the Firebase adapter and rejects malformed output', async ({page}) => {
  const remote: string[] = [];
  page.on('request', r => { if (r.url().startsWith('https:')) remote.push(new URL(r.url()).hostname); });
  await page.addInitScript(() => {
    let calls = 0;
    Object.defineProperty(window, 'LanguageModel', {value:{
      availability: async () => 'available',
      create: async () => ({
        prompt: async () => ++calls === 1 ? JSON.stringify({
          A:{description:'Sides appear similar',uncertainty:'Appearance only'},
          B:{description:'Edge appears uneven',uncertainty:'Detail is limited'},
          C:{description:'Cannot assess from this image',uncertainty:'Unable to assess'},
        }) : 'malignant', destroy: () => {},
      }),
    },configurable:true});
  });
  await page.goto('/?on-device');
  await choosePng(page);
  const analyze = page.getByRole('button',{name:'Analyze photo locally'});
  await analyze.click();
  await expect(page.getByText('Sides appear similar')).toBeVisible();
  await expect(page.getByText('Edge appears uneven')).toBeVisible();
  await expect(page.getByText('Cannot assess from this image')).toBeVisible();
  // The model's uncertainty label stays hidden (#63).
  await expect(page.getByText('Unable to assess')).toHaveCount(0);
  await analyze.click();
  await expect(page.getByText(/unusable answer/)).toBeVisible();
  await expect(page.getByText('Sides appear similar')).toHaveCount(0);
  expect(remote).toEqual([]);
});

test('reports an image decoding failure without exposing the input', async ({page}) => {
  await page.route(/https:\/\//, route => route.abort());
  await page.goto('/?on-device');
  await page.getByLabel('Test image').setInputFiles({name:'bad.png',mimeType:'image/png',buffer:Buffer.from([137,80,78,71,13,10,26,10])});
  await page.getByRole('button',{name:'Analyze photo locally'}).click();
  await expect(page.getByText(/Choose a readable JPEG/)).toBeVisible();
});

test('a present Prompt API with an unavailable image model fails closed', async ({page}) => {
  const requests: string[] = [];
  page.on('request', req => { if (req.url().startsWith('https:')) requests.push(new URL(req.url()).hostname); });
  await page.addInitScript(() => Object.defineProperty(window, 'LanguageModel', {
    value: { availability: async () => 'unavailable', create: async () => { throw Error('unexpected call'); } },
  }));
  await page.goto('/?on-device');
  await choosePng(page);
  await page.getByRole('button',{name:'Analyze photo locally'}).click();
  await expect(page.getByText(/built-in AI isn’t available in this browser/)).toBeVisible();
  expect(requests).toEqual([]);
});

test('keeps untouched A/B/C suggestions unconfirmed until user explicitly reviews each item', async ({page}) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, 'LanguageModel', {
      value: {
        availability: async () => 'available',
        create: async () => ({
          prompt: async () => JSON.stringify({
            A: { description: 'Sides appear similar', uncertainty: 'Appearance only' },
            B: { description: 'Edge appears uneven', uncertainty: 'Detail is limited' },
            C: { description: 'One visible shade', uncertainty: 'Appearance only' },
          }),
          destroy: () => {},
        }),
      },
      configurable: true,
    });
  });
  await page.goto('/?on-device');
  await choosePng(page);
  await page.getByRole('button', { name: 'Analyze photo locally' }).click();

  await expect(page.getByText('0 of 3 reviewed')).toBeVisible();
  await expect(page.locator('input[name^="decision-"]:checked')).toHaveCount(0);

  await page.locator('input[name="decision-A"][value="agree"]').check();
  await expect(page.getByText('1 of 3 reviewed')).toBeVisible();

  await page.locator('input[name="decision-B"][value="disagree"]').check();
  // A correction is one of the fixed answers; there is no text box.
  await expect(page.getByRole('textbox')).toHaveCount(0);
  const correction = page.getByRole('radio', { name: 'The whole edge looks sharp and even' });
  await correction.check();
  await expect(correction).toBeChecked();
  await expect(page.getByText('2 of 3 reviewed')).toBeVisible();
  await expect(page.getByText('Edge appears uneven')).toBeVisible();

  await page.locator('input[name="decision-C"][value="unsure"]').check();
  await expect(page.getByText('3 of 3 reviewed')).toBeVisible();
});

