
import { useEffect, useState } from "react";
import ResumeBuilder from "./ResumeBuilder";

import {
  loadSavedResume,
  removeSavedResume,
  saveSavedResume
} from "../../services/savedResume";


const tabs = [
  { id: "extract", label: "Analyze Resume" },
  { id: "optimize", label: "Optimize Resume" },
  { id: "build", label: "Build Resume" }
];

const panelStyle =
  "rounded-xl border border-gray-200 p-5";

const buttonStyle =
  "rounded-lg bg-blue-600 px-5 py-3 text-white disabled:opacity-50";

const borderButton =
  "rounded-lg border border-gray-300 px-4 py-2 text-sm disabled:opacity-50";


function EvidenceSection({ title, items }) {

  return (
    <section className={panelStyle}>

      <h3 className="text-lg font-bold">
        {title}
      </h3>

      {!items?.length ? (

        <p className="mt-3 text-sm text-gray-500">
          Nothing identified in the resume.
        </p>

      ) : (

        <div className="mt-4 space-y-3">

          {items.map((item, index) => (

            <div
              key={index}
              className="rounded-lg bg-gray-50 p-4"
            >

              <p className="font-semibold">
                {item.name || item.label}
              </p>

              {item.school && (

                <p className="mt-1 text-sm text-gray-600">
                  {item.school}
                </p>

              )}

              {item.degree && (

                <p className="mt-1 text-sm text-gray-600">
                  Degree: {item.degree}
                </p>

              )}

              {item.major && (

                <p className="mt-1 text-sm text-gray-600">
                  Major: {item.major}
                </p>

              )}

              {item.graduation_date && (

                <p className="mt-1 text-sm text-gray-600">
                  Graduation: {item.graduation_date}
                </p>

              )}

              {item.role && (

                <p className="mt-1 text-sm text-gray-600">
                  Role: {item.role}
                </p>

              )}

              {item.company && (

                <p className="mt-1 text-sm text-gray-600">
                  Employer: {item.company}
                </p>

              )}

              {item.dates && (

                <p className="mt-1 text-sm text-gray-600">
                  Dates: {item.dates}
                </p>

              )}

              {item.evidence && (

                <details className="mt-3">

                  <summary className="cursor-pointer text-sm text-blue-700">
                    View Resume Evidence
                  </summary>

                  <p className="mt-2 whitespace-pre-wrap text-sm text-gray-600">
                    {item.evidence}
                  </p>

                </details>

              )}

            </div>

          ))}

        </div>

      )}

    </section>
  );
}


function SkillSection({ title, items }) {

  return (
    <section className={panelStyle}>

      <h3 className="text-lg font-bold">
        {title}
      </h3>

      {!items?.length ? (

        <p className="mt-3 text-sm text-gray-500">
          No skills identified in this category.
        </p>

      ) : (

        <div className="mt-4 grid gap-3 sm:grid-cols-2">

          {items.map((skill, index) => (

            <details
              key={index}
              className="rounded-lg bg-gray-50 p-3"
            >

              <summary className="cursor-pointer text-sm font-medium">
                {skill.name}
              </summary>

              <p className="mt-2 text-sm text-gray-600">
                {skill.evidence}
              </p>

            </details>

          ))}

        </div>

      )}

    </section>
  );
}


function TextList({ title, items }) {

  if (!items?.length) return null;

  return (
    <section className={panelStyle}>

      <h3 className="text-lg font-bold">
        {title}
      </h3>

      <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-gray-700">

        {items.map((item, index) => (

          <li key={index}>
            {item}
          </li>

        ))}

      </ul>

    </section>
  );
}


function ResumeProfile({ result }) {

  return (
    <div className="mt-6 space-y-5">

      <section className="rounded-xl bg-blue-50 p-5">

        <p className="text-sm font-semibold text-blue-700">
          Resume Analysis
        </p>

        <h3 className="mt-2 text-xl font-bold">
          {result.filename}
        </h3>

        <p className="mt-3 text-sm leading-relaxed text-gray-700">
          {result.profile_summary}
        </p>

        <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">

          {[
            ["Skills", result.skills?.length || 0],
            ["Education", result.education?.length || 0],
            ["Experience", result.employment?.length || 0],
            ["Certifications", result.certifications?.length || 0]

          ].map(([label, count]) => (

            <div
              key={label}
              className="rounded-lg bg-white p-3"
            >

              <p className="text-2xl font-bold">
                {count}
              </p>

              <p className="text-xs text-gray-500">
                {label}
              </p>

            </div>

          ))}

        </div>

      </section>


      {result.profile_version !== 2 && (

        <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
          This is a previously saved analysis.
          Analyze your resume again to generate the complete career profile.
        </p>

      )}


      <EvidenceSection
        title="Education"
        items={result.education}
      />

      <EvidenceSection
        title="Employment History"
        items={result.employment}
      />

      <SkillSection
        title="Professional and Technical Skills"
        items={result.technical_skills}
      />

      <SkillSection
        title="Transferable Skills"
        items={result.transferable_skills}
      />

      <EvidenceSection
        title="Certifications and Licenses"
        items={result.certifications}
      />

      <EvidenceSection
        title="Projects and Research"
        items={result.projects}
      />

      <EvidenceSection
        title="Achievements"
        items={result.achievements}
      />

      <TextList
        title="Resume Strengths"
        items={result.strengths}
      />

    </div>
  );
}


