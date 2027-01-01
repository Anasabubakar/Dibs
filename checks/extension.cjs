const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const {readFileSync} = require('node:fs');
const {createServer} = require('node:http');
const {resolve} = require('node:path');
const {setTimeout: wait} = require('node:timers/promises');
const puppeteer = require('puppeteer');

async function check(browser, url) {
  console.log('Chrome launched');
  const user = await browser.newPage();
  const target = await browser.newPage();
  for (const page of [user, target]) await page.goto(url);
  const value = page => page.$eval('#pad', el => el.value);
  async function arm(message = 'Switch tabs') {
    console.log('Checking shortcut', message);
    await target.bringToFront();
    await target.click('#pad');
    execFileSync('xdotool', ['key', '--clearmodifiers', 'ctrl+shift+y']);
    await target.waitForFunction(text => [...document.querySelectorAll('[role=status]')]
      .some(el => el.textContent.includes(text)), {timeout: 5000}, message);
  }
  await arm();
  await user.bringToFront();
  await user.click('#pad');
  const text = 'I still have the keyboard.';
  for (const char of text) {
    assert(await user.evaluate(() => document.hasFocus() && document.activeElement.id === 'pad'));
    await user.keyboard.type(char);
    await wait(220);
  }
  assert.equal(await value(user), text);
  assert.match(await value(target), /^Dibs 1\n/);
  await target.waitForFunction(() => document.querySelector('#pad').value.endsWith('Dibs 10\n'),
    {polling: 250, timeout: 25000});
  assert.equal(await value(target), Array.from({length:10}, (_, i) => 'Dibs ' + (i+1) + '\n').join(''));
  console.log('Ten background writes and exact foreground text verified');
  await arm('Select an empty');
  await target.goto(url + '?retry');
  await arm();
  await user.bringToFront();
  await target.waitForFunction(() => document.querySelector('#pad').value.length > 0,
    {polling: 100, timeout: 5000});
  await target.bringToFront();
  const partial = await value(target);
  await user.bringToFront();
  await wait(2300);
  assert.equal(await value(target), partial);
  await target.goto(url + '?third');
  await arm();
  await user.bringToFront();
  await target.goto(url + '?replacement');
  await wait(2300);
  assert.equal(await value(target), '');
  console.log('Nonempty field rejection, early return and navigation verified');
}

const server = createServer((req, res) => {
  const css = req.url === '/style.css';
  res.setHeader('Content-Type', css ? 'text/css' : 'text/html');
  res.end(readFileSync(css ? 'browser/style.css' : 'browser/scratch.html'));
});
server.listen(0, '127.0.0.1', async () => {
  const timeout = setTimeout(() => { console.error('Browser test exceeded 65s'); process.exit(1); }, 65000);
  let browser;
  try {
    browser = await puppeteer.launch({headless:false, enableExtensions:true, pipe:true, protocolTimeout:15000,
      args:['--no-sandbox', '--load-extension=' + resolve('extension')]});
    await check(browser, 'http://127.0.0.1:' + server.address().port + '/');
  } catch (error) {
    console.error(error);
    process.exitCode = 1;
  } finally {
    await browser?.close();
    server.close();
    clearTimeout(timeout);
  }
});
