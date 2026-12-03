
import hashlib
import json
import logging
import os
import re
import sqlite3
import threading
import time

from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from resume.skills import extract_skills
from jobs.job_requirements import extract_requirements
from jobs.early_career import classify_job, industry_for, plain_text


logger = logging.getLogger(__name__)

lock = threading.Lock()
cooldowns = {}

# Store API usage outside the Git repository
usage_path = Path.home() / ".cache" / "searchly" / "usage.sqlite3"


class ProviderError(Exception):
    pass


def available(source):

    with lock:
        return time.time() >= cooldowns.get(source, 0)


def request_json(source, url, headers=None, payload=None):

    if not available(source):
        raise ProviderError(f"{source} is temporarily paused")

    request = Request(
        url,
        data=(
            json.dumps(payload).encode("utf-8")
            if payload is not None else None
        ),
        headers={
            "Accept": "application/json",
            "User-Agent": "Searchly/1.0",
            **(headers or {})
        }
    )

    try:

        with urlopen(request, timeout=12) as response:
            data = json.load(response)

        if not isinstance(data, dict):
            raise ProviderError("Invalid provider response")

        return data

    except HTTPError as error:

        # Never log URLs containing API keys
        logger.warning(
            "%s returned HTTP %s",
            source,
            error.code
        )

        if error.code in {401, 403, 429}:

            with lock:
                cooldowns[source] = (
                    time.time() + 3600
                )

        raise ProviderError(
            f"{source} request failed"
        ) from None

    except Exception as error:

        logger.warning(
            "%s error: %s",
            source,
            type(error).__name__
        )

        raise ProviderError(
            f"{source} request failed"
        ) from None


def valid_url(value):

    try:
        url = urlsplit(str(value or ""))

        return bool(
            url.scheme == "https"
            and url.hostname
            and not url.username
            and not url.password
        )

    except ValueError:
        return False


def job_id(source, value):

    return (
        source.lower()
        + "-"
        + hashlib.sha256(
            str(value).encode()
        ).hexdigest()[:32]
    )


def detect_work_mode(title, description, location):

    text = f"{title} {location}".lower()
    description = description.lower()

    if re.search(
        r"\bhybrid\b",
        text
    ) or re.search(
        r"\bhybrid (?:role|position|schedule|work)\b",
        description
    ):
        return "Hybrid"

    if re.search(
        r"\b(remote|work from home|fully remote)\b",
        text
    ) or re.search(
        r"\b(?:fully remote|100% remote|remote position|remote role)\b",
        description
    ):
        return "Remote"

    if re.search(
        r"\b(on[ -]site|in[ -]person)\b",
        text
    ):
        return "On-site"

    return "Not specified"


def annual_salary(value):

    # Only use explicitly annual USD salaries
    text = str(value or "").lower()

    if not re.search(
        r"\b(year|yearly|annual|annually|annum)\b|/yr\b",
        text
    ):
        return None

    if not re.search(r"\$|\busd\b", text):
        return None

    matches = re.findall(
        r"(?<!\w)(\d[\d,]*(?:\.\d+)?)\s*(k)?\b",
        text
    )

    amounts = []

    for amount, thousands in matches:

        number = float(amount.replace(",", ""))

        if thousands:
            number *= 1000

        if number >= 1000:
            amounts.append(number)

    return min(amounts) if amounts else None


def normalize_job(
    source,
    identifier,
    title,
    company,
    location,
    url,
    description="",
    salary="",
    employment="",
    published="",
    category="",
    work_mode="",
    annual_min=None,
    extra=None
):

    if not title or not valid_url(url):
        return None

    description = plain_text(
        description or ""
    )

    job = {
        "id": job_id(
            source,
            identifier or url
        ),

        "title": str(title),

        "company": str(
            company or "Not specified"
        ),

        "location": str(
            location or "Not specified"
        ),

        "url": url,

        "source": source,

        "source_url": {
            "Jooble": "https://jooble.org",
            "USAJOBS": "https://www.usajobs.gov",
            "SerpApi": "https://serpapi.com"
        }[source],

        "category": category,

        "salary": str(salary or ""),

        "salary_min": (
            annual_min
            if annual_min is not None
            else annual_salary(salary)
        ),

        "job_type": str(employment or ""),

        "work_mode": (
            work_mode
            or detect_work_mode(
                str(title),
                description,
                str(location)
            )
        ),

        "published": published,

        "description": description[:18000],

        "description_preview": description[:350],

        "skills": extract_skills(description),

        **extract_requirements(description),

        **classify_job(
            title,
            description,
            job_type=employment
        ),

        **(extra or {})
    }

    job["industry"] = industry_for(job)

    return job


