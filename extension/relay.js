(() => {
  const key = location.hash.slice(1);
  if (!/^[A-Za-z0-9_-]{43}$/.test(key)) return;
  const status = document.querySelector('#status');
  const client = crypto.randomUUID();
  const channel = chrome.runtime.connect({name:'relay'});
  const request = op => fetch('/' + op, {
    headers:{'X-Dibs-Key':key, 'X-Dibs-Client':client},
    credentials:'omit', redirect:'error', cache:'no-store', keepalive:true
  });
  let active = true;
  function close() {
    if (!active) return;
    active = false;
    clearTimeout(timeout);
    channel.disconnect();
    request('stop').catch(() => {});
    status.textContent = 'Disconnected. Get a fresh link to start again.';
  }
  const timeout = setTimeout(close, 120000);
  window.addEventListener('pagehide', close, {once:true});
  channel.onDisconnect.addListener(close);
  channel.onMessage.addListener(async op => {
    if (op === 'paired') {
      status.textContent = 'Paired · Select your target tab now';
      return;
    }
    if (!active || !['poll','ack'].includes(op)) return;
    try {
      const response = await request(op);
      if (!response.ok) return close();
      const data = await response.json();
      if (active) channel.postMessage(data);
    } catch {
      close();
    }
  });
})();
