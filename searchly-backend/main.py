from ai.career_routes import router as career_router

import json
import logging
import re
import time

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from urllib.request import Request, urlopen

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl

import data.database as database

from resume.resume_routes import router as resume_router
from resume.resume_ai_routes import router as resume_ai_router
from resume.resume_builder import router as resume_builder_router

from resume.skills import extract_skills
from jobs.job_requirements import extract_requirements
from jobs.jobmatcher import match_jobs

from jobs.himalayas import get_himalayas_jobs
from jobs.adzuna import get_adzuna_jobs

from jobs.early_career import (
    classify_job,
    industry_for,
    matches_level,
    discovery_order,
    graduate_priority
)

from ai.agent_search import (
    AgentSearchRequest,
    recommend_agent_jobs
)

from ai.agent_ai import enhance_agent_jobs


app = FastAPI(title="Searchly API")

from auth.routes import router as auth_router, AuthMiddleware
app.include_router(auth_router)
app.add_middleware(AuthMiddleware)

app.include_router(resume_router)
app.include_router(resume_ai_router)
app.include_router(resume_builder_router)
app.include_router(career_router)
from ai.career_upgrade import router as career_upgrade_router
app.include_router(career_upgrade_router)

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
    job_type: str = "all",
    allow_unknown: bool = True,
    allow_serp: bool = True,
    include_remote: bool = False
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

    from jobs.search import search_jobs

    return search_jobs(
        search=search,
        limit=limit,
        career_level=career_level,
        order=order,
        location=location,
        page=page,
        miles=miles,
        salary_min=salary_min,
        work_mode=work_mode,
        days=days,
        job_type=job_type,
        allow_unknown=allow_unknown and (bool(search) or work_mode == "Remote"),
        allow_serp=allow_serp,
        include_remote=include_remote
    )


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

    is_jooble = (
        job.id.startswith("jooble-")
        and job.url.scheme == "https"
        and (
            host == "jooble.org"
            or host.endswith(".jooble.org")
        )
    )

    is_usajobs = (
        job.id.startswith("usajobs-")
        and job.url.scheme == "https"
        and (
            host == "usajobs.gov"
            or host.endswith(".usajobs.gov")
        )
    )

    is_serp = (
        job.id.startswith("serpapi-")
        and job.url.scheme == "https"
    )

    if not (
        is_remotive
        or is_himalayas
        or is_adzuna
        or is_jooble
        or is_usajobs
        or is_serp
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