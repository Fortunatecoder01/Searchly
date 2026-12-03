
import os
import json

from urllib.request import urlopen
from urllib.parse import urlencode

params = {
    "app_id": os.getenv("ADZUNA_APP_ID"),
    "app_key": os.getenv("ADZUNA_APP_KEY"),
    "results_per_page": 10,
    "what": "entry level accountant"
}

url = (
    "https://api.adzuna.com/v1/api/jobs/us/search/1?"
    + urlencode(params)
)

with urlopen(url, timeout=20) as response:
    data = json.load(response)

print("Total jobs:", data.get("count", 0))

for job in data.get("results", []):
    print("--------------------")
    print("Title:", job.get("title"))
    print("Company:", job.get("company", {}).get("display_name"))
    print("Location:", job.get("location", {}).get("display_name"))