# Jooble
def get_jooble_jobs(
    search="",
    location="",
    page=1,
    miles=25
):

    key = os.getenv("JOOBLE_API_KEY")

    if not key:
        return []

    payload = {
        "keywords": search or "entry level",
        "location": location or "United States",
        "page": str(page),
        "ResultOnPage": 50
    }

    if location and miles:

        # Jooble accepts specific kilometer values.
        # Use the nearest supported value not exceeding
        # the requested radius by more than rounding.
        allowed = [0, 4, 8, 16, 26, 40, 80]

        km = miles * 1.609344

        radius = max(
            value for value in allowed
            if value <= km + 0.1
        )

        payload["radius"] = str(radius)

    data = request_json(
        "Jooble",
        f"https://jooble.org/api/{key}",
        headers={
            "Content-Type": "application/json"
        },
        payload=payload
    )

    if not isinstance(data.get("jobs"), list):
        raise ProviderError("Invalid Jooble results")

    results = []

    for item in data["jobs"]:

        job = normalize_job(
            source="Jooble",
            identifier=item.get("id"),
            title=item.get("title"),
            company=item.get("company"),
            location=item.get("location"),
            url=item.get("link"),
            description=item.get("snippet"),
            salary=item.get("salary"),
            employment=item.get("type"),

            # Jooble provides the last update date,
            # not necessarily the original posting date.
            published="",

            extra={
                "updated": item.get("updated") or "",
                "location_note": (
                    "Provider-based location match"
                    if location else ""
                )
            }
        )

        if job:
            results.append(job)

    return results


# USAJOBS
def get_usajobs(
    search="",
    location="",
    page=1,
    miles=25,
    career_level="graduate",
    work_mode="all"
):

    key = os.getenv("USAJOBS_API_KEY")
    email = os.getenv("USAJOBS_EMAIL")

    if not key or not email:
        return []

    params = {
        "ResultsPerPage": 50,
        "Page": page,
        "HiringPath": (
            "public;student"
            if career_level == "internship"
            else "public;graduates"
        ),
        "fields": "all"
    }

    if search:
        params["Keyword"] = search

    if location:

        params["LocationName"] = location
        params["Radius"] = miles or 25

    if work_mode == "Remote":
        params["RemoteIndicator"] = "true"

    data = request_json(
        "USAJOBS",

        "https://data.usajobs.gov/api/search?"
        + urlencode(params),

        headers={
            "Host": "data.usajobs.gov",
            "User-Agent": email,
            "Authorization-Key": key
        }
    )

    search_result = data.get("SearchResult")

    if not isinstance(search_result, dict):
        raise ProviderError("Invalid USAJOBS results")

    results = []

    for item in search_result.get(
        "SearchResultItems", []
    ):

        info = item.get(
            "MatchedObjectDescriptor", {}
        )

        user_details = (
            info.get("UserArea", {})
            .get("Details", {})
        )

        locations = [
            entry.get("LocationName", "")
            for entry in info.get(
                "PositionLocation", []
            )
            if entry.get("LocationName")
        ]

        description_parts = [

            info.get("QualificationSummary") or "",

            user_details.get("JobSummary") or "",

            user_details.get("Education") or ""
        ]

        duties = user_details.get(
            "MajorDuties", []
        )

        if isinstance(duties, list):
            description_parts.extend(
                str(value) for value in duties
            )

        description = "\n".join(
            str(value)
            for value in description_parts
            if value
        )

        salary = ""
        annual_min = None

        for pay in info.get(
            "PositionRemuneration", []
        ):

            try:

                low = float(
                    pay["MinimumRange"]
                )

                high = float(
                    pay["MaximumRange"]
                )

            except (ValueError, TypeError, KeyError):
                continue

            interval = pay.get(
                "RateIntervalCode"
            )

            if interval == "PA":

                salary = (
                    f"${low:,.0f} - "
                    f"${high:,.0f}/year"
                )

                annual_min = low

            elif interval == "PH":

                salary = (
                    f"${low:,.2f} - "
                    f"${high:,.2f}/hour"
                )

            else:
                continue

            break

        schedules = info.get(
            "PositionSchedule", []
        )

        employment = (
            schedules[0].get("Name", "")
            if schedules else ""
        )

        categories = info.get(
            "JobCategory", []
        )

        category = (
            categories[0].get("Name", "")
            if categories else ""
        )

        remote = user_details.get(
            "RemoteIndicator",
            info.get("RemoteIndicator")
        )

        job = normalize_job(
            source="USAJOBS",

            identifier=info.get(
                "PositionID"
            ) or item.get("MatchedObjectId"),

            title=info.get("PositionTitle"),

            company=info.get(
                "OrganizationName"
            ),

            location=(
                f"Multiple locations ({len(set(locations))})"
                if len(set(locations)) > 3
                else ", ".join(dict.fromkeys(locations))
                or info.get("PositionLocationDisplay")
            ),

            url=info.get("PositionURI"),

            description=description,

            salary=salary,

            annual_min=annual_min,

            employment=employment,

            category=category,

            published=info.get(
                "PublicationStartDate"
            ) or "",

            work_mode=(
                "Remote"
                if remote is True
                or str(remote).lower() == "true"
                else ""
            ),

            extra={
                "all_locations": list(dict.fromkeys(locations)),
                "eligibility_note": (
                    "Check the federal hiring path, "
                    "citizenship, education and "
                    "specialized experience requirements."
                )
            }
        )

        if job:
            results.append(job)

    return results


