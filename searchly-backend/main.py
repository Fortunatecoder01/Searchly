
import json
import logging
import re
import time

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from urllib.request import Request, urlopen

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl

import database

from resume_routes import router as resume_router
from resume_ai_routes import router as resume_ai_router
from resume_builder import router as resume_builder_router

from skills import extract_skills
from job_requirements import extract_requirements
from jobmatcher import match_jobs

from himalayas_jobs import get_himalayas_jobs
from adzuna_jobs import get_adzuna_jobs

from early_career import (
    classify_job,
    industry_for,
    matches_level,
    discovery_order,
    graduate_priority
)

from agent_search import (
    AgentSearchRequest,
    recommend_agent_jobs
)

from agent_ai import enhance_agent_jobs


app = FastAPI(title="Searchly API")

app.include_router(resume_router)
app.include_router(resume_ai_router)
app.include_router(resume_builder_router)

database.create_database()

logger = logging.getLogger(__name__)

remotive_cache = {
    "jobs": None,
    "expires": 0
}


def is_us_eligible_location(location):

    text = str(location or "").lower().strip()
    text = text.replace(".", "")

    if not text:
        return False

    if re.search(
        r"\b(?:excluding|except|outside|not available in)"
        r"\s+(?:the\s+)?(?:us|usa|united states)\b"
        r"|\bnon[- ]?us\b"
        r"|\b(?:us|usa)\s+excluded\b",
        text
    ):
        return False

    return bool(re.search(
        r"\b(us|usa|united states|worldwide|anywhere|global|north america)\b",
        text
    ))


# Get Remotive jobs
def fetch_remotive_jobs():

    now = time.time()

    if (
        remotive_cache["jobs"] is not None
        and now < remotive_cache["expires"]
    ):
        return remotive_cache["jobs"]

    try:

        request = Request(
            "https://remotive.com/api/remote-jobs?limit=200",
            headers={
                "User-Agent": "Searchly-Capstone/1.0",
                "Accept": "application/json"
            }
        )

        with urlopen(request, timeout=15) as response:
            data = json.load(response)

        if not isinstance(data.get("jobs"), list):
            raise ValueError("Invalid Remotive response")

        remotive_cache["jobs"] = data["jobs"]
        remotive_cache["expires"] = time.time() + 21600

    except Exception as error:

        logger.warning(
            "Remotive error: %s",
            type(error).__name__
        )

    return remotive_cache["jobs"]


def normalize_remotive_job(job):

    job_id = job.get("id")
    url = job.get("url")

    if not job_id or not url:
        return None

    description = job.get("description") or ""

    return {
        "id": f"remotive-{job_id}",
        "title": job.get("title") or "Untitled job",
        "company": job.get("company_name") or "Unknown",
        "location": job.get("candidate_required_location") or "Remote",
        "category": job.get("category") or "",
        "salary": job.get("salary") or "",
        "job_type": job.get("job_type") or "",
        "seniority": [],
        "published": job.get("publication_date") or "",
        "url": url,
        "source": "Remotive",
        "source_url": "https://remotive.com",
        "work_mode": "Remote",
        "description": description,
        "skills": extract_skills(description),

        **extract_requirements(description),

        **classify_job(
            job.get("title"),
            description,
            job_type=job.get("job_type")
        )
    }


def get_remotive_jobs(search=""):

    jobs = fetch_remotive_jobs()

    if jobs is None:
        return []

    query = search.strip().lower()
    results = []

    for job in jobs:

        location = job.get("candidate_required_location")

        if not is_us_eligible_location(location):
            continue

        text = " ".join([
            str(job.get("title") or ""),
            str(job.get("company_name") or ""),
            str(job.get("category") or ""),
            str(job.get("description") or "")
        ]).lower()

        if query and query not in text:
            continue

        result = normalize_remotive_job(job)

        if result:
            results.append(result)

    return results


# Search without relying on entry-level wording alone
def search_terms(search, level):

    search = search.strip()

    if level in {"graduate", "early", "possible"}:

        if not search:
            return [
                "entry level",
                "graduate trainee"
            ]

        if re.search(
            r"\b(entry[ -]level|junior|graduate|trainee)\b",
            search,
            re.I
        ):
            return [search]

        return [
            search,
            f"entry level {search}"
        ]

    if level == "internship":

        if "intern" in search.lower():
            return [search]

        return [
            f"{search} internship".strip()
        ]

    if level == "experienced":

        return [search or "senior"]

    return [search or "jobs"]


# Remove duplicate listings
def remove_duplicates(jobs):

    results = []
    seen = set()
    ids = set()

    for job in jobs:

        job_id = job.get("id")

        if not job_id or job_id in ids:
            continue

        title = re.sub(
            r"[\W_]+",
            " ",
            str(job.get("title") or "").lower()
        ).strip()

        key = (
            title,
            str(job.get("company") or "").strip().lower(),
            str(job.get("location") or "").strip().lower()
        )

        if key in seen:
            continue

        ids.add(job_id)
        seen.add(key)

        results.append(job)

    return results


