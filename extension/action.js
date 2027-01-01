// Two explicit user gestures grant activeTab independently. Keep no persistent access.
let relay, target;
function reset() {
  const previous = [relay, target];
  relay = target = null;
  for (const port of previous) port?.disconnect();
}

chrome.runtime.onConnect.addListener(port => {
  const sender = port.sender;
  if (!sender.tab || sender.frameId !== 0) return port.disconnect();
  const url = new URL(sender.url);
  if (port.name === 'relay' && url.origin.startsWith('http://127.0.0.1:') &&
      url.pathname === '/connect.html') {
    reset();
    relay = port;
    port.onMessage.addListener(data => {
      if (relay === port && target) target.postMessage(data);
    });
    port.postMessage('paired');
  } else if (port.name === 'target' && relay && !target &&
             sender.tab.id !== relay.sender.tab.id) {
    target = port;
    port.onMessage.addListener(op => {
      if (target === port && relay && ['poll', 'ack'].includes(op)) relay.postMessage(op);
    });
    port.postMessage('selected');
  } else {
    return port.disconnect();
  }
  port.onDisconnect.addListener(() => {
    if (relay === port || target === port) reset();
  });
});

async function inject(tabId, file) {
  try {
    await chrome.scripting.executeScript({target:{tabId}, files:[file]});
  } catch {
    await chrome.action.setBadgeText({tabId, text:'N/A'}).catch(() => {});
  }
}

chrome.action.onClicked.addListener(tab => {
  const url = new URL(tab.url || 'about:blank');
  const setup = url.origin.startsWith('http://127.0.0.1:') && url.pathname === '/connect.html';
  return inject(tab.id, setup ? 'relay.js' : 'probe.js');
});
chrome.commands.onCommand.addListener((command, tab) => {
  if (command === 'select-target' && tab?.id) return inject(tab.id, 'target.js');
});