# Limit paid or quota-sensitive SerpApi requests.
# The counters survive backend restarts.
def reserve_serp_request():

    day = datetime.now(
        timezone.utc
    ).strftime("%Y-%m-%d")

    month = day[:7]

    usage_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    try:

        with sqlite3.connect(
            usage_path,
            timeout=5
        ) as db:

            db.execute("""
                CREATE TABLE IF NOT EXISTS usage (
                    day TEXT PRIMARY KEY,
                    calls INTEGER NOT NULL
                )
            """)

            db.execute("BEGIN IMMEDIATE")

            daily = db.execute(
                "SELECT calls FROM usage WHERE day=?",
                (day,)
            ).fetchone()

            monthly = db.execute(
                """
                SELECT COALESCE(SUM(calls), 0)
                FROM usage
                WHERE day LIKE ?
                """,
                (month + "%",)
            ).fetchone()[0]

            if (
                (daily and daily[0] >= 8)
                or monthly >= 240
            ):
                return False

            db.execute(
                """
                INSERT INTO usage(day, calls)
                VALUES (?, 1)
                ON CONFLICT(day)
                DO UPDATE SET calls = calls + 1
                """,
                (day,)
            )

            return True

    except sqlite3.Error:

        logger.warning(
            "SerpApi usage counter unavailable"
        )

        return False


def relative_date(value):

    text = str(value or "").lower()

    now = datetime.now(
        timezone.utc
    )

    if text in {"today", "just posted"}:
        return now.isoformat()

    match = re.search(
        r"(\d+)\s+(hour|day|week|month)s?\s+ago",
        text
    )

    if not match:
        return ""

    count = int(match.group(1))
    unit = match.group(2)

    hours = {
        "hour": 1,
        "day": 24,
        "week": 168,
        "month": 720
    }[unit]

    return (
        now - timedelta(hours=count * hours)
    ).isoformat()


# Google Jobs through SerpApi
def get_serp_jobs(
    search="",
    location="",
    miles=25,
    work_mode="all"
):

    key = os.getenv("SERPAPI_API_KEY")

    if not key or not available("SerpApi"):
        return []

    if not reserve_serp_request():
        return []

    query = search or "entry level jobs"

    if work_mode == "Remote":
        query += " remote"

    params = {
        "engine": "google_jobs",
        "q": query,
        "gl": "us",
        "hl": "en",
        "api_key": key
    }

    if location:

        params["location"] = location

        if miles:
            params["lrad"] = round(
                miles * 1.609344
            )

    data = request_json(
        "SerpApi",

        "https://serpapi.com/search.json?"
        + urlencode(params)
    )

    if data.get("error"):

        logger.warning(
            "SerpApi returned a search error"
        )

        with lock:
            cooldowns["SerpApi"] = (
                time.time() + 600
            )

        raise ProviderError(
            "SerpApi search unavailable"
        )

    results = []

    for item in data.get(
        "jobs_results", []
    ):

        options = item.get(
            "apply_options", []
        )

        url = next(
            (
                option.get("link")
                for option in options
                if valid_url(option.get("link"))
            ),
            ""
        )

        if not url:
            continue

        details = item.get(
            "detected_extensions", {}
        )

        description = item.get(
            "description"
        ) or ""

        for section in item.get(
            "job_highlights", []
        ):

            description += (
                "\n"
                + str(section.get("title", ""))
                + "\n"
                + "\n".join(
                    str(value)
                    for value in section.get(
                        "items", []
                    )
                )
            )

        job = normalize_job(
            source="SerpApi",

            identifier=item.get("job_id"),

            title=item.get("title"),

            company=item.get("company_name"),

            location=item.get("location"),

            url=url,

            description=description,

            salary=details.get("salary"),

            employment=details.get(
                "schedule_type"
            ),

            published=relative_date(
                details.get("posted_at")
            ),

            work_mode=(
                "Remote"
                if details.get("work_from_home")
                is True
                else ""
            ),

            extra={
                "original_source": item.get("via", ""),

                "location_note": (
                    "Google Jobs approximate radius; "
                    "verify the listed job location."
                    if location else ""
                )
            }
        )

        if job:
            results.append(job)

    return results