function ResumeSuggestions({ result }) {

  return (
    <div className="mt-5 space-y-5">

      {result.job_fit_summary && (

        <section className={panelStyle}>

          <h3 className="text-lg font-bold">
            Resume Assessment
          </h3>

          <p className="mt-3 text-sm text-gray-700">
            {result.job_fit_summary}
          </p>

        </section>

      )}


      <TextList
        title="Matching Job Requirements"
        items={result.matching_requirements}
      />

      <TextList
        title="Qualifications to Review"
        items={result.qualifications_to_review}
      />


      <section className={panelStyle}>

        <h3 className="text-lg font-bold">
          Resume Improvements
        </h3>

        {!result.improvements?.length ? (

          <p className="mt-3 text-sm text-gray-500">
            No specific improvements were returned.
          </p>

        ) : (

          <div className="mt-4 space-y-4">

            {result.improvements.map((item, index) => (

              <div
                key={index}
                className="rounded-lg bg-gray-50 p-4"
              >

                <h4 className="font-semibold">
                  {item.section}
                </h4>

                {item.original_evidence && (

                  <p className="mt-3 text-sm text-gray-600">
                    <strong>Original: </strong>
                    {item.original_evidence}
                  </p>

                )}

                <p className="mt-3 text-sm text-gray-700">
                  <strong>Suggestion: </strong>
                  {item.suggestion}
                </p>

                {item.example_rewrite && (

                  <p className="mt-3 rounded-lg bg-white p-3 text-sm">
                    <strong>Example rewrite: </strong>
                    {item.example_rewrite}
                  </p>

                )}

              </div>

            ))}

          </div>

        )}

      </section>

    </div>
  );
}


