
import { useState } from "react";

import CareerAgent from "../components/agent/CareerAgent";
import ResumeReview from "../components/agent/ResumeReview";

import ClassicAgentRun from "./ClassicAgentRun";


export default function AgentRun() {

  const [mode, setMode] = useState("career");

  const buttonStyle = modeName =>

    `rounded-lg px-4 py-2 text-sm font-medium ${
      mode === modeName

        ? "bg-blue-600 text-white"

        : "border border-gray-300 bg-white text-gray-700"
    }`;


  return (
    <main className="py-8">

      <div className="mb-6 flex flex-wrap gap-3">

        <button
          type="button"
          onClick={() => setMode("career")}
          className={buttonStyle("career")}
        >

          AI Career Discovery

        </button>

        <button
          type="button"
          onClick={() => setMode("classic")}
          className={buttonStyle("classic")}
        >

          Manual Career Search

        </button>

        <button
          type="button"
          onClick={() => setMode("resume")}
          className={buttonStyle("resume")}
        >

          Resume Studio

        </button>

      </div>


      {mode === "career" && (

        <>

          <CareerAgent />

          <ResumeReview />

        </>

      )}


      {mode === "classic" && (

        <ClassicAgentRun />

      )}


      {mode === "resume" && (

        <ResumeReview />

      )}

    </main>
  );
}
