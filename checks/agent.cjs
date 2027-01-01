const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const {resolve} = require('node:path');
const {createInterface} = require('node:readline');
const {setTimeout: wait} = require('node:timers/promises');
const puppeteer = require('puppeteer');

async function run() {
  const browser = await puppeteer.launch({
    headless:false, enableExtensions:true, pipe:true, protocolTimeout:15000,
    args:['--no-sandbox', '--load-extension=' + resolve('extension')]
  });
  const links = createInterface({input: process.stdin});
  const pending = links[Symbol.asyncIterator]();
  try {
    const user = await browser.newPage();
    await user.setContent('<textarea></textarea>');
    const pad = await browser.newPage();
    let first = true;
    for await (const link of pending) {
      console.log('Opening local pad');
      await pad.goto(link);
      await pad.bringToFront();
      await pad.click('#pad');
      execFileSync('xdotool', ['key', '--clearmodifiers', 'ctrl+shift+y']);
      await pad.waitForFunction(() => document.querySelector('[role=status]')?.textContent.includes('Switch tabs'));
      console.log('Switching to foreground typing tab');
      await user.bringToFront();
      await user.click('textarea');
      if (first) {
        first = false;
        const sentence = 'My keyboard stays here';
        for (const char of sentence) {
          assert(await user.evaluate(() => document.hasFocus() && document.activeElement.tagName === 'TEXTAREA'));
          await user.keyboard.type(char);
          await wait(150);
        }
        await pad.waitForFunction(() => document.querySelector('#pad').value.length > 0, {polling:200});
        assert.equal(await pad.$eval('#pad', el => el.value), 'One tab for me. One for Dibs.\nDraft #4');
        assert.equal(await user.$eval('textarea', el => el.value), sentence);
        console.log('Exact draft and foreground text verified');
      } else {
        await wait(1800);
        await pad.bringToFront();
        await wait(800);
        assert.equal(await pad.$eval('#pad', el => el.value), '');
        console.log('Reclaimed pad stayed empty');
        break;
      }
    }
  } finally {
    links.close();
    await browser.close();
  }
}
run().catch(error => {console.error(error.name); process.exit(1);});
