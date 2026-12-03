
import random
import re

from collections import defaultdict, deque
from html import unescape

from jobs.job_requirements import BLOCK_TAGS, TAG


YEARS = re.compile(
    r"(?<!\d)(\d{1,2})(?:\s*(?:-|–|—|to)\s*\d{1,2})?\s*\+?\s*(?:years?|yrs?)\b",
    re.I
)

PREFERRED = re.compile(
    r"\b(preferred|desirable|nice to have|a plus|bonus|advantage|ideally)\b",
    re.I
)

REQUIRED = re.compile(
    r"\b(required|must have|minimum|mandatory|at least)\b",
    re.I
)

EARLY = re.compile(
    r"\b(junior|jr\.?|entry[ -]level|new[ -]grad(?:uate)?s?|recent graduates?|graduate (?:program|programme|scheme|trainee|role|engineer|analyst)|trainee|apprentice(?:ship)?)\b",
    re.I
)

SENIOR = re.compile(
    r"\b(senior|sr\.?|principal|staff engineer|staff scientist|director|vice president|vp|head of|chief|lead engineer|lead developer|mid[ -]level|subject matter expert)\b",
    re.I
)

INTERN = re.compile(
    r"\b(interns?|internships?|co-op|co op)\b",
    re.I
)

NO_EXPERIENCE = re.compile(
    r"\b(no (?:prior |previous |professional |work )?experience (?:is )?(?:required|necessary|needed)|experience (?:is )?not required|training provided)\b",
    re.I
)

DEGREE = re.compile(
    r"\b(bachelor'?s?|baccalaureate|undergraduate degree|college degree|university degree|b\.?s\.?|b\.?a\.?|bsc|bba|bsn)\b",
    re.I
)

NO_DEGREE = re.compile(
    r"\b(no (?:college )?degree required|degree not required)\b",
    re.I
)


def plain_text(text):

    text = BLOCK_TAGS.sub("\n", text or "")
    text = TAG.sub(" ", text)

    return unescape(text)


# Determine the experience level
def classify_job(title, description, seniority=None, job_type=""):

    title = str(title or "")

    if isinstance(seniority, list):
        seniority = " ".join(map(str, seniority))
    else:
        seniority = str(seniority or "")

    text = plain_text(description)

    lines = re.split(
        r"\n|[;.!?](?:\s|$)",
        text
    )

    required = []
    preferred = []
    unspecified = []

    section = None

    for line in lines:

        line = line.strip()

        if re.match(
            r"^(?:preferred|desired|nice to have|bonus) (?:qualifications|skills|requirements)\s*:?$",
            line,
            re.I
        ):
            section = "preferred"

        elif re.match(
            r"^(?:required|minimum|basic) (?:qualifications|skills|requirements)\s*:?$",
            line,
            re.I
        ):
            section = "required"

        elif re.match(
            r"^(?:benefits|responsibilities|about us|about you|what we offer)\s*:?$",
            line,
            re.I
        ):
            section = None

        if not re.search(
            r"\b(experience|worked|working|professional practice)\b",
            line,
            re.I
        ):
            continue

        for match in YEARS.finditer(line):

            nearby = line[
                max(0, match.start() - 35):match.end() + 65
            ]

            if not re.search(
                r"\b(experience|worked|working|professional practice)\b",
                nearby,
                re.I
            ):
                continue

            years = int(match.group(1))

            if REQUIRED.search(line) and not PREFERRED.search(line):
                required.append(years)

            elif PREFERRED.search(line) and not REQUIRED.search(line):
                preferred.append(years)

            elif REQUIRED.search(line) and PREFERRED.search(line):
                unspecified.append(years)

            elif section == "preferred":
                preferred.append(years)

            elif section == "required":
                required.append(years)

            else:
                unspecified.append(years)

    req = max(required, default=None)
    pref = max(preferred, default=None)
    unclear = max(unspecified, default=None)

    job_title = f"{title} {seniority}"

    if INTERN.search(f"{job_title} {job_type}"):

        level = "internship"
        reason = "Internship or co-op"

    elif SENIOR.search(job_title) or (
        req is not None and req >= 3
    ):

        level = "experienced"
        reason = "Senior title or at least 3 years required"

    elif unclear is not None and unclear >= 3:

        level = "unknown"
        reason = "Experience requirement needs review"

    elif EARLY.search(job_title) or NO_EXPERIENCE.search(text):

        level = "early"
        reason = "Entry-level title or training opportunity"

    elif (
        (req is not None and req <= 2)
        or (unclear is not None and unclear <= 2)
    ):

        level = "possible"
        reason = "Up to 2 years of experience mentioned"

    else:

        level = "unknown"
        reason = "Experience requirement not identified"

    return {
        "career_level": level,
        "career_reason": reason,
        "required_experience_years": req,
        "preferred_experience_years": pref,
        "unclear_experience_years": unclear
    }


