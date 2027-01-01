const $ = selector => document.querySelector(selector);
const status = $('[role=status]');
const typing = $('#typing');
const pair = crypto.randomUUID();
const bus = new BroadcastChannel('dibs-' + pair);
$('#open').href = 'worker.html#' + pair;
let active;

function finish(reason) {
  if (!active) return;
  const trial = active;
  active = null;
  clearTimeout(trial.timer);
  try { localStorage.removeItem('dibs-' + trial.run); } catch {}
  typing.disabled = true;
  $('#start').disabled = false;
  $('#stop').disabled = true;
  status.textContent = reason + ' · ' + trial.verified + '/10 verified · ' +
    trial.hidden + ' hidden · ' + trial.overlaps + ' with recent typing';
}

function ask(trial) {
  if (active !== trial) return;
  if (!document.hasFocus() || document.activeElement !== typing) {
    return finish('Interrupted — typing field lost focus');
  }
  trial.pending = true;
  trial.sent = performance.now();
  bus.postMessage({type:'challenge', run:trial.run, round:trial.verified + 1});
  trial.timer = setTimeout(() => finish('Worker timed out — check the other tab'), 3000);
}

bus.onmessage = ({data}) => {
  const trial = active;
  if (data.type === 'ready' && !trial) {
    $('#start').disabled = false;
    status.textContent = 'Worker ready · Press Start';
    return;
  }
  if (!trial?.pending || data.type !== 'reply' || data.run !== trial.run ||
      data.round !== trial.verified + 1) return;
  if (performance.now() - trial.sent >= 3000) return finish('Worker timed out');
  if (data.marker !== trial.marker) return finish('Shared storage unavailable');
  if (!data.background || data.value !== 'Round ' + data.round) {
    return finish('Worker update failed');
  }
  clearTimeout(trial.timer);
  trial.pending = false;
  trial.verified++;
  if (data.hidden) trial.hidden++;
  if (performance.now() - trial.lastEdit <= 1000) trial.overlaps++;
  $('progress').value = trial.verified;
  status.textContent = trial.verified + '/10 verified · Shared storage confirmed';
  if (trial.verified === 10) {
    const exact = typing.value === $('#sample').textContent;
    finish(exact && trial.overlaps >= 2 ? 'Passed' : 'Inconclusive — check text and pace');
  } else {
    trial.timer = setTimeout(() => ask(trial), 1000);
  }
};

$('#start').onclick = () => {
  if (active) return;
  active = {run:crypto.randomUUID(), marker:crypto.randomUUID(), verified:0,
    overlaps:0, hidden:0, lastEdit:-Infinity};
  try {
    localStorage.setItem('dibs-' + active.run, active.marker);
  } catch {
    return finish('Local storage blocked');
  }
  $('#start').disabled = true;
  $('#stop').disabled = false;
  $('progress').value = 0;
  typing.disabled = false;
  typing.value = '';
  typing.focus();
  status.textContent = 'Type now · Esc stops the run';
  const trial = active;
  trial.timer = setTimeout(() => ask(trial), 1000);
};
typing.oninput = () => { if (active) active.lastEdit = performance.now(); };
typing.onblur = () => finish('Interrupted — typing field lost focus');
$('#stop').onmousedown = event => event.preventDefault();
$('#stop').onclick = () => finish('Stopped');
window.onkeydown = event => { if (event.key === 'Escape') finish('Stopped'); };
window.onpagehide = () => finish('Page closed');
