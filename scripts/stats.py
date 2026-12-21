"""Build a self-hosted stats strip and export the same calendar for the robot."""
import json
import subprocess
import sys
from pathlib import Path

query = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    repositories(privacy: PUBLIC, ownerAffiliations: OWNER) { totalCount }
    contributionsCollection {
      totalPullRequestContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount } }
      }
    }
  }
}
"""
login = sys.argv[1]
response = subprocess.check_output(
    ["gh", "api", "graphql", "-f", f"login={login}", "-f", f"query={query}"]
)
user = json.loads(response)["data"]["user"]
activity = user["contributionsCollection"]
calendar = activity["contributionCalendar"]
Path("calendar.json").write_text(json.dumps(calendar))
metrics = [
    ("ON GITHUB SINCE", int(user["createdAt"][:4])),
    ("PUBLIC REPOS", user["repositories"]["totalCount"]),
    ("CONTRIBUTIONS / YR", calendar["totalContributions"]),
    ("PULL REQUESTS / YR", activity["totalPullRequestContributions"]),
    ("FOLLOWERS", user["followers"]["totalCount"]),
]
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 94" font-family="monospace" text-anchor="middle">']
for i, (label, value) in enumerate(metrics):
    svg.append(f"""<g transform="translate({i * 201} 0)">
    <rect width="196" height="94" rx="10" fill="#10273b"/>
    <text x="98" y="43" fill="#67efd0" font-size="30" font-weight="bold">{value}</text>
    <text x="98" y="72" fill="#c5d9ec" font-size="15">{label}</text></g>""")
Path("assets").mkdir(exist_ok=True)
Path("assets/stats.svg").write_text("\n".join(svg + ["</svg>"]))
