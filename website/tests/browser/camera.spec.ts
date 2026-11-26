import { test, expect } from '@playwright/test';
import { modelAvailable } from './check-fixture';

test('camera permission failure allows upload, and captured frames release the camera', async ({page}) => {
  await page.addInitScript(() => {
    let attempts = 0;
    Object.defineProperty(navigator.mediaDevices,'getUserMedia',{value:async()=>{
      if (!attempts++) throw new DOMException('Denied','NotAllowedError');
      const canvas=document.createElement('canvas'); canvas.width=400;canvas.height=300;
      const ctx=canvas.getContext('2d')!;
      function draw() {
        ctx.fillStyle='white';ctx.fillRect(0,0,400,300);
        ctx.fillStyle='#a78560';ctx.fillRect(30,30,340,240);
        ctx.fillStyle='black';
        for(let i=40;i<310;i+=5)ctx.fillRect(i,190,2,10);
        ctx.fillRect(190,145,13,12);
      }
      draw();
      const stream=canvas.captureStream(12);
      const timer=window.setInterval(()=>{draw();if(stream.getTracks().every(t=>t.readyState==='ended')){clearInterval(timer);document.body.dataset.camera='released';}},80);
      return stream;
    }});
  });
  await modelAvailable(page);
  await page.goto('/');
  await page.getByRole('button',{name:'Start a private check'}).first().click();
  await page.getByRole('button',{name:'Use camera'}).click();
  await expect(page.getByRole('alert')).toContainText('Camera unavailable');
  await page.getByRole('button',{name:'Close camera'}).click();
  await page.getByRole('button',{name:'Use camera'}).click();
  await page.getByRole('button',{name:'Take photo'}).click();
  await expect(page.getByRole('img',{name:'Photo selected for this check'})).toBeVisible();
  await expect(page.locator('body')).toHaveAttribute('data-camera','released');
  await page.getByRole('button',{name:'Retake photo'}).click();
  await expect(page.getByRole('img',{name:'Photo selected for this check'})).toHaveCount(0);
});
