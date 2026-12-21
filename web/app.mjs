import { setupAlphabet } from './alphabet.mjs';
import { installGlyphs } from './drawing.mjs';
import { setupReader } from './reader.mjs';
import { setupWriter } from './writing.mjs';

const get = id => document.getElementById(id);
const startup = get('startup');
let runtimeError;
const worker = new Worker(new URL('./python.mjs', import.meta.url), { type: 'module' });
const requests = new Map();
let serial = 0;

worker.addEventListener('message', ({ data: { id, result, error } }) => {
  const pending = requests.get(id);
  requests.delete(id);
  if (!pending) return;
  if (error) pending.reject(new Error(error));
  else pending.resolve(result);
});
worker.addEventListener('error', () => {
  runtimeError = new Error('Y Code could not load. Reload the page to try again.');
  for (const { reject } of requests.values()) reject(runtimeError);
  requests.clear();
});

function request(action, data = {}) {
  if (runtimeError) return Promise.reject(runtimeError);
  return new Promise((resolve, reject) => {
    const id = ++serial;
    requests.set(id, { resolve, reject });
    worker.postMessage({ id, request: { action, ...data } });
  });
}

function setupInstall() {
  const dialog = get('install-dialog');
  const install = get('install-app');
  const status = get('offline-status');
  let prompt;
  get('install-open').addEventListener('click', () => dialog.showModal());
  window.addEventListener('beforeinstallprompt', event => {
    event.preventDefault();
    prompt = event;
    install.hidden = false;
  });
  install.addEventListener('click', async () => {
    if (!prompt) return;
    const current = prompt;
    prompt = null;
    install.hidden = true;
    await current.prompt();
  });
  window.addEventListener('appinstalled', () => {
    prompt = null;
    install.hidden = true;
  });

  if ('serviceWorker' in navigator) {
    status.textContent = 'Preparing offline access…';
    window.addEventListener('load', async () => {
      try {
        const registration = await navigator.serviceWorker.register('./service-worker.js');
        const ready = () => { status.textContent = 'Ready to use offline.'; };
        const failed = () => { status.textContent = 'Offline setup failed. Reload while online to try again.'; };
        if (registration.active) ready();
        const track = () => {
          const installing = registration.installing;
          if (!installing) return;
          installing.addEventListener('statechange', () => {
            if (installing.state === 'activated') ready();
            if (!registration.active && installing.state === 'redundant') failed();
          });
        };
        registration.addEventListener('updatefound', track);
        track();
        const active = await navigator.serviceWorker.ready;
        if (active.active) ready();
      } catch {
        status.textContent = 'Offline access needs HTTPS or a local launch.';
      }
    }, { once: true });
  }
}

if (get('install-open')) setupInstall();

try {
  const alphabet = await request('alphabet');
  installGlyphs(alphabet);
  startup.hidden = true;
  if (document.body.classList.contains('embed')) {
    setupWriter(alphabet, request);
  } else {
    setupAlphabet(alphabet);
    const tabs = ['write', 'alphabet', 'read'];
    const reader = setupReader(alphabet, request, () => writer.current());
    const writer = setupWriter(alphabet, request, sheet => {
      if (location.hash === '#read' && !reader.hasSheet() && sheet.cells.length) reader.fromWriter();
    });

    function showView() {
      const selected = tabs.includes(location.hash.slice(1)) ? location.hash.slice(1) : 'write';
      for (const tab of tabs) {
        get(tab).hidden = tab !== selected;
        const link = document.querySelector(`nav a[href="#${tab}"]`);
        if (tab === selected) link.setAttribute('aria-current', 'page');
        else link.removeAttribute('aria-current');
      }
      if (selected === 'read' && !reader.hasSheet() && writer.current()?.cells.length) reader.fromWriter();
    }

    get('read-written').addEventListener('click', () => {
      location.hash = 'read';
      reader.fromWriter();
    });
    window.addEventListener('hashchange', showView);
    showView();
  }
} catch (error) {
  startup.textContent = error.message;
  startup.classList.add('error');
}
