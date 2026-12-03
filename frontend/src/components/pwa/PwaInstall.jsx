import {useEffect, useRef, useState, useSyncExternalStore} from 'react';
import {getInstallState, installSearchly, subscribe} from '../../services/pwa';
import './pwa.css';

export default function PwaInstall() {
  const {canPrompt, installed} = useSyncExternalStore(subscribe, getInstallState);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const box = useRef(null);
  useEffect(() => {
    if (!open) return;
    function close(event) {
      if (event.key === 'Escape' || (event.type === 'pointerdown' && !box.current?.contains(event.target))) setOpen(false);
    }
    document.addEventListener('keydown', close);
    document.addEventListener('pointerdown', close);
    return () => {
      document.removeEventListener('keydown', close);
      document.removeEventListener('pointerdown', close);
    };
  }, [open]);
  if (installed) return null;
  async function handleInstall() {
    if (!canPrompt) { setOpen((value) => !value); return; }
    setBusy(true);
    try {
      const result = await installSearchly();
      if (result === 'unavailable') setOpen(true);
    } finally { setBusy(false); }
  }
  return <div className="pwa-control" ref={box}>
    <button type="button" className="pwa-button" onClick={handleInstall} disabled={busy} aria-expanded={open}>
      <svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/></svg>
      {busy ? 'Opening…' : 'Install app'}
    </button>
    {open && <section className="pwa-guide" aria-label="Install Searchly instructions">
      <div className="pwa-guide-heading"><strong>Install Searchly</strong><button type="button" onClick={()=>setOpen(false)} aria-label="Close installation instructions">×</button></div>
      <p><strong>Chrome / Edge:</strong> open the browser menu and choose Install Searchly, Install page as app, or a similar option.</p>
      <p><strong>iPhone / iPad:</strong> open Searchly in Safari, tap Share, then Add to Home Screen. Enable Open as Web App if shown.</p>
      <p><strong>Android:</strong> open Chrome's menu and choose Install app or Add to Home screen.</p>
      <p className="pwa-note">Installation availability depends on your browser. A secure HTTPS URL is required outside localhost.</p>
    </section>}
  </div>;
}
