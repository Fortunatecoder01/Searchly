import {useEffect,useState} from "react";
import {Link} from "react-router-dom";
import {loadSavedResume} from "../../services/savedResume";
import {readJson,requestCareer as discover,getCareerPreferences,defaultPreferences,searchParamsFor} from "../../services/careerExperience";
import SharedJobList from "../jobs/SharedJobList";
export {readJson};
export function requestCareer(payload,signal){return discover({...payload,limit:payload.limit||100},signal);}
export function useSavedCareerResume(){
  const [entry,setEntry]=useState(null),[loading,setLoading]=useState(true),[error,setError]=useState("");
  useEffect(()=>{let active=true;let revision=0;async function load(){const id=++revision;setLoading(true);setError("");try{const next=await loadSavedResume();if(active&&id===revision)setEntry(next);}catch(e){if(active&&id===revision){setEntry(null);setError(e.message);}}finally{if(active&&id===revision)setLoading(false);}}
    load();window.addEventListener("searchly:resume-changed",load);return()=>{active=false;window.removeEventListener("searchly:resume-changed",load);};},[]);
  return {entry,loading,error};
}
export function useCareerPreferences(){
  const [preferences,setPreferences]=useState(defaultPreferences),[loading,setLoading]=useState(true),[error,setError]=useState("");
  useEffect(()=>{let active=true;let revision=0;async function load(){const id=++revision;setLoading(true);setError("");try{const p=await getCareerPreferences();if(active&&id===revision)setPreferences(p);}catch(e){if(active&&id===revision)setError(e.message);}finally{if(active&&id===revision)setLoading(false);}}load();window.addEventListener("searchly:preferences-changed",load);return()=>{active=false;window.removeEventListener("searchly:preferences-changed",load);};},[]);
  return {preferences,loading,error};
}
export function CareerJobList({jobs,profile}){return <SharedJobList jobs={jobs} profile={profile}/>;}
export function CareerPlan({plan}){
  if(!plan)return null;
  const labels=[plan.location||"Nationwide",plan.miles?`${plan.miles} miles`:"Any distance",plan.salary_min?`$${Number(plan.salary_min).toLocaleString()} minimum`:"Any salary",({graduate:"Early career",internship:"Internships",experienced:"Experienced",all:"All experience"})[plan.career_level],plan.work_mode==="all"?"Any arrangement":plan.work_mode,plan.job_type==="all"?"Any employment type":plan.job_type?.replaceAll("_"," "),plan.days?`Past ${plan.days} days`:"Any posting date",plan.include_remote?"Include nationwide remote":null].filter(Boolean);
  return <section className="sl-panel p-4 sm:p-6 space-y-4"><h3 className="text-xl font-bold">Recommended career paths</h3><div className="grid gap-3 sm:grid-cols-2">{(plan.paths||[]).map((p,i)=><article key={`${p.title}-${i}`} className="sl-subpanel p-4 flex flex-col gap-2"><h4 className="font-bold">{p.title}</h4><p className="sl-muted text-sm">{p.reason}</p>{p.related_titles?.length>0&&<p className="sl-muted text-xs">Related: {p.related_titles.join(" · ")}</p>}<Link className="sl-link mt-auto" to={`/search?${searchParamsFor(p.title,plan)}`}>Explore this career →</Link></article>)}</div><h4 className="font-semibold">Search preferences</h4><div className="flex flex-wrap gap-2">{labels.map((l,i)=><span className="sl-chip" key={i}>{l}</span>)}</div></section>;
}
export function CareerLoading(){return <div aria-busy="true" role="status" className="space-y-3"><p className="sl-muted text-sm">Finding relevant opportunities across job providers…</p>{[0,1,2].map(i=><div className="sl-panel p-5 space-y-3" key={i}><div className="sl-skeleton h-5 w-2/3"/><div className="sl-skeleton h-4 w-1/2"/><div className="sl-skeleton h-4 w-full"/></div>)}</div>;}
export function ResultNotes({result}){if(!result)return null;return <div className="space-y-2 sl-muted text-sm" aria-live="polite">{result.cached&&<p>{result.stale?"Showing last successful recommendations. Verify that jobs are still available.":"Showing saved recommendations from this account."} {result.generated_at&&`Updated ${new Date(result.generated_at).toLocaleString()}.`}</p>}{(result.warnings||[]).map((w,i)=><p key={i}>{w}</p>)}</div>;}
export default function CareerAgent(){
  const {entry,loading:resumeLoading,error:resumeError}=useSavedCareerResume();const {preferences,loading:prefsLoading,error:prefsError}=useCareerPreferences();
  const [useResume,setUseResume]=useState(true),[message,setMessage]=useState(""),[result,setResult]=useState(null),[history,setHistory]=useState([]),[busy,setBusy]=useState(false),[error,setError]=useState("");
  async function submit(e){e.preventDefault();const text=message.trim();if(!text&&!(useResume&&entry?.analysis)){setError("Describe the jobs you want or upload and analyze a résumé.");return;}setBusy(true);setError("");try{const data=await requestCareer({message:text,profile:useResume?entry?.analysis||{}:{},preferences,previous_plan:result?.plan||null,limit:100,refresh:true});setResult(data);setHistory(prev=>[...prev,text||"Find careers based on my résumé"]);setMessage("");}catch(e){setError(e.message);}finally{setBusy(false);}}
  return <section className="space-y-5"><div className="sl-panel p-4 sm:p-6"><span className="sl-kicker">Career discovery</span><h2 className="text-2xl font-bold mt-2">Find your next opportunity</h2><p className="sl-muted mt-2">Ask for roles, industries, a location or a salary. Searchly uses your saved profile and preferences to discover related career paths.</p>
    <form onSubmit={submit} className="space-y-4 mt-4"><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={useResume} onChange={e=>setUseResume(e.target.checked)} disabled={busy||resumeLoading}/>Use my saved résumé {entry?.filename?`(${entry.filename})`:"(none saved)"}</label>
    <textarea className="sl-input w-full" rows={4} value={message} onChange={e=>setMessage(e.target.value)} maxLength={2000} placeholder="e.g. Entry-level criminal justice jobs near Baltimore, within 50 miles, with a salary of at least $45,000"/>
    <div className="flex flex-wrap gap-2"><button className="sl-primary" disabled={busy||resumeLoading||prefsLoading}>{busy?"Finding opportunities…":result?"Refine recommendations":"Find my career paths"}</button><button type="button" className="sl-secondary" disabled={busy} onClick={()=>{setResult(null);setHistory([]);setMessage("");setError("");}}>New search</button></div></form>
    {(resumeError||prefsError||error)&&<p role="alert" className="sl-error mt-3">{error||resumeError||prefsError}</p>}
    {history.length>0&&<details className="sl-details mt-4"><summary>Search conversation</summary><ul className="list-disc pl-5 text-sm mt-2">{history.map((t,i)=><li key={i}>{t}</li>)}</ul></details>}
    </div>{busy&&<CareerLoading/>}{result&&<><ResultNotes result={result}/><CareerPlan plan={result.plan}/><h3 className="text-xl font-bold">Recommended jobs ({result.results?.length||0})</h3><p className="sl-muted text-sm">Review qualifications only when you select a job. Unknown experience is labeled separately.</p><CareerJobList jobs={result.results||[]} profile={useResume?entry?.analysis:null}/></>}</section>;
}