# Industry categories
INDUSTRIES = [

    (
        "Transportation & logistics",
        r"\b(truck|driver|cdl|transportation|logistics|warehouse|supply chain|delivery|dispatcher|freight)\b"
    ),

    (
        "Finance & accounting",
        r"\b(accountant|accounting|financial|finance|banking|banker|bank teller|audit\w*|payroll|insurance|actuar\w*|bookkeep\w*|tax associate)\b"
    ),

    (
        "Human resources",
        r"\b(hr|human resources|recruiter|recruiting|talent acquisition|people operations)\b"
    ),

    (
        "Healthcare & science",
        r"\b(healthcare|health|clinical|medical|laboratory|lab technician|nurs\w*|biology|biotech|pharmac\w*|scientist|dent\w*|patient care|research assistant)\b"
    ),

    (
        "Education",
        r"\b(teach\w*|tutor\w*|education|school|instructional|academic|lecturer)\b"
    ),

    (
        "Legal & public policy",
        r"\b(legal|paralegal|law clerk|attorney|policy|legislative|compliance analyst)\b"
    ),

    (
        "Community & public service",
        r"\b(nonprofit|community|social services|case (?:worker|aide|manager)|government|public service|outreach|social worker)\b"
    ),

    (
        "Marketing & communications",
        r"\b(marketing|communications?|editor\w*|content|writing|public relations|media|graphic design|advertising|journalis\w*)\b"
    ),

    (
        "Hospitality & food service",
        r"\b(hospitality|restaurant|hotel|cook|chef|food service|server|bartender|catering)\b"
    ),

    (
        "Sales & customer support",
        r"\b(sales|customer (?:service|support|success)|retail|cashier|account executive)\b"
    ),

    (
        "Technology & data",
        r"\b(software|developer|programmer|cyber\w*|data analyst|data engineer|data scientist|it support|information technology|computer|devops|qa engineer|technical support|web design|database)\b"
    ),

    (
        "Engineering & manufacturing",
        r"\b(engineer\w*|manufactur\w*|mechanical|electrical|civil|quality control|industrial|production)\b"
    ),

    (
        "Construction & skilled trades",
        r"\b(construction|carpenter|electrician|plumber|welder|hvac|maintenance technician)\b"
    ),

    (
        "Arts & design",
        r"\b(artist|designer|illustrator|photographer|animation|music|creative)\b"
    ),

    (
        "Business & operations",
        r"\b(business|operations|administrat\w*|project|management|coordinator|office assistant|executive assistant)\b"
    )
]


def industry_for(job):

    # Prefer the title over the provider category
    for field in ("title", "category"):

        text = str(job.get(field) or "")

        for industry, pattern in INDUSTRIES:

            if re.search(pattern, text, re.I):
                return industry

    return "Other"


