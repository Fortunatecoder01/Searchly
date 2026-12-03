import {useState} from "react";
import {jsonRequest} from "../../services/careerExperience";

export default function InterviewFeedback({job}) {
  const [question,setQuestion]=useState("Tell me about a time you used your skills to solve a problem.");
  const [answer,setAnswer]=useState("");
  const [feedback,setFeedback]=useState(null);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  async function submit(e){
    e.preventDefault(); setBusy(true); setError(""); setFeedback(null);
    try {setFeedback(await jsonRequest("/api/career/interview-feedback","POST",{title:job.title,question,answer}));}
    catch(e){setError(e.message);} finally{setBusy(false);}
  }
  return <section className="sl-panel mt-4 p-4">
    <h4 className="font-semibold">Practice an interview answer</h4>
    <p className="sl-muted text-sm mt-1">Enter an interview question or copy one from the assistant above. Feedback is coaching, not an employer's assessment.</p>
    <form onSubmit={submit} className="mt-3 space-y-3">
      <label className="block text-sm">Question<input className="sl-input mt-1 w-full" value={question} onChange={e=>setQuestion(e.target.value)} minLength={5} maxLength={700} required /></label>
      <label className="block text-sm">Your answer<textarea className="sl-input mt-1 w-full" rows={5} value={answer} onChange={e=>setAnswer(e.target.value)} minLength={10} maxLength={5000} required /></label>
      <button className="sl-primary" disabled={busy}>{busy?"Reviewing answer…":"Get AI feedback"}</button>
    </form>
    {error&&<p role="alert" className="sl-error mt-3">{error}</p>}
    {feedback&&<div className="space-y-3 mt-4" aria-live="polite">
      {[["Strengths",feedback.strengths],["Improvements",feedback.improvements]].map(([name,items])=><div key={name}><h5 className="font-semibold">{name}</h5><ul className="list-disc pl-5 text-sm">{(items||[]).map((item,i)=><li key={i}>{item}</li>)}</ul></div>)}
      <p className="text-sm"><strong>Suggested structure:</strong> {feedback.suggested_structure}</p>
      <p className="text-sm"><strong>Follow-up question:</strong> {feedback.follow_up}</p>
    </div>}
  </section>;
}
