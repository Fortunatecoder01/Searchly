
import { useEffect, useState } from "react";

import {
  loadSavedResume
} from "../../services/savedResume";


const buttonStyle =
  "rounded-lg border border-blue-600 px-4 py-2 text-sm text-blue-700 disabled:opacity-50";


function readableDescription(job) {

  return String(
    job.description ||
    job.description_preview ||
    ""
  )
    .replace(/<[^>]+>/g, " ")
    .replace(/&amp;/g, "&")
    .replace(/&nbsp;/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, 6000);
}


async function readResponse(response) {

  const data = await response.json().catch(
    () => ({})
  );

  if (!response.ok) {

    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "Unable to complete the request."
    );
  }

  return data;
}


function TextEditor({
  title,
  value,
  onChange
}) {

  return (
    <div className="mt-5">

      <h4 className="font-semibold">
        {title}
      </h4>

      <textarea
        value={value}
        onChange={event =>
          onChange(event.target.value)
        }
        rows={12}
        className="mt-3 w-full rounded-lg border border-gray-300 p-4 text-sm"
      />

    </div>
  );
}


export default function ApplicationTools({ job }) {

  const [saved, setSaved] = useState(null);

  const [description, setDescription] = useState(
    readableDescription(job)
  );

  const [draft, setDraft] = useState("");

  const [letter, setLetter] = useState("");

  const [questions, setQuestions] = useState([]);

  const [topics, setTopics] = useState([]);

  const [verify, setVerify] = useState([]);

  const [draftQuestions, setDraftQuestions] = useState([]);

  const [answers, setAnswers] = useState({});

  const [busy, setBusy] = useState("");

  const [error, setError] = useState("");

  const [status, setStatus] = useState("");


  useEffect(() => {

    let active = true;

    async function loadResume() {

      try {

        const entry = await loadSavedResume();

        if (active) {
          setSaved(entry);
        }

      } catch {

        if (active) {
          setError("Unable to access saved resume.");
        }
      }
    }

    loadResume();

    window.addEventListener(
      "searchly:resume-changed",
      loadResume
    );

    return () => {

      active = false;

      window.removeEventListener(
        "searchly:resume-changed",
        loadResume
      );

    };

  }, []);


  async function tailorResume() {

    if (!saved?.file) {

      setError(
        "Save a resume in Resume Studio first."
      );

      return;
    }

    setBusy("resume");
    setError("");
    setStatus("");

    const form = new FormData();

    form.append("resume", saved.file);

    form.append(
      "target_role",
      job.title.slice(0, 100)
    );

    form.append(
      "job_description",
      description
    );

    form.append("user_updates", "");

    try {

      const response = await fetch(
        "/api/resume/draft",
        {
          method: "POST",
          body: form
        }
      );

      const data = await readResponse(response);

      setDraft(data.resume_text || "");

      setDraftQuestions(
        data.questions_to_verify || []
      );

      setStatus("Resume draft generated.");

    } catch (error) {

      setError(error.message);

    } finally {

      setBusy("");
    }
  }


  async function generatePreparation() {

    if (!saved?.analysis) {

      setError(
        "Analyze and save your resume first."
      );

      return;
    }

    setBusy("application");
    setError("");
    setStatus("");

    try {

      const response = await fetch(
        "/api/career/application",
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json"
          },

          body: JSON.stringify({
            profile: saved.analysis,
            title: job.title.slice(0, 200),
            company: String(
              job.company || ""
            ).slice(0, 200),
            description
          })
        }
      );

      const data = await readResponse(response);

      setLetter(data.cover_letter || "");

      setQuestions(
        data.interview_questions || []
      );

      setTopics(
        data.preparation_topics || []
      );

      setVerify(
        data.qualifications_to_verify || []
      );

      setAnswers({});

      setStatus(
        "Application materials generated."
      );

    } catch (error) {

      setError(error.message);

    } finally {

      setBusy("");
    }
  }


  async function downloadResume() {

    if (!draft.trim()) return;

    setBusy("download");
    setError("");

    try {

      const response = await fetch(
        "/api/resume/export-docx",
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json"
          },

          body: JSON.stringify({
            resume_text: draft
          })
        }
      );

      if (!response.ok) {
        await readResponse(response);
      }

      const blob = await response.blob();

      const url = URL.createObjectURL(blob);

      const link = document.createElement("a");

      link.href = url;
      link.download = "searchly-tailored-resume.docx";

      document.body.appendChild(link);

      link.click();
      link.remove();

      setTimeout(
        () => URL.revokeObjectURL(url),
        5000
      );

    } catch (error) {

      setError(error.message);

    } finally {

      setBusy("");
    }
  }


  async function copyLetter() {

    try {

      await navigator.clipboard.writeText(
        letter
      );

      setStatus("Cover letter copied.");

    } catch {

      setError(
        "Unable to copy automatically. Select and copy the text."
      );
    }
  }


  return (
    <section className="mt-5 rounded-xl border border-gray-200 bg-gray-50 p-5">

      <h3 className="text-lg font-bold">
        Application Assistant
      </h3>

      <p className="mt-1 text-sm text-gray-600">
        {job.title} — {job.company}
      </p>


      <p className="mt-3 text-sm text-gray-600">

        {saved?.file

          ? `Using saved resume: ${saved.filename}`

          : "Save your resume in Resume Studio to use these features."}

      </p>


      <label className="mt-5 block text-sm font-semibold">

        Job Description

        <textarea
          rows={6}
          maxLength={6000}
          disabled={Boolean(busy)}
          value={description}
          onChange={event =>
            setDescription(event.target.value)
          }
          placeholder="Paste the full job description..."
          className="mt-2 w-full rounded-lg border bg-white p-3 text-sm"
        />

      </label>

      <p className="mt-2 text-xs text-gray-500">
        Some job providers supply only a preview.
        Paste the complete listing for a more useful analysis.
      </p>


      <div className="mt-4 flex flex-wrap gap-3">

        <button
          type="button"
          className={buttonStyle}
          onClick={tailorResume}
          disabled={!saved?.file || Boolean(busy)}
        >

          {busy === "resume"
            ? "Generating..."
            : "Tailor My Resume"}

        </button>

        <button
          type="button"
          className={buttonStyle}
          onClick={generatePreparation}
          disabled={!saved?.analysis || Boolean(busy)}
        >

          {busy === "application"
            ? "Generating..."
            : "Cover Letter & Interview Prep"}

        </button>

      </div>


      {error && (

        <p role="alert" className="mt-4 text-sm text-red-600">
          {error}
        </p>

      )}


      {status && (

        <p role="status" className="mt-4 text-sm text-gray-600">
          {status}
        </p>

      )}


      {draft && (

        <div>

          <TextEditor
            title="Tailored Resume"
            value={draft}
            onChange={setDraft}
          />

          {draftQuestions.length > 0 && (

            <div className="mt-4">

              <h4 className="font-semibold">
                Details to verify
              </h4>

              <ul className="mt-2 list-disc space-y-2 pl-5 text-sm">

                {draftQuestions.map(
                  (item, index) => (

                    <li key={index}>
                      {item}
                    </li>

                  )
                )}

              </ul>

            </div>

          )}

          <button
            type="button"
            onClick={downloadResume}
            disabled={Boolean(busy)}
            className={`mt-3 ${buttonStyle}`}
          >

            Download Word Document

          </button>

        </div>

      )}


      {letter && (

        <div>

          <TextEditor
            title="Cover Letter"
            value={letter}
            onChange={setLetter}
          />

          <button
            type="button"
            onClick={copyLetter}
            className={`mt-3 ${buttonStyle}`}
          >
            Copy Cover Letter
          </button>

        </div>

      )}


      {questions.length > 0 && (

        <div className="mt-7">

          <h3 className="text-lg font-bold">
            Interview Practice
          </h3>

          <p className="mt-2 text-sm text-gray-600">
            Practice answering questions before reviewing
            the suggested guidance.
          </p>

          <div className="mt-4 space-y-4">

            {questions.map((item, index) => (

              <article
                key={index}
                className="rounded-lg border bg-white p-4"
              >

                <h4 className="font-semibold">
                  {index + 1}. {item.question}
                </h4>

                <p className="mt-2 text-sm text-gray-600">
                  {item.purpose}
                </p>

                <textarea
                  rows={3}
                  value={answers[index] || ""}
                  onChange={event => {

                    setAnswers(current => ({
                      ...current,
                      [index]: event.target.value
                    }));

                  }}
                  placeholder="Practice your answer..."
                  className="mt-3 w-full rounded-lg border p-3 text-sm"
                />

                <details className="mt-3">

                  <summary className="cursor-pointer text-sm text-blue-700">
                    View Answer Guidance
                  </summary>

                  <p className="mt-2 text-sm text-gray-700">
                    {item.answer_guidance}
                  </p>

                </details>

              </article>

            ))}

          </div>

        </div>

      )}


      {topics.length > 0 && (

        <div className="mt-6">

          <h4 className="font-semibold">
            Topics to Prepare
          </h4>

          <ul className="mt-2 list-disc space-y-2 pl-5 text-sm">

            {topics.map((item, index) => (

              <li key={index}>
                {item}
              </li>

            ))}

          </ul>

        </div>

      )}


      {verify.length > 0 && (

        <div className="mt-6">

          <h4 className="font-semibold">
            Qualifications to Verify
          </h4>

          <ul className="mt-2 list-disc space-y-2 pl-5 text-sm">

            {verify.map((item, index) => (

              <li key={index}>
                {item}
              </li>

            ))}

          </ul>

        </div>

      )}


      <p className="mt-5 text-xs text-gray-500">
        Review all generated materials before applying.
        Searchly does not submit applications on your behalf.
      </p>

    </section>
  );
}