def normalize_type(job):

    value = str(job.get("job_type") or "").lower()

    value = value.replace("-", "_").replace(" ", "_")

    if value in {"full_time", "fulltime"}:
        return "full_time"

    if value in {"part_time", "parttime"}:
        return "part_time"

    if value in {"contract", "contractor"}:
        return "contract"

    return value


def matches_type(job, job_type):

    if job_type == "all":
        return True

    if job_type == "contract":

        contract = str(
            job.get("contract_type") or ""
        ).lower()

        return (
            normalize_type(job) == "contract"
            or contract == "contract"
        )

    return normalize_type(job) == job_type


def matches_date(job, days):

    if days == 0:
        return True

    value = job.get("published")

    if not value:
        return False

    try:

        posted = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        if posted.tzinfo is None:
            posted = posted.replace(tzinfo=timezone.utc)

        cutoff = datetime.now(
            timezone.utc
        ) - timedelta(days=days)

        return posted >= cutoff

    except (ValueError, TypeError):
        return False


# Main job search
@app.get("/jobs/live")
def get_live_jobs(
    search: str = "",
    limit: int = 200,
    career_level: str = "graduate",
    order: str = "discovery",
    location: str = "",
    page: int = 1,
    miles: int = 25,
    salary_min: int = 0,
    work_mode: str = "all",
    days: int = 0,
    job_type: str = "all"
):

    levels = {
        "all", "graduate", "early", "possible",
        "internship", "experienced", "unknown"
    }

    if career_level not in levels:
        raise HTTPException(
            status_code=400,
            detail="Invalid experience level"
        )

    if order not in {"newest", "discovery"}:
        raise HTTPException(
            status_code=400,
            detail="Invalid job order"
        )

    if miles not in {0, 5, 10, 25, 50, 100}:
        raise HTTPException(
            status_code=400,
            detail="Invalid search distance"
        )

    if work_mode not in {
        "all", "Remote", "Hybrid", "On-site"
    }:
        raise HTTPException(
            status_code=400,
            detail="Invalid work arrangement"
        )

    if job_type not in {
        "all", "full_time", "part_time", "contract"
    }:
        raise HTTPException(
            status_code=400,
            detail="Invalid employment type"
        )

    if salary_min < 0 or days < 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid salary or posting date"
        )

    search = search.strip()[:100]
    location = location.strip()[:100]

    page = max(1, min(page, 20))
    limit = max(1, min(limit, 200))

    nationwide = miles == 0 or location.lower() in {
        "", "us", "usa", "united states", "nationwide"
    }

    if nationwide:
        location = ""

    jobs = []
    errors = []
    adzuna_ok = False

    queries = search_terms(
        search,
        career_level
    )

    # Search all available providers
    with ThreadPoolExecutor(max_workers=4) as pool:

        requests = []

        for query in queries:

            future = pool.submit(
                get_adzuna_jobs,
                query,
                location,
                page,
                miles,
                salary_min,
                days,
                job_type
            )

            requests.append(("Adzuna", future))

        if (
            nationwide
            and page == 1
            and salary_min == 0
            and work_mode in {"all", "Remote"}
        ):

            requests.append((
                "Remotive",
                pool.submit(get_remotive_jobs, search)
            ))

            requests.append((
                "Himalayas",
                pool.submit(get_himalayas_jobs, search)
            ))

        for source, future in requests:

            try:

                results = future.result() or []

                if source == "Adzuna":
                    adzuna_ok = True

                for item in results:

                    job = dict(item)

                    if source == "Himalayas":

                        job["work_mode"] = "Remote"
                        job["source_url"] = "https://himalayas.app"

                    jobs.append(job)

            except Exception as error:

                logger.warning(
                    "%s error: %s",
                    source,
                    type(error).__name__
                )

                if source == "Adzuna":
                    errors.append("Adzuna is temporarily unavailable.")

    jobs = remove_duplicates(jobs)

    selected = []

    for job in jobs:

        job["industry"] = industry_for(job)
        job["job_type"] = normalize_type(job)
        job["graduate_priority"] = graduate_priority(job)

        if not job.get("work_mode"):
            job["work_mode"] = "Not specified"

        if not matches_level(job, career_level):
            continue

        if not matches_type(job, job_type):
            continue

        if not matches_date(job, days):
            continue

        if (
            work_mode != "all"
            and job["work_mode"] != work_mode
        ):
            continue

        selected.append(job)

    if errors and not adzuna_ok and not selected:
        raise HTTPException(
            status_code=502,
            detail=errors[0]
        )

    if order == "discovery":

        selected = discovery_order(
            selected,
            graduate_first=career_level == "graduate"
        )

    else:

        selected.sort(
            key=lambda job: str(
                job.get("published") or ""
            ),
            reverse=True
        )

    logger.info(
        "Retrieved %s jobs, %s after filtering",
        len(jobs),
        len(selected)
    )

    return selected[:limit]


