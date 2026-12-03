import {lazy,Suspense,useEffect,useState} from "react";
import {Link} from "react-router-dom";
import {loadSavedResume} from "../../services/savedResume";
import {jsonRequest} from "../../services/careerExperience";
const ApplicationTools=lazy(()=>import("../agent/ApplicationTools"));
const InterviewFeedback=lazy(()=>import("../agent/InterviewFeedback"));

const levelLabel = {early:"Early career",possible:"0–2 years mentioned",unknown:"Experience unspecified",experienced:"Experienced",internship:"Internship"};
function safeUrl(value){try {const u=new URL(value);return ["https:","http:"].includes(u.protocol)?u.href:"";}catch{return "";}}
function readable(value){return typeof value==="string"?value:Array.isArray(value)?value.map(readable).filter(Boolean).join(", "):value==null?"":typeof value==="object"?(value.label||value.name||""):String(value);}
function preview(value){return String(value||"").replace(/<[^>]*>/g," ").replace(/\s+/g," ").trim();}
function Review({assessment}){
  if(!assessment)return null;
  return <div className="sl-subpanel p-3 mt-3 space-y-2 text-sm">
    <p><strong>AI assessment:</strong> {assessment.fit||"Review"}</p>
    <p>{assessment.reason}</p>
    {(assessment.qualifications||[]).map((q,i)=><div key={i} className="border-t pt-2">
      <p className="font-semibold">{q.requirement}</p><p>{q.importance||"Unclear"} · {String(q.status||"unknown").replaceAll("_"," ")}</p>
      {q.job_evidence&&<p className="sl-muted">Job: {q.job_evidence}</p>}
      {q.profile_evidence&&<p className="sl-muted">Résumé: {q.profile_evidence}</p>}
    </div>)}
    <p className="sl-muted text-xs">Verify eligibility and requirements with the employer.</p>
  </div>;
}
function JobCard({job,saved,busy,toggle,profile}){
  const [open,setOpen]=useState(false);
  const [assessment,setAssessment]=useState(job.assessment||null);
  const [reviewing,setReviewing]=useState(false);
  const [error,setError]=useState("");
  const url=safeUrl(job.url);
  const sourceUrl=safeUrl(job.source_url);
  async function review(){
    setReviewing(true);setError("");
    try {const p=profile||(await loadSavedResume())?.analysis;if(!p)throw new Error("Upload and analyze a résumé in the Search agent first.");
      const data=await jsonRequest("/api/career/assess","POST",{job,profile:p});setAssessment(data.assessment);
    }catch(e){setError(e.message);}finally{setReviewing(false);}
  }
  const desc=preview(job.description_preview||job.description);
  const skills=(Array.isArray(job.skills)?job.skills:[]).map(readable).filter(Boolean);
  const requirements=[
    ["Education",readable(job.education)],
    ["Required experience",job.required_experience_years==null?"":`${job.required_experience_years} years`],
    ["Preferred experience",job.preferred_experience_years==null?"":`${job.preferred_experience_years} years`],
    ["Experience classification",job.career_reason],
    ["Matched skills",readable(job.matched_skills)],
    ["Other skills mentioned",readable(job.other_skills_mentioned)],
  ].filter(([,v])=>v);
  return <article className="sl-panel sl-job p-4 sm:p-5">
    <div className="flex flex-wrap items-start justify-between gap-2"><div className="min-w-0 flex-1"><h3 className="text-lg font-bold break-words">{job.title}</h3><p className="mt-1">{job.company}</p><p className="sl-muted text-sm mt-1 break-words">{readable(job.location)||"Location not specified"}</p></div><span className="sl-chip">{job.source||"Job listing"}</span></div>
    <div className="flex flex-wrap gap-2 mt-3">{[job.industry,job.work_mode,job.job_type&&String(job.job_type).replaceAll("_"," "),levelLabel[job.career_level]||"Experience unspecified",job.career_path].filter(Boolean).map((label,i)=><span className="sl-chip" key={i}>{label}</span>)}</div>
    <p className="sl-salary font-semibold mt-3">{readable(job.salary)||"Salary not specified"}</p>
    {desc&&<p className="sl-muted text-sm mt-3 break-words">{desc.slice(0,340)}{desc.length>340?"…":""}</p>}
    {!!skills.length&&<div className="flex flex-wrap gap-1.5 mt-3">{skills.slice(0,10).map((s,i)=><span className="sl-skill" key={i}>{s}</span>)}</div>}
    {(requirements.length>0||job.all_locations?.length>0)&&<details className="sl-details mt-3"><summary>Job requirements and locations</summary><div className="text-sm space-y-2 mt-2">{requirements.map(([name,value])=><p key={name}><strong>{name}:</strong> {value}</p>)}{job.all_locations?.length>0&&<p><strong>Listed duty locations:</strong> {job.all_locations.join("; ")}</p>}</div></details>}
    {(job.eligibility_note||job.location_note)&&<p className="sl-muted text-xs mt-2">{[job.eligibility_note,job.location_note].filter(Boolean).join(" ")}</p>}
    <div className="flex flex-wrap gap-2 mt-4"><button className="sl-secondary" disabled={busy} onClick={()=>toggle(job)}>{saved?"Saved ✓":"Save job"}</button>{url&&<a className="sl-primary" href={url} target="_blank" rel="noopener noreferrer">View &amp; Apply</a>}<button className="sl-secondary" onClick={review} disabled={reviewing}>{reviewing?"Reviewing…":assessment?"Review again":"AI qualification review"}</button><button className="sl-secondary" onClick={()=>setOpen(v=>!v)} aria-expanded={open}>{open?"Close assistant":"Application Assistant"}</button></div>
    {error&&<p className="sl-error mt-2" role="alert">{error}</p>}
    <Review assessment={assessment}/>
    {open&&<div className="mt-4"><Suspense fallback={<p role="status" className="sl-muted">Loading application tools…</p>}><ApplicationTools key={job.id} job={job}/><InterviewFeedback job={job}/></Suspense></div>}
    <p className="sl-muted text-xs mt-3">Source: {sourceUrl?<a href={sourceUrl} className="sl-link" target="_blank" rel="noopener noreferrer">{job.source}</a>:job.source}</p>
  </article>;
}
export default function SharedJobList({jobs=[],profile,initial=20}){
  const [visible,setVisible]=useState(initial);
  const [saved,setSaved]=useState([]);
  const [busy,setBusy]=useState("");
  const [error,setError]=useState("");
  useEffect(()=>{setVisible(initial);},[jobs,initial]);
  useEffect(()=>{let active=true;jsonRequest("/live/saved_jobs").then(data=>{if(active)setSaved(data.map(j=>String(j.job_id||j.id)));}).catch(e=>{if(active)setError(e.message);});return()=>{active=false;};},[]);
  async function toggle(job){
    const id=String(job.id),exists=saved.includes(id);setBusy(id);setError("");
    try{await jsonRequest(exists?`/live/saved_jobs/${encodeURIComponent(id)}`:"/live/saved_jobs",exists?"DELETE":"POST",exists?undefined:{id:job.id,title:job.title,company:job.company,location:readable(job.location),url:job.url,salary:readable(job.salary)});setSaved(prev=>exists?prev.filter(x=>x!==id):[...new Set([...prev,id])]);}
    catch(e){setError(e.message);}finally{setBusy("");}
  }
  return <div className="space-y-3">
    {error&&<p role="alert" className="sl-error">{error}</p>}
    {!jobs.length&&<div className="sl-panel p-5"><p>No matching listings in this batch.</p><p className="sl-muted text-sm mt-1">Try another career path or adjust your filters. <Link className="sl-link" to="/search">Browse jobs</Link></p></div>}
    {jobs.slice(0,visible).map(job=><JobCard key={job.id} job={job} profile={profile} saved={saved.includes(String(job.id))} busy={busy===String(job.id)} toggle={toggle}/>)}
    {jobs.length>visible&&<div className="text-center"><button className="sl-secondary" onClick={()=>setVisible(v=>v+20)}>Load more · {Math.min(20,jobs.length-visible)} jobs</button><p className="sl-muted text-sm mt-2">Showing {Math.min(visible,jobs.length)} of {jobs.length}</p></div>}
  </div>;
}