export default function ResumeReview() {

  const [resume, setResume] = useState(null);
  const [result, setResult] = useState(null);

  const [tab, setTab] = useState("extract");
  const [jobDescription, setJobDescription] = useState("");

  const [savedName, setSavedName] = useState("");
  const [isSaved, setIsSaved] = useState(false);

  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  const [fileVersion, setFileVersion] = useState(0);

  const [status, setStatus] = useState("");
  const [error, setError] = useState("");


  // Restore saved resume
  useEffect(() => {

    let active = true;

    loadSavedResume().then(entry => {

      if (!active || !entry) return;

      setResume(entry.file);
      setSavedName(entry.filename);
      setResult(entry.analysis || null);
      setIsSaved(true);

      if (entry.analysis?.mode === "optimize") {
        setTab("optimize");
      }

      setStatus(
        "Your saved resume was restored."
      );

    }).catch(() => {

      // Resume storage is optional

    });

    return () => {
      active = false;
    };

  }, []);


  function handleUpload(file) {

    setError("");
    setStatus("");

    if (!file) return;

    if (!/\.(pdf|docx)$/i.test(file.name)) {

      setError(
        "Please choose a PDF or Word document."
      );

      setFileVersion(value => value + 1);

      return;
    }

    if (file.size > 5 * 1024 * 1024) {

      setError(
        "Maximum file size is 5 MB."
      );

      setFileVersion(value => value + 1);

      return;
    }

    setResume(file);
    setResult(null);
    setIsSaved(false);

    setStatus(
      "Resume selected. Click Analyze Resume to continue."
    );
  }


  // Save resume and analysis in this browser
  async function saveCurrent() {

    if (!resume) return;

    setSaving(true);
    setError("");

    try {

      await saveSavedResume(
        resume,
        result
      );

      setSavedName(resume.name);
      setIsSaved(true);

      setStatus(
        "Resume saved for Search Agent."
      );

    } catch (error) {

      setError(error.message);

    } finally {

      setSaving(false);
    }
  }


  async function removeCurrent() {

    setSaving(true);
    setError("");

    try {

      await removeSavedResume();

      setResume(null);
      setResult(null);
      setSavedName("");
      setIsSaved(false);

      setFileVersion(value => value + 1);

      setStatus(
        "Saved resume removed."
      );

    } catch (error) {

      setError(error.message);

    } finally {

      setSaving(false);
    }
  }


  // Send resume to the AI
  async function analyze(mode) {

    if (!resume) {

      setError("Upload a resume first.");

      return;
    }

    setLoading(true);
    setError("");
    setStatus("");

    const form = new FormData();

    form.append("resume", resume);
    form.append("mode", mode);

    form.append(
      "job_description",
      mode === "optimize"
        ? jobDescription
        : ""
    );

    try {

      const response = await fetch(
        "/api/resume/ai-review",
        {
          method: "POST",
          body: form
        }
      );

      const data = await response.json().catch(
        () => ({})
      );

      if (!response.ok) {

        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Unable to analyze resume."
        );

      }

      setResult(data);

      setStatus(
        "Resume analysis completed."
      );

      if (isSaved) {

        try {

          await saveSavedResume(
            resume,
            data
          );

        } catch {

          setStatus(
            "Analysis completed, but the saved copy could not be updated."
          );

        }
      }

    } catch (error) {

      setError(error.message);

    } finally {

      setLoading(false);
    }
  }


  const showAnalysis =
    result && tab === result.mode;

  const busy = loading || saving;


  return (
    <section className="mt-10 rounded-2xl border border-gray-200 bg-white p-6">

      <h2 className="text-2xl font-bold">
        AI Resume Studio
      </h2>

      <p className="mt-2 text-sm text-gray-600">
        Understand your qualifications, improve your resume
        and discover opportunities based on your background.
      </p>


      <div className="mt-6">

        <label
          htmlFor="resume-upload"
          className="block font-semibold"
        >
          Upload Resume
        </label>

        <input
          key={fileVersion}
          id="resume-upload"
          type="file"
          accept=".pdf,.docx"
          disabled={busy}
          onChange={event =>
            handleUpload(event.target.files?.[0])
          }
          className="mt-2 block w-full rounded-lg border border-gray-300 p-3 text-sm"
        />

        {resume && (

          <p className="mt-2 text-sm text-gray-600">
            Selected: <strong>{resume.name}</strong>
          </p>

        )}

        <p className="mt-1 text-xs text-gray-500">
          PDF or DOCX, maximum 5 MB.
        </p>


        <div className="mt-4 flex flex-wrap gap-3">

          <button
            type="button"
            onClick={saveCurrent}
            disabled={!resume || busy}
            className={borderButton}
          >

            {saving
              ? "Saving..."
              : "Save Resume for Search Agent"}

          </button>


          {savedName && (

            <button
              type="button"
              onClick={removeCurrent}
              disabled={busy}
              className="rounded-lg border border-red-300 px-4 py-2 text-sm text-red-700 disabled:opacity-50"
            >
              Remove Saved Resume
            </button>

          )}

        </div>


        {savedName && (

          <p className="mt-2 text-xs text-gray-500">
            Saved resume: {savedName}
          </p>

        )}


        <p className="mt-3 text-xs text-gray-500">
          Saved resumes are stored in this browser.
          AI analysis sends resume text to Groq after
          basic contact information redaction.
          Avoid uploading or saving sensitive information
          on shared devices.
        </p>

      </div>


      <div
        role="tablist"
        aria-label="Resume tools"
        className="mt-7 flex flex-wrap gap-2 border-b border-gray-200 pb-3"
      >

        {tabs.map(item => (

          <button
            key={item.id}
            type="button"
            role="tab"
            disabled={busy}
            aria-selected={tab === item.id}
            onClick={() => {

              setTab(item.id);
              setError("");

            }}
            className={`rounded-lg px-4 py-2 text-sm font-medium ${
              tab === item.id
                ? "bg-blue-600 text-white"
                : "bg-gray-100 text-gray-700"
            }`}
          >
            {item.label}
          </button>

        ))}

      </div>


      {tab === "optimize" && (

        <div className="mt-5">

          <label
            htmlFor="job-description"
            className="block font-semibold"
          >
            Job Description (Optional)
          </label>

          <textarea
            id="job-description"
            value={jobDescription}
            rows={6}
            maxLength={4000}
            disabled={busy}
            onChange={event => {

              setJobDescription(event.target.value);
              setResult(null);

            }}
            placeholder="Paste a job description here..."
            className="mt-2 w-full rounded-lg border border-gray-300 p-3 text-sm"
          />

        </div>

      )}


      {tab !== "build" && (

        <button
          type="button"
          disabled={!resume || busy}
          onClick={() => analyze(tab)}
          className={`mt-5 ${buttonStyle}`}
        >

          {loading
            ? "Analyzing..."
            : tab === "extract"
              ? "Analyze My Resume"
              : "Optimize My Resume"}

        </button>

      )}


      <div className={
        tab === "build" ? "block" : "hidden"
      }>

        <ResumeBuilder
          resume={resume}
          jobDescription={jobDescription}
        />

      </div>


      {status && (

        <p role="status" className="mt-4 text-sm text-gray-600">
          {status}
        </p>

      )}


      {error && (

        <p role="alert" className="mt-4 text-sm text-red-600">
          {error}
        </p>

      )}


      {showAnalysis && (

        <>

          <ResumeProfile result={result} />

          {tab === "optimize" && (

            <ResumeSuggestions result={result} />

          )}

          <p className="mt-5 text-xs text-gray-500">
            {result.note}
          </p>

        </>

      )}

    </section>
  );
}