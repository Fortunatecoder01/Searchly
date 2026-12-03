
import logging
import os
import re

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta

from fastapi import HTTPException

from jobs.adzuna import get_adzuna_jobs
from jobs.himalayas import get_himalayas_jobs

from jobs.providers import (
    get_jooble_jobs,
    get_usajobs,
    get_serp_jobs,
    annual_salary,
    available
)

from jobs.early_career import (
    industry_for,
    graduate_priority,
    discovery_order,
    plain_text
)


logger = logging.getLogger(__name__)

# Shared across searches to limit concurrent provider calls
provider_pool = ThreadPoolExecutor(
    max_workers=12
)


def normalized(value):

    return re.sub(
        r"[\W_]+",
        " ",
        str(value or "").casefold()
    ).strip()


def job_text(job):

    return plain_text(
        job.get("description")
        or job.get("description_preview")
        or ""
    )


def employment_type(job):

    value = normalized(
        job.get("job_type")
    )

    if value in {
        "full time", "fulltime"
    }:
        return "full_time"

    if value in {
        "part time", "parttime"
    }:
        return "part_time"

    if value in {
        "contract", "contractor"
    }:
        return "contract"

    return value.replace(" ", "_")


def work_study(job):

    text = (
        str(job.get("title", ""))
        + " "
        + job_text(job)
    )

    return bool(re.search(
        r"\bwork[ -]?study\b"
        r"|\bfederal work study\b"
        r"|\bstudent employees only\b",
        text,
        re.I
    ))


def posted_recently(job, days):

    if not days:
        return True

    value = job.get("published")

    if not value:
        return False

    try:

        date = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        if date.tzinfo is None:
            date = date.replace(
                tzinfo=timezone.utc
            )

        cutoff = datetime.now(
            timezone.utc
        ) - timedelta(days=days)

        return date >= cutoff

    except (TypeError, ValueError):
        return False


def matches_salary(job, minimum):

    if not minimum:
        return True

    value = job.get("salary_min")

    if value is None:
        value = annual_salary(
            job.get("salary")
        )

    try:
        return float(value) >= minimum

    except (TypeError, ValueError):
        return False


def matches_experience(
    job,
    level,
    allow_unknown=False
):

    actual = job.get(
        "career_level", "unknown"
    )

    if level == "all":
        return True

    if level == "graduate":

        if actual in {"early", "possible"}:
            return True

        if (
            allow_unknown
            and actual == "unknown"
        ):

            unclear = job.get(
                "unclear_experience_years"
            )

            return (
                unclear is None
                or unclear <= 2
            )

        return False

    return actual == level


# Avoid matches based only on generic words such
# as "assistant" or "entry level".
def relevance(job, search):

    if not search.strip():
        return 1

    ignored = {
        "entry", "level", "junior",
        "graduate", "jobs", "job",
        "the", "and", "for", "of",
        "assistant", "associate"
    }

    tokens = set(
        normalized(search).split()
    ) - ignored

    if not tokens:
        return 1

    title = normalized(
        job.get("title")
    )

    description = normalized(
        job_text(job)
    )

    company = normalized(
        job.get("company")
    )

    title_words = set(title.split())

    other_words = set(
        (
            company + " " + description
        ).split()
    )

    title_hits = len(
        tokens & title_words
    )

    other_hits = len(
        tokens & other_words
    )

    if not title_hits and not other_hits:
        return 0

    score = (
        4 * title_hits
        + other_hits
    )

    phrase = normalized(search)

    if phrase and phrase in title:
        score += 5

    return score


def select_jobs(
    jobs,
    search,
    career_level,
    salary_min,
    work_mode,
    job_type,
    days,
    allow_unknown
):

    selected = []

    seen_ids = set()
    seen_jobs = set()

    for item in jobs:

        job = dict(item)

        identifier = job.get("id")

        if (
            not identifier
            or identifier in seen_ids
        ):
            continue

        job["industry"] = industry_for(job)

        job["job_type"] = employment_type(job)

        job["graduate_priority"] = (
            graduate_priority(job)
        )

        if not job.get("work_mode"):

            job["work_mode"] = (
                "Remote"
                if job.get("source")
                in {"Himalayas", "Remotive"}
                else "Not specified"
            )

        if work_study(job):

            job["eligibility_note"] = (
                "Work-study or student-specific "
                "eligibility may be required."
            )

            if career_level != "all":
                continue

        if not matches_experience(
            job,
            career_level,
            allow_unknown
        ):
            continue

        if not matches_salary(
            job,
            salary_min
        ):
            continue

        if not posted_recently(
            job,
            days
        ):
            continue

        if (
            work_mode != "all"
            and job["work_mode"] != work_mode
        ):
            continue

        if job_type != "all":

            contract = normalized(
                job.get("contract_type")
            )

            if not (
                job["job_type"] == job_type
                or (
                    job_type == "contract"
                    and contract == "contract"
                )
            ):
                continue

        score = relevance(
            job,
            search
        )

        if not score:
            continue

        job["search_relevance"] = score

        key = tuple(
            normalized(job.get(field))
            for field in (
                "title", "company", "location"
            )
        )

        if key in seen_jobs:
            continue

        seen_ids.add(identifier)
        seen_jobs.add(key)

        selected.append(job)

    return selected


