import { expect, test } from '@playwright/test';
import { acceptPhoto, borderCorrections, evidence, review, startPhoto, uploadExample } from './check-fixture';

test('two private checks retain conflicting reviews and show identical general warnings', async ({page,context}) => {
  test.setTimeout(480_000);
  const requests: string[] = [];
  page.on('request', request => {
    const url = new URL(request.url());
    if (['http:', 'https:'].includes(url.protocol) && url.origin !== 'http://127.0.0.1:4174') {
      requests.push(url.origin);
    }
  });
  await page.route(/^https:\/\//, route => route.abort());
  await page.addInitScript(()=>Object.defineProperty(window,'LanguageModel',{value:{
    availability:async()=>'available',create:async()=>({destroy(){},prompt:async()=>JSON.stringify({
      A:{description:'Sides appear similar',uncertainty:'Appearance only'},
      B:{description:'Edge appears even',uncertainty:'Detail is limited'},
      C:{description:'Cannot assess from this image',uncertainty:'Unable to assess'},
    })}),
  }}));
  const warnings: string[] = [];
  for(let i=0;i<2;i++) {
    if(i===0) await startPhoto(page);
    else {
      await page.getByRole('button',{name:'Start a private check'}).first().click();
      await uploadExample(page, 'image/jpeg');
    }
    const photoUrl = await page.getByRole('img',{name:'Photo selected for this check'}).getAttribute('src');
    expect(photoUrl).toMatch(/^blob:/);
    // The analysis starts as soon as the photo is accepted, so go offline first.
    if(i===0) await context.setOffline(true);
    await acceptPhoto(page, i === 0);
    const correction = i===0 ? borderCorrections[1] : '';
    await review(page,correction);
    if (i === 0) {
      await page.getByRole('button',{name:'Back to observations'}).click();
      // Back on the step, each reviewed card is folded into its record; Change opens it with the answer kept.
      const border = page.getByRole('region',{name:'B, Border, reviewed'});
      await expect(border).toContainText('Edge appears even');
      await expect(border).toContainText(correction,{ignoreCase:true});
      await border.getByRole('button',{name:/^Change/}).click();
      await expect(page.locator('input[name=decision-B][value=disagree]')).toBeFocused();
      await expect(page.getByRole('radio',{name:correction,exact:true})).toBeChecked();
      await page.getByRole('button',{name:'Done with B'}).click();
      await expect(page.getByRole('button',{name:/^Change B/})).toBeFocused();
      await page.getByRole('button',{name:'Start over',exact:true}).click();
      await page.getByRole('button',{name:'Keep this check'}).click();
      await evidence(page,'review.png');
      await page.getByRole('button',{name:'Continue to size question'}).click();
    }
    const sizeAnswer = i === 0 ? 'No' : 'Yes';
    const size = page.getByRole('group', { name: 'Is the spot larger than 6 mm (0.25 in)?' });
    const yes = size.getByRole('radio', { name: 'Yes' });
    const no = size.getByRole('radio', { name: 'No' });
    await expect(size.getByRole('radio')).toHaveCount(2);
    const continueButton = page.getByRole('button', { name: 'Continue to questions' });
    await expect(continueButton).toBeDisabled();
    for (const radio of [yes, no]) {
      const target = await radio.locator('..').boundingBox();
      expect(target?.width).toBeGreaterThanOrEqual(44);
      expect(target?.height).toBeGreaterThanOrEqual(44);
    }
    await yes.focus();
    await page.keyboard.press(i === 0 ? 'ArrowRight' : 'Space');
    await expect(i === 0 ? no : yes).toBeChecked();
    if (i === 0) await evidence(page, 'size.png');
    await continueButton.click();
    await page.getByRole('button', { name: 'Back to size question' }).click();
    await expect(i === 0 ? no : yes).toBeChecked();
    await continueButton.click();
    await expect(page.getByRole('button',{name:'See my summary'})).toBeDisabled();
    for(const field of ['isNew','changed','symptoms','different']) {
      const group=page.locator('fieldset').filter({has:page.locator('input[name='+field+']')});
      await group.getByRole('radio',{name:i===0?'Not sure':'Yes',exact:true}).check();
    }
    if (i===0) await evidence(page,'questions.png');
    await page.getByRole('button',{name:'See my summary'}).click();
    await expect(page.getByRole('heading',{name:'Your ABCDE summary'})).toBeVisible();
    const border=page.locator('article').filter({has:page.getByRole('heading',{name:'Border'})});
    await expect(border).toContainText('Edge appears even');
    if(correction) await expect(border).toContainText('Corrected: '+correction,{ignoreCase:true});
    else await expect(border).toContainText('Disagree');
    const diameter = page.locator('article').filter({ has: page.getByRole('heading', { name: 'Diameter' }) });
    await expect(diameter.locator('p')).toHaveText(`Your size answer: ${sizeAnswer}`);
    // Only the person's own answers circle a letter: A agreed "similar", B corrected to "ragged" in the first run, D said Yes in the second.
    const tile = (name: string) => page.locator('article').filter({ has: page.getByRole('heading', { name }) });
    await expect(tile('Asymmetry')).toContainText('Not noticed');
    await expect(tile('Asymmetry').locator('.letter-ring')).toHaveCount(0);
    await expect(border).toContainText(correction ? 'Noticed' : 'Disagree');
    await expect(border.locator('.letter-ring')).toHaveCount(correction ? 1 : 0);
    await expect(diameter.locator('.letter-ring')).toHaveCount(sizeAnswer === 'Yes' ? 1 : 0);
    await expect(diameter).toContainText(sizeAnswer === 'Yes' ? 'Noticed' : 'Not noticed');
    await expect(page.locator('article').last()).toContainText(i===0?'Not sure':'Yes');
    if (i===0) await evidence(page,'summary.png');
    warnings.push(await page.getByRole('complementary',{name:'General warning signs to know about'}).innerText());
    expect(requests).toEqual([]);
    if(i===0) await context.setOffline(false);
    await page.getByRole('button',{name:'Start over',exact:true}).click();
    await page.getByRole('button',{name:'Clear and start over'}).click();
    await expect(page.getByRole('heading',{name:'From anxious searching to informed preparation'})).toBeVisible();
    await expect(page.getByText(borderCorrections[1],{exact:false})).toHaveCount(0);
    expect(await page.evaluate(async url => {
      try { await fetch(url!); return true; } catch { return false; }
    },photoUrl)).toBe(false);
  }
  expect(warnings[1]).toBe(warnings[0]);
});

test('shadows, multiple spots, glare and poor focus require another photo', async({page})=>{
  await startPhoto(page);
  for(const problem of ['Blur, glare or shadows hide detail','Several spots or the target is unclear']) {
    await page.getByRole('radio',{name:problem}).check();
    await expect(page.getByRole('alert')).toBeVisible();
    await expect(page.getByRole('button',{name:'Continue to observations'})).toBeDisabled();
    await page.getByRole('button',{name:'Retake photo'}).click();
    await uploadExample(page);
  }
  await page.getByRole('button',{name:'Retake photo'}).click();
  for(const [color,error] of [['black',/too dark/],['white',/Glare or overexposure/],['gray',/lacks sharp detail/]] as const) {
    const data=await page.evaluate(color=>{const c=document.createElement('canvas');c.width=c.height=256;const g=c.getContext('2d')!;g.fillStyle=color;g.fillRect(0,0,256,256);return c.toDataURL().split(',')[1];},color);
    await page.getByLabel('Choose a photo').setInputFiles({name:'bad.png',mimeType:'image/png',buffer:Buffer.from(data,'base64')});
    await expect(page.getByRole('alert')).toHaveText(error);
    await expect(page.getByRole('button',{name:'Continue to observations'})).toHaveCount(0);
  }
});