# Match jobs using skills
@app.get("/recommendations/live")
def recommend_live_jobs(
    skills: str = "",
    limit: int = 20,
    location: str = "",
    miles: int = 25,
    salary_min: int = 0,
    work_mode: str = "all",
    days: int = 0,
    job_type: str = "all"
):

    user_skills = [
        skill.strip()
        for skill in skills.split(",")
        if skill.strip()
    ]

    if not user_skills:
        raise HTTPException(
            status_code=400,
            detail="Please enter at least one skill"
        )

    jobs = get_live_jobs(
        search="",
        limit=200,
        career_level="graduate",
        location=location,
        miles=miles,
        salary_min=salary_min,
        work_mode=work_mode,
        days=days,
        job_type=job_type
    )

    jobs = [
        job for job in jobs
        if job.get("skills")
    ]

    if not jobs:
        return []

    ranked = match_jobs(
        ", ".join(user_skills),
        jobs
    )

    user_skill_set = {
        skill.casefold()
        for skill in user_skills
    }

    for job in ranked:

        job["matched_skills"] = [
            skill for skill in job["skills"]
            if skill.casefold() in user_skill_set
        ]

        job["other_skills_mentioned"] = [
            skill for skill in job["skills"]
            if skill.casefold() not in user_skill_set
        ]

    return ranked[:max(1, min(limit, 30))]


# AI search agent
@app.post("/api/agent/search")
def search_agent(profile: AgentSearchRequest):

    levels = {
        "student": "all",
        "early": "graduate",
        "all": "all"
    }

    jobs = get_live_jobs(
        search=profile.role,
        limit=200,
        career_level=levels.get(
            profile.experience_level,
            "graduate"
        )
    )

    wider_profile = profile.model_copy(
        update={
            "limit": min(
                20,
                max(12, profile.limit)
            )
        }
    )

    recommendations = recommend_agent_jobs(
        jobs,
        wider_profile
    )

    ai_used = False

    try:

        if recommendations:

            recommendations = enhance_agent_jobs(
                recommendations,
                profile
            )

            ai_used = any(
                job.get("ai_reviewed")
                for job in recommendations
            )

    except Exception as error:

        logger.warning(
            "AI agent fallback: %s",
            type(error).__name__
        )

    return {
        "message": "Search completed",
        "jobs_considered": len(jobs),
        "results": recommendations[:profile.limit],
        "ai_used": ai_used,
        "method": (
            "AI and TF-IDF combined ranking"
            if ai_used
            else "TF-IDF fallback ranking"
        )
    }


class LiveJobSave(BaseModel):

    id: str
    title: str
    company: str
    location: str = ""
    url: HttpUrl
    salary: str = ""


@app.post("/live/saved_jobs")
def save_real_job(job: LiveJobSave):

    host = str(job.url.host or "").lower()

    is_remotive = (
        job.id.startswith("remotive-")
        and job.url.scheme == "https"
        and host in {
            "remotive.com",
            "www.remotive.com"
        }
    )

    is_himalayas = (
        job.id.startswith("himalayas-")
        and job.url.scheme == "https"
    )

    is_adzuna = (
        job.id.startswith("adzuna-")
        and job.url.scheme == "https"
        and (
            host == "adzuna.com"
            or host.endswith(".adzuna.com")
        )
    )

    if not (
        is_remotive
        or is_himalayas
        or is_adzuna
    ):
        raise HTTPException(
            status_code=400,
            detail="Unsupported job source"
        )

    database.save_live_job({
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "url": str(job.url),
        "salary": job.salary
    })

    return {
        "message": "Job saved successfully"
    }


@app.get("/live/saved_jobs")
def get_real_saved_jobs():

    return database.get_live_saved_jobs()


@app.delete("/live/saved_jobs/{job_id}")
def unsave_real_job(job_id: str):

    removed = database.remove_live_saved_job(job_id)

    if not removed:
        raise HTTPException(
            status_code=404,
            detail="Saved job not found"
        )

    return {
        "message": "Job unsaved"
    }


# Application tracking
@app.post("/live/applications/{job_id}")
def add_real_application(job_id: str):

    recorded = database.add_live_application(job_id)

    if not recorded:
        raise HTTPException(
            status_code=404,
            detail="Save the job before tracking it"
        )

    return {
        "message": "Application recorded"
    }


@app.get("/live/applications")
def get_real_applications():

    return database.get_live_applications()


@app.patch("/live/applications/{job_id}")
def update_real_application(job_id: str, status: str):

    allowed = {
        "Applied",
        "Interviewing",
        "Offered",
        "Rejected"
    }

    if status not in allowed:
        raise HTTPException(
            status_code=400,
            detail="Invalid application status"
        )

    updated = database.update_live_application_status(
        job_id,
        status
    )

    if not updated:
        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    return {
        "message": "Status updated",
        "status": status
    }


@app.patch("/live/applications/{job_id}/archive")
def archive_real_application(job_id: str):

    updated = database.set_live_application_archived(
        job_id,
        True
    )

    if not updated:
        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    return {
        "message": "Application archived"
    }


@app.patch("/live/applications/{job_id}/restore")
def restore_real_application(job_id: str):

    updated = database.set_live_application_archived(
        job_id,
        False
    )

    if not updated:
        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    return {
        "message": "Application restored"
    }