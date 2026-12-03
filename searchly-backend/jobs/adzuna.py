
import os
import json
import re
import logging

from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError

from resume.skills import extract_skills
from jobs.job_requirements import extract_requirements
from jobs.early_career import classify_job, industry_for


logger = logging.getLogger(__name__)


def get_salary(job):

    if str(job.get("salary_is_predicted", 0)) == "1":
        return ""

    low = job.get("salary_min")
    high = job.get("salary_max")

    if low is not None and high is not None:

        if low == high:
            return f"${low:,.0f}/year"

        return f"${low:,.0f} - ${high:,.0f}/year"

    if low is not None:
        return f"From ${low:,.0f}/year"

    if high is not None:
        return f"Up to ${high:,.0f}/year"

    return ""


def get_work_mode(title, description):

    text = f"{title} {description}".lower()

    text = re.sub(r"<[^>]*>", " ", text)

    if re.search(
        r"\b(hybrid (role|position|schedule|work|working)"
        r"|hybrid work arrangement"
        r"|work arrangement:\s*hybrid)\b",
        text
    ):
        return "Hybrid"

    if re.search(
        r"\b(fully remote|100% remote|remote position"
        r"|remote role|work from home position"
        r"|work arrangement:\s*remote)\b",
        text
    ):
        return "Remote"

    if re.search(
        r"\b(on[- ]site (role|position|work)"
        r"|fully on[- ]site|in[- ]person position"
        r"|work arrangement:\s*on[- ]site)\b",
        text
    ):
        return "On-site"

    return "Not specified"


# Convert Adzuna jobs to our format
def normalize_job(job):

    job_id = job.get("id")
    url = job.get("redirect_url")

    if not job_id or not url:
        return None

    title = job.get("title") or "Untitled job"
    description = job.get("description") or ""

    company = job.get("company") or {}
    location = job.get("location") or {}
    category = job.get("category") or {}

    job_type = job.get("contract_time") or ""
    contract = job.get("contract_type") or ""

    predicted = str(
        job.get("salary_is_predicted", 0)
    ) == "1"

    result = {
        "id": f"adzuna-{job_id}",
        "title": title,
        "company": company.get("display_name") or "Unknown",
        "location": location.get("display_name") or "United States",
        "category": category.get("label") or "Other",
        "salary": get_salary(job),

        "salary_min": (
            None if predicted else job.get("salary_min")
        ),

        "salary_max": (
            None if predicted else job.get("salary_max")
        ),

        "job_type": job_type,
        "contract_type": contract,

        "work_mode": get_work_mode(
            title,
            description
        ),

        "seniority": [],
        "published": job.get("created") or "",
        "url": url,
        "source": "Adzuna",
        "source_url": "https://www.adzuna.com",
        "description": description,
        "description_preview": description,
        "skills": extract_skills(description),

        "latitude": job.get("latitude"),
        "longitude": job.get("longitude"),

        **extract_requirements(description),

        **classify_job(
            title,
            description,
            job_type=job_type
        )
    }

    result["industry"] = industry_for(result)

    return result


# Search for jobs
def get_adzuna_jobs(
    search="",
    location="",
    page=1,
    miles=25,
    salary_min=0,
    days=0,
    job_type="all"
):

    app_id = os.getenv("ADZUNA_APP_ID")
    app_key = os.getenv("ADZUNA_APP_KEY")

    if not app_id or not app_key:
        raise RuntimeError("Missing Adzuna credentials")

    params = {
        "app_id": app_id,
        "app_key": app_key,
        "results_per_page": 50,
        "what": search.strip() or "entry level",
        "content-type": "application/json"
    }

    if location.strip() and miles > 0:

        params["where"] = location.strip()

        # Adzuna uses kilometers
        params["distance"] = round(miles * 1.609344)

    if salary_min > 0:
        params["salary_min"] = salary_min

    if days > 0:
        params["max_days_old"] = days

    if job_type in {
        "full_time",
        "part_time",
        "contract"
    }:
        params[job_type] = "1"

    page = max(1, int(page))

    url = (
        f"https://api.adzuna.com/v1/api/jobs/us/search/{page}?"
        + urlencode(params)
    )

    try:

        request = Request(
            url,
            headers={
                "Accept": "application/json"
            }
        )

        with urlopen(request, timeout=20) as response:
            data = json.load(response)

        jobs = []

        for item in data.get("results", []):

            job = normalize_job(item)

            if job:

                if salary_min > 0:

                    pay = job.get("salary_min")

                    if pay is None or pay < salary_min:
                        continue

                jobs.append(job)

        logger.info(
            "Adzuna returned %s jobs",
            len(jobs)
        )

        return jobs

    except HTTPError as error:

        logger.warning(
            "Adzuna HTTP error: %s",
            error.code
        )

        if error.code == 429:
            raise RuntimeError("Adzuna API limit reached") from None

        raise RuntimeError(
            f"Adzuna request failed ({error.code})"
        ) from None

    except Exception as error:

        logger.warning(
            "Adzuna error: %s",
            type(error).__name__
        )

        raise RuntimeError(
            "Unable to retrieve Adzuna jobs"
        ) from None