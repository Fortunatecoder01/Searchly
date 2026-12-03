// Capture the browser's install event even before the signed-in layout mounts.
let pendingPrompt = null;
const displayMode = window.matchMedia('(display-mode: standalone)');
let installed = displayMode.matches || navigator.standalone === true;
const subscribers = new Set();
let snapshot = {canPrompt: false, installed};

function publish() {
  snapshot = {canPrompt: Boolean(pendingPrompt), installed};
  subscribers.forEach((listener) => listener());
}

window.addEventListener('beforeinstallprompt', (event) => {
  event.preventDefault();
  pendingPrompt = event;
  publish();
});
window.addEventListener('appinstalled', () => {
  installed = true;
  pendingPrompt = null;
  publish();
});
displayMode.addEventListener('change', (event) => {
  installed = event.matches || navigator.standalone === true;
  publish();
});

export function subscribe(listener) {
  subscribers.add(listener);
  return () => subscribers.delete(listener);
}
export function getInstallState() { return snapshot; }

export async function installSearchly() {
  if (!pendingPrompt) return 'unavailable';
  const prompt = pendingPrompt;
  pendingPrompt = null;
  publish();
  try {
    await prompt.prompt();
    const choice = await prompt.userChoice;
    return choice.outcome;
  } catch {
    return 'unavailable';
  }
}

// Production preview or deployed build only. Keep the development server uncached.
if (import.meta.env.PROD && window.isSecureContext && 'serviceWorker' in navigator) {
  const register = () => navigator.serviceWorker.register('/sw.js', {scope: '/', updateViaCache: 'none'})
    .catch((error) => console.warn('Searchly offline support unavailable:', error.message));
  if (document.readyState === 'complete') register();
  else window.addEventListener('load', register, {once: true});
}
