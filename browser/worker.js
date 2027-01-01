const pair = location.hash.slice(1);
const status = document.querySelector('[role=status]');
if (!/^[a-f0-9-]{36}$/.test(pair)) {
  status.textContent = 'Open this page from the typing test.';
} else {
  const bus = new BroadcastChannel('dibs-' + pair);
  const reply = document.querySelector('#reply');
  bus.onmessage = ({data}) => {
    if (data.type !== 'challenge') return;
    const {run, round} = data;
    let marker;
    try {
      marker = localStorage.getItem('dibs-' + run);
    } catch {
      marker = null;
    }
    const background = !document.hasFocus();
    if (background) reply.value = 'Round ' + round;
    bus.postMessage({type:'reply', run, round, marker, background,
      hidden:document.hidden, value:reply.value});
  };
  status.textContent = 'Connected to the local test channel';
  bus.postMessage({type:'ready'});
}