def search_jobs(
    search="",
    limit=200,
    career_level="graduate",
    order="discovery",
    location="",
    page=1,
    miles=25,
    salary_min=0,
    work_mode="all",
    days=0,
    job_type="all",
    allow_unknown=False,
    allow_serp=True,
    include_remote=False
):

    # Import here to reuse the existing Remotive service
    # without a circular import at startup.
    from main import get_remotive_jobs

    local = bool(location and miles)

    remote_only = work_mode == "Remote"

    if remote_only:
        location = ""
        local = False

    query = search.strip()

    provider_query = (
        query
        or (
            "internship"
            if career_level == "internship"
            else "entry level"
        )
    )

    if remote_only:
        provider_query = (query + " remote").strip() if query else "remote"
        if not query and career_level == "graduate":
            allow_unknown = True

    tasks = []

    def submit(name, function, *args):

        tasks.append((
            name,
            provider_pool.submit(
                function,
                *args
            )
        ))

    # One broader query per provider first
    if (
        os.getenv("ADZUNA_APP_ID")
        and os.getenv("ADZUNA_APP_KEY")
    ):

        submit(
            "Adzuna",
            get_adzuna_jobs,
            provider_query,
            location,
            page,
            miles,
            salary_min,
            days,
            job_type
        )

    if (
        os.getenv("JOOBLE_API_KEY")
        and available("Jooble")
    ):

        submit(
            "Jooble",
            get_jooble_jobs,
            provider_query,
            location,
            page,
            miles
        )

    if (
        os.getenv("USAJOBS_API_KEY")
        and os.getenv("USAJOBS_EMAIL")
        and available("USAJOBS")
    ):

        submit(
            "USAJOBS",
            get_usajobs,
            query,
            location,
            page,
            miles,
            career_level,
            work_mode
        )

    if (
        page == 1
        and work_mode in {"all", "Remote"}
        and (
            not local
            or include_remote
        )
    ):

        submit(
            "Remotive",
            get_remotive_jobs,
            query
        )

        submit(
            "Himalayas",
            get_himalayas_jobs,
            query
        )

    collected = []
    successful = 0
    failed = []

    for source, future in tasks:

        try:

            batch = future.result() or []

            successful += 1

            for item in batch:

                job = dict(item)

                if source in {
                    "Remotive", "Himalayas"
                }:

                    job["work_mode"] = "Remote"

                collected.append(job)

        except Exception as error:

            failed.append(source)

            logger.warning(
                "%s search unavailable: %s",
                source,
                type(error).__name__
            )

    def filter_results():

        return select_jobs(
            collected,
            query,
            career_level,
            salary_min,
            work_mode,
            job_type,
            days,
            allow_unknown
        )

    selected = filter_results()

    # SerpApi is a supplementary source,
    # not a mandatory request on every search.
    if (
        allow_serp
        and page == 1
        and len(selected) < 12
        and os.getenv("SERPAPI_API_KEY")
        and available("SerpApi")
    ):

        try:

            extra = get_serp_jobs(
                provider_query,
                location,
                miles,
                work_mode
            )

            collected.extend(extra)

            successful += 1

            selected = filter_results()

        except Exception as error:

            failed.append("SerpApi")

            logger.warning(
                "SerpApi fallback unavailable: %s",
                type(error).__name__
            )

    if not successful and failed:

        raise HTTPException(
            status_code=502,
            detail="Job providers are temporarily unavailable."
        )

    if failed:

        logger.info(
            "Partial results; unavailable providers: %s",
            ", ".join(failed)
        )

    if order == "newest":

        selected.sort(
            key=lambda job: (
                str(job.get("published") or ""),
                job.get("search_relevance", 0)
            ),
            reverse=True
        )

    elif query:

        selected.sort(
            key=lambda job: (
                job.get("search_relevance", 0),
                job.get("career_level")
                in {"early", "possible"},
                job.get("graduate_priority", 0)
            ),
            reverse=True
        )

    else:

        selected = discovery_order(
            selected,
            graduate_first=career_level == "graduate"
        )

        if career_level == "graduate":

            selected.sort(
                key=lambda job: (
                    job.get("graduate_priority", 0),
                    job.get("career_level")
                    in {"early", "possible"}
                ),
                reverse=True
            )

    logger.info(
        "Search collected %s listings; selected %s",
        len(collected),
        len(selected)
    )

    return selected[:limit]