import {useState} from "react";
import "../../styles/theme.css";
const key="searchly-appearance";
const media=window.matchMedia("(prefers-color-scheme: dark)");
function readTheme(){try{const v=localStorage.getItem(key);return ["light","dark","system"].includes(v)?v:"light";}catch{return "light";}}
function applyTheme(value){document.documentElement.dataset.searchlyTheme=value==="dark"||(value==="system"&&media.matches)?"dark":"light";}
applyTheme(readTheme());const changed=()=>applyTheme(readTheme());media.addEventListener("change",changed);if(import.meta.hot)import.meta.hot.dispose(()=>media.removeEventListener("change",changed));
export default function ThemeSettings(){const [theme,setTheme]=useState(readTheme);function update(value){setTheme(value);try{localStorage.setItem(key,value);}catch{}applyTheme(value);}
return <section className="sl-panel p-4 mb-5"><h3 className="font-semibold">Appearance</h3><p className="sl-muted text-sm mt-1">Choose how Searchly looks on this device.</p><div className="grid grid-cols-3 gap-2 mt-3">{[["light","Light","☀"],["dark","Dark","☾"],["system","System","◐"]].map(([value,label,symbol])=><button key={value} type="button" aria-pressed={theme===value} className={theme===value?"sl-primary":"sl-secondary"} onClick={()=>update(value)}><span className="block text-lg" aria-hidden="true">{symbol}</span>{label}</button>)}</div><p className="sl-muted text-xs mt-3">Your preference stays on this browser when you sign out.</p></section>;
}
