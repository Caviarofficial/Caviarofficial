"""Render the profile's two GitHub stats cards from GitHub's API."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

ACCOUNT = "Caviarofficial"
ASSETS = Path(__file__).resolve().parents[1] / "assets"
SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)


def query(graphql, **variables):
    args = ["gh", "api", "graphql", "-f", f"query={graphql}", "-f", f"login={ACCOUNT}"]
    for name, value in variables.items():
        args += ["-f", f"{name}={value}"]
    response = json.loads(subprocess.check_output(args, text=True, encoding="utf-8"))
    if response.get("errors"):
        raise RuntimeError(response["errors"])
    return response["data"]["user"]


def count_stars():
    total = 0
    cursor = {}
    while True:
        page = query("""
            query($login: String!, $after: String) {
              user(login: $login) {
                repositories(first: 100, after: $after, privacy: PUBLIC,
                             ownerAffiliations: OWNER, isFork: false) {
                  nodes { stargazerCount }
                  pageInfo { hasNextPage endCursor }
                }
              }
            }
        """, **cursor)["repositories"]
        total += sum(repo["stargazerCount"] for repo in page["nodes"])
        if not page["pageInfo"]["hasNextPage"]:
            return total
        cursor = {"after": page["pageInfo"]["endCursor"]}


def count_commits(years):
    now = datetime.now(timezone.utc)
    total = 0
    for year in years:
        start = datetime(year, 1, 1, tzinfo=timezone.utc)
        end = min(now, datetime(year, 12, 31, 23, 59, 59, tzinfo=timezone.utc))
        user = query("""
            query($login: String!, $from: DateTime!, $to: DateTime!) {
              user(login: $login) {
                contributionsCollection(from: $from, to: $to) {
                  totalCommitContributions
                }
              }
            }
        """, **{"from": start.isoformat(), "to": end.isoformat(timespec="seconds")})
        total += user["contributionsCollection"]["totalCommitContributions"]
    return total



def count_pull_requests(public_total, token):
    if not token:
        return public_total + int(os.environ.get("PRIVATE_PR_COUNT") or "0")

    args = [
        "gh", "api", "graphql", "-f",
        "query={viewer{login pullRequests(first:1){totalCount}}}",
    ]
    try:
        result = subprocess.run(
            args, env={**os.environ, "GH_TOKEN": token},
            capture_output=True, text=True, check=True, timeout=30,
        )
        response = json.loads(result.stdout)
        viewer = response["data"]["viewer"]
        total = viewer["pullRequests"]["totalCount"]
        if response.get("errors") or viewer["login"].casefold() != ACCOUNT.casefold():
            raise ValueError
        if not isinstance(total, int) or total < public_total:
            raise ValueError
    except (subprocess.SubprocessError, OSError, KeyError, TypeError, ValueError):
        raise RuntimeError("The dedicated PR credential could not read the account total.") from None

    if total < public_total + int(os.environ.get("PRIVATE_PR_COUNT") or "0"):
        raise RuntimeError("The dedicated PR credential sees fewer PRs than the existing count.")
    print("Using the authenticated GitHub PR total.")
    return total


def counts():
    private_token = os.environ.pop("PRIVATE_PR_TOKEN", "")
    user = query("""
        query($login: String!) {
          user(login: $login) {
            contributionsCollection { contributionYears }
            pullRequests(first: 1) { totalCount }
            issues(first: 1) { totalCount }
            repositoriesContributedTo(first: 1, includeUserRepositories: true, privacy: PUBLIC,
                                      contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]) {
              totalCount
            }
          }
        }
    """)
    return {
        "Total Stars:": count_stars(),
        "Total Commits:": count_commits(user["contributionsCollection"]["contributionYears"]),
        "Total PRs:": count_pull_requests(user["pullRequests"]["totalCount"], private_token),
        "Total Issues:": user["issues"]["totalCount"],
        "Contributed to:": user["repositoriesContributedTo"]["totalCount"],
    }


def render(path, stats):
    tree = ET.parse(path)
    text = list(tree.iter(f"{{{SVG_NS}}}text"))
    for label, count in stats.items():
        title, = (item for item in text if item.text == label)
        value, = (
            item for item in text
            if item is not title and item.get("y") == title.get("y")
        )
        value.text = str(count)
    return ET.tostring(tree.getroot(), encoding="unicode") + "\n"


def main():
    stats = counts()
    paths = [ASSETS / f"github-stats-{theme}.svg" for theme in ("light", "dark")]
    cards = [(path, render(path, stats)) for path in paths]
    for path, card in cards:
        if path.read_text(encoding="utf-8") != card:
            path.write_text(card, encoding="utf-8")
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
