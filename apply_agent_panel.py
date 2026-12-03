"""One-time safe insertion of ResumeAgentPanel into Search Agent (no Git actions)."""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parent
path = root / "frontend/src/pages/AgentRun.jsx"
if not path.is_file():
    sys.exit("AgentRun.jsx not found. Run from the extracted ZIP in the Searchly root.")
text = path.read_text(encoding="utf-8")
if 'from "react"' not in text and "from 'react'" not in text:
    sys.exit("AgentRun.jsx differs from the expected structure; no changes made.")
if "setResults" not in text or "setJobsConsidered" not in text or "setHasSearched" not in text:
    sys.exit("AgentRun.jsx is missing the expected results state; no changes made.")
if "ResumeAgentPanel" in text:
    print("ResumeAgentPanel already connected. No changes needed.")
    sys.exit(0)

# Find position after last import, before component declaration.
imports = list(re.finditer(r'^import .*?;\s*$', text, flags=re.MULTILINE))
if not imports:
    sys.exit("Could not locate import statements; no changes made.")
last_import = imports[-1]
text = (
    text[:last_import.end()]
    + '\nimport ResumeAgentPanel from "../components/agent/ResumeAgentPanel";\n'
    + text[last_import.end():]
)

panel = '''      <ResumeAgentPanel
        onResults={(data) => {
          setResults(data.results || []);
          setJobsConsidered(data.jobs_considered || 0);
          setHasSearched(true);
          setError("");
          setAgentMethod(data.method || "");
        }}
      />
\n'''

# Put panel right above the existing career profile form.
anchor = re.search(r'\{\s*/\*\s*User career profile\s*\*/\s*\}', text)
if anchor:
    insert_at = anchor.start()
else:
    # Fall back to the first form in the returned JSX, never before return.
    ret = text.find('  return (')
    insert_at = text.find('<form', ret) if ret != -1 else -1
    if insert_at == -1:
        sys.exit("Could not find the career form; no changes made.")
text = text[:insert_at] + panel + text[insert_at:]

# Record the actual method for both normal searches and resume-powered searches.
state_line = re.search(r'^(\s*const \[jobsConsidered, setJobsConsidered\] = useState\(0\);)', text, re.MULTILINE)
if not state_line:
    sys.exit("Agent method state insertion point missing; no changes made.")
text = text[:state_line.end()] + '\n  const [agentMethod, setAgentMethod] = useState("");' + text[state_line.end():]

# The regular search flow populates the same method label.
search_fn = text.find('const handleSearch')
if search_fn != -1:
    search_end = text.find('const handleSave', search_fn)
    if search_end == -1:
        search_end = len(text)
    segment = text[search_fn:search_end]
    match = re.search(r'^(\s*setJobsConsidered\(data\.jobs_considered \|\| 0\);)', segment, re.MULTILINE)
    if match:
        segment = (
            segment[:match.end()]
            + '\n      setAgentMethod(data.method || "");'
            + segment[match.end():]
        )
        text = text[:search_fn] + segment + text[search_end:]

text = re.sub(
    r'Rankings use TF-IDF and rule-based comparisons,\s*not predictions of hiring success\.',
    'Ranking method: {agentMethod || "text matching"}. Scores do not predict hiring success.',
    text,
)

backup = path.with_suffix(".jsx.before-phase2")
if not backup.exists():
    backup.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
path.write_text(text, encoding="utf-8")
print(f"Connected ResumeAgentPanel in {path}")
print(f"Previous version saved at {backup}")
