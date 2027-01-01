const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const {resolve} = require('node:path');
const {createInterface} = require('node:readline');
const {createServer} = require('node:http');
const {randomUUID} = require('node:crypto');
const {setTimeout: wait} = require('node:timers/promises');
const puppeteer = require('puppeteer');

async function run() {
  const input = createInterface({input:process.stdin});
  const links = input[Symbol.asyncIterator]();
  const session = 'demo=' + randomUUID();
  let logins = 0;
  const app = createServer((req, res) => {
    if (req.url === '/login') {
      logins++;
      res.writeHead(302, {'Set-Cookie':session + '; HttpOnly; SameSite=Strict; Path=/',Location:'/notes'});
      return res.end();
    }
    if (req.headers.cookie !== session) {
      res.writeHead(401);
      return res.end();
    }
    res.setHeader('Content-Type','text/html');
    res.end('<h1>Signed in</h1><textarea id="notes"></textarea><textarea id="other"></textarea>');
  });
  await new Promise(done => app.listen(0,'127.0.0.1',done));
  const site = 'http://127.0.0.1:' + app.address().port;
  const browser = await puppeteer.launch({headless:false, enableExtensions:true, pipe:true,
    args:['--no-sandbox', '--load-extension=' + resolve('extension')]});
  const shortcut = key => execFileSync('xdotool',['key','--clearmodifiers','ctrl+shift+' + key]);
  try {
    const target = await browser.newPage();
    await target.goto(site + '/login');
    await target.waitForSelector('#notes');
    const human = await browser.newPage();
    await human.goto(site + '/notes');
    await human.waitForSelector('#notes');
    const setup = await browser.newPage();
    await setup.goto((await links.next()).value);
    await setup.bringToFront();
    shortcut('y');
    await setup.waitForFunction(() => document.querySelector('#status').textContent.includes('Paired'),{timeout:5000});
    console.log('Paired with existing session');
    await target.bringToFront();
    await target.click('#notes');
    shortcut('l');
    await target.waitForFunction(() => document.body.parentElement.innerText.includes('Switch tabs'),{timeout:5000});
    await human.bringToFront();
    await human.click('#notes');
    const sentence = 'The keyboard still belongs to me.';
    await human.evaluate(() => {
      document.addEventListener('mousemove', e => { window.pointerX = e.clientX; });
    });
    let x = 100;
    for (const char of sentence) {
      await human.mouse.move(++x, 140);
      assert(await human.evaluate(() => document.hasFocus() && document.activeElement.id === 'notes'));
      await human.keyboard.type(char);
      await wait(160);
    }
    assert.equal(await human.$eval('#notes', el => el.value), sentence);
    assert.equal(await human.evaluate(() => window.pointerX), x);
    await target.waitForFunction(() => document.querySelector('#notes').value === 'Revised draft',
      {polling:200,timeout:12000});
    assert.equal(await target.$eval('#other', el => el.value),'');
    await target.bringToFront();
    await wait(1200);
    assert.equal(await target.$eval('#notes', el => el.value),'Revised draft');
    for (const tab of [target,human]) {
      assert(await tab.evaluate(async () => (await fetch('/notes')).ok));
    }
    assert.equal(logins,1);
    console.log('One login, both tabs authenticated, exact typing, untouched sibling and correct final draft');
  } finally {
    input.close();
    await browser.close();
    app.close();
  }
}
run().catch(error => {console.error(error.name, error.stack.split('\n').slice(1,4)); process.exit(1);});