# Prioritize opportunities relevant to graduates
def graduate_priority(job):

    title = str(job.get("title") or "")

    description = plain_text(
        job.get("description")
        or job.get("description_preview")
        or ""
    )

    education = str(job.get("education") or "")

    combined = f"{title} {description}"

    trade = re.search(
        r"\b(cdl|truck driving school|trucking school|"
        r"trade school|vocational school)\b",
        combined,
        re.I
    )

    degree = re.search(
        r"\b(bachelor(?:'s)?|baccalaureate|"
        r"college degree|university degree|"
        r"undergraduate degree|bachelor of)\b",
        education + " " + description,
        re.I
    )

    if trade and not degree:
        return 0

    if degree and not NO_DEGREE.search(
        education + " " + description
    ):
        return 3

    if re.search(
        r"\b(college graduates?|university graduates?|"
        r"graduate trainee|graduate program|"
        r"graduate scheme|new grad(?:uate)?|"
        r"graduate engineer)\b",
        title,
        re.I
    ):
        return 2

    if re.search(
        r"\b(accountant|analyst|engineer|developer|"
        r"research assistant|coordinator|teacher|"
        r"paralegal|specialist|consultant)\b",
        title,
        re.I
    ):
        return 1

    return 0


def matches_level(job, level):

    if level == "all":
        return True

    if level == "graduate":
        return job.get("career_level") in {
            "early", "possible"
        }

    return job.get("career_level") == level


# Mix industries without repeating the same jobs
def discovery_order(jobs, rng=None, graduate_first=False):

    rng = rng or random.Random()

    groups = defaultdict(list)
    seen = set()

    for job in jobs:

        key = tuple(
            str(job.get(field) or "").strip().casefold()
            for field in ("title", "company", "location")
        )

        if key in seen:
            continue

        seen.add(key)

        industry = job.get("industry") or industry_for(job)

        groups[industry].append(job)

    for group in groups.values():

        rng.shuffle(group)

        if graduate_first:
            group.sort(
                key=graduate_priority,
                reverse=True
            )

    queues = [deque(group) for group in groups.values()]

    rng.shuffle(queues)

    results = []

    while queues:

        if graduate_first:
            queues.sort(
                key=lambda queue: graduate_priority(queue[0]),
                reverse=True
            )

        for queue in queues:
            results.append(queue.popleft())

        queues = [queue for queue in queues if queue]

    return results


# Searchly 6.5-8 classification extension
_base_classify_job = classify_job
_base_graduate_priority = graduate_priority
_college_grads = re.compile(
    r"\b(?:recent\s+)?(?:college|university) graduates?\s+(?:are\s+)?(?:welcome|encouraged|eligible)\b"
    r"|\b(?:recent|new)\s+(?:college|university)\s+graduates?\b"
    r"|\bgraduate (?:accountant|engineer|analyst|developer|trainee)\b", re.I
)
_trade_grads = re.compile(r"\b(?:cdl|truck driving school|trucking school|trade school|vocational school)\b", re.I)
_management_title = re.compile(r"\b(?:general manager|managing director|division director|chief\s+\w+\s+officer|vice president|executive director|supervisory accountant)\b|^remote\s+gm\b|^gm\b", re.I)


def classify_job(title, description, seniority=None, job_type=""):
    result = _base_classify_job(title, description, seniority=seniority, job_type=job_type)
    title = str(title or "")
    body = str(description or "")
    if _management_title.search(title) and result.get("career_level") != "internship":
        result.update(career_level="experienced", career_reason="Management or executive title")
    elif result.get("career_level") == "unknown" and not _trade_grads.search(title+" "+body):
        if _college_grads.search(title+" "+body) and all(result.get(k) is None or result[k] <= 2 for k in ("required_experience_years", "unclear_experience_years")):
            result.update(career_level="early", career_reason="College graduates explicitly targeted")
    return result


def graduate_priority(job):
    if job.get("career_level") == "experienced":
        return 0
    text = str(job.get("title") or "")+" "+str(job.get("description") or job.get("description_preview") or "")
    if _college_grads.search(text) and not _trade_grads.search(text):
        return max(3, _base_graduate_priority(job))
    return _base_graduate_priority(job)
