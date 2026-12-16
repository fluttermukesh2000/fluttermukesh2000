#!/usr/bin/env python3
"""Fetch the last 365 days of contributions via the GitHub GraphQL API.

Reads GITHUB_TOKEN from the environment (in Actions this is the
built-in secrets.GITHUB_TOKEN; never hardcode a token). Writes
data/contributions.json as {"username", "total", "days":[{date,count,
level}]} where level is 0-4. Without a token, leaves an empty data
file in place and exits cleanly so local runs still work.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "contributions.json"
USERNAME = "fluttermukesh2000"
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
          "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
"""


def write(payload: dict) -> None:
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {DATA} ({len(payload['days'])} days, "
          f"total {payload['total']})")


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("warning: GITHUB_TOKEN not set; keeping empty contributions "
              "data (the GitHub Actions workflow provides the token)",
              file=sys.stderr)
        if not DATA.exists():
            write({"username": USERNAME, "total": 0, "days": []})
        return 0

    now = datetime.now(timezone.utc)
    variables = {
        "login": USERNAME,
        "from": (now - timedelta(days=365)).isoformat(),
        "to": now.isoformat(),
    }
    resp = requests.post(
        "https://api.github.com/graphql",
        json={"query": QUERY, "variables": variables},
        headers={"Authorization": f"Bearer {token}",
                 "User-Agent": "profile-readme-generator"},
        timeout=30,
    )
    resp.raise_for_status()
    body = resp.json()
    if body.get("errors"):
        print(f"error: GraphQL errors: {body['errors']}", file=sys.stderr)
        return 1
    calendar = (body["data"]["user"]["contributionsCollection"]
                ["contributionCalendar"])
    days = []
    for week in calendar["weeks"]:
        for day in week["contributionDays"]:
            days.append({
                "date": day["date"],
                "count": int(day["contributionCount"]),
                "level": LEVELS.get(day["contributionLevel"], 0),
            })
    days.sort(key=lambda d: d["date"])
    write({"username": USERNAME,
           "total": int(calendar["totalContributions"]),
           "days": days})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
