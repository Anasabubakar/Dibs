(() => {
  if (globalThis.cancelDibs) return globalThis.cancelDibs('Cancelled');
  const field = document.activeElement;
  const url = location.href;
  const notice = document.createElement('div');
  notice.style.cssText = 'position:fixed;bottom:16px;right:16px;padding:12px;background:#163c32;color:white;z-index:2147483647;pointer-events:none;font:16px system-ui';
  notice.setAttribute('role','status');
  document.documentElement.append(notice);
  let expected = '', count = 0, port, timer, started = false;
  const events = new AbortController();
  const options = {capture:true, signal:events.signal};
  const timeout = setTimeout(() => stop('Expired'), 120000);
  function stop(reason) {
    if (events.signal.aborted) return;
    events.abort();
    clearTimeout(timer);
    clearTimeout(timeout);
    delete globalThis.cancelDibs;
    port?.disconnect();
    notice.textContent = 'Dibs · ' + reason;
    setTimeout(() => notice.remove(), 4000);
  }
  function valid() {
    return location.href === url && field instanceof HTMLTextAreaElement &&
      field.isConnected && !field.form && !field.matches(':disabled') &&
      !field.readOnly && !field.closest('[hidden],[inert]') &&
      field.getClientRects().length && field.value === expected;
  }
  if (document.hidden || !valid()) return stop('Select a blank standalone text area');
  globalThis.cancelDibs = stop;
  port = chrome.runtime.connect({name:'target'});
  port.onDisconnect.addListener(() => stop('Disconnected · pair again'));
  const safe = () => !events.signal.aborted && document.hidden && !document.hasFocus() && valid();
  function poll() {
    if (!safe()) return stop('Selection changed');
    port.postMessage('poll');
  }
  port.onMessage.addListener(data => {
    if (data === 'selected') {
      notice.textContent = 'Dibs · Switch tabs to start. Return to stop.';
      document.addEventListener('visibilitychange', () => {
        if (started || !document.hidden) return stop('Stopped after ' + count + ' edits');
        started = true;
        poll();
      }, options);
      return;
    }
    if (!safe()) return stop('Control returned to you');
    if (data.state === 'armed') {
      timer = setTimeout(poll, 750);
      return;
    }
    if (data.state === 'delivered') return stop('Finished');
    if (data.number !== count + 1 || count >= 10 || typeof data.text !== 'string' ||
        !['append','replace'].includes(data.operation)) return stop('Unexpected edit');
    const next = data.operation === 'append' ? expected + data.text : data.text;
    if (next.length > 40000 || (field.maxLength >= 0 && next.length > field.maxLength)) {
      return stop('Draft too long');
    }
    expected = next;
    field.value = next;
    field.dispatchEvent(new Event('input', {bubbles:true}));
    if (!safe()) return stop('Page changed the draft');
    count++;
    port.postMessage('ack');
  });
  window.addEventListener('pagehide', () => stop('Page closed'), options);
  window.addEventListener('keydown', e => { if (e.key === 'Escape') stop('Cancelled'); }, options);
  document.addEventListener('focusin', e => { if (e.target !== field) stop('Selection changed'); }, options);
})();
