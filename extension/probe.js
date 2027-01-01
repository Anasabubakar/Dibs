(() => {
  // This global belongs to the extension's isolated world in this document.
  if (globalThis.cancelDibs) {
    globalThis.cancelDibs('Cancelled');
    return;
  }

  const field = document.activeElement;
  const url = location.href;
  const notice = document.createElement('div');
  notice.setAttribute('role', 'status');
  notice.style.cssText = 'position:fixed;bottom:20px;right:20px;z-index:2147483647;' +
    'padding:14px 18px;background:#163c32;color:white;border-radius:10px;' +
    'font:16px/1.5 system-ui;pointer-events:none;max-width:320px';
  document.documentElement.append(notice);
  let timer, started = false, count = 0, expected = '';
  const events = new AbortController();
  const options = {signal: events.signal, capture: true};

  const agent = location.protocol === 'http:' && location.hostname === '127.0.0.1' &&
    location.pathname === '/agent.html';
  const key = location.hash.slice(1);
  const client = agent ? crypto.randomUUID() : null;
  let paired = false;
  let cutoff;
  async function request(op) {
    const response = await fetch('/' + op, {
      headers: {'X-Dibs-Key': key, 'X-Dibs-Client': client},
      credentials: 'omit', redirect: 'error', cache: 'no-store',
      keepalive: op === 'stop',
      signal: op === 'stop' ? undefined : events.signal
    });
    if (!response.ok) throw Error('Pad unavailable');
    return response.json();
  }

  function finish(message) {
    if (events.signal.aborted) return;
    clearTimeout(cutoff);
    if (paired) request('stop').catch(() => {});
    clearTimeout(timer);
    events.abort();
    delete globalThis.cancelDibs;
    notice.textContent = 'Dibs · ' + message;
    setTimeout(() => notice.remove(), 4000);
  }

  function eligible() {
    return field instanceof HTMLTextAreaElement && field.isConnected &&
      !field.matches(':disabled') && !field.readOnly && !field.form &&
      field.value === expected && location.href === url &&
      (field.maxLength < 0 || field.maxLength >= 100) &&
      !field.closest('[hidden], [inert]') && field.getClientRects().length > 0;
  }
  if (document.hidden || !eligible()) {
    return finish('Select an empty, editable text area outside a form.');
  }
  if (agent && (!/^[A-Za-z0-9_-]{43}$/.test(key) || field.id !== 'pad')) {
    return finish('Ask your agent for a fresh Dibs pad.');
  }
  globalThis.cancelDibs = finish;
  notice.textContent = 'Dibs · Switch tabs within 20 seconds. Return to stop.';
  timer = setTimeout(() => finish('Selection expired'), 20000);
  const expires = Date.now() + (agent ? 120000 : 45000);

  async function poll() {
    try {
      if (document.hidden === false || document.hasFocus() || !eligible()) {
        return finish('Stopped · tab or field changed');
      }
      paired = true;
      const reply = await request('poll');
      if (events.signal.aborted) return;
      if (!document.hidden || document.hasFocus() || !eligible() || Date.now() >= expires) {
        return finish('Stopped · selection changed or expired');
      }
      if (reply.state === 'armed') {
        timer = setTimeout(poll, 750);
        return;
      }
      if (typeof reply.text !== 'string' || !reply.text || reply.text.length > 4000) {
        return finish('Invalid draft');
      }
      expected = reply.text;
      field.value = expected;
      field.dispatchEvent(new Event('input', {bubbles: true}));
      if (events.signal.aborted || !eligible()) return finish('Draft changed');
      await request('ack');
      paired = false;
      finish('Draft delivered');
    } catch {
      finish('Pad unavailable · request a fresh link');
    }
  }

  function step() {
    if (!document.hidden || document.hasFocus() || !eligible() || Date.now() > expires) {
      return finish('Stopped · tab or field changed');
    }
    count++;
    expected += 'Dibs ' + count + '\n';
    field.value = expected;
    field.dispatchEvent(new Event('input', {bubbles: true}));
    if (events.signal.aborted) return;
    if (!eligible()) return finish('Stopped · page changed the field');
    if (count === 10) return finish('10/10 background updates');
    timer = setTimeout(step, 1000);
  }

  document.addEventListener('visibilitychange', () => {
    if (!document.hidden || started) return finish('Stopped after ' + count + ' updates');
    started = true;
    clearTimeout(timer);
    if (agent) {
      cutoff = setTimeout(() => finish('Pad expired'), expires - Date.now());
      poll();
    } else {
      timer = setTimeout(step, 1000);
    }
  }, options);
  window.addEventListener('pagehide', () => finish('Page closed'), options);
  window.addEventListener('keydown', event => {
    if (event.key === 'Escape') finish('Cancelled');
  }, options);
  document.addEventListener('focusin', event => {
    if (event.target !== field) finish('Selection changed');
  }, options);
})();
