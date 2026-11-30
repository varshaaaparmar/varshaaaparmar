
import json
import os
import urllib.request
import html
from datetime import datetime, timedelta, timezone

USERNAME = "varshaaaparmar"
TOKEN = os.environ["PROFILE_TOKEN"]

API_URL = "https://api.github.com/graphql"

query = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    name
    login
    followers(first: 1) {
      totalCount
    }
    repositories(
      first: 100
      ownerAffiliations: OWNER
      privacy: PUBLIC
    ) {
      totalCount
      nodes {
        stargazerCount
      }
    }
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

now = datetime.now(timezone.utc)
start = now - timedelta(days=365)

payload = {
    "query": query,
    "variables": {
        "login": USERNAME,
        "from": start.isoformat(),
        "to": now.isoformat()
    }
}

request = urllib.request.Request(
    API_URL,
    data=json.dumps(payload).encode("utf-8"),
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json"
    },
    method="POST"
)

with urllib.request.urlopen(request) as response:
    result = json.loads(response.read())

if "errors" in result:
    raise RuntimeError(json.dumps(result["errors"]))

user = result["data"]["user"]

if user is None:
    raise RuntimeError("GitHub user not found.")

calendar = user["contributionsCollection"]["contributionCalendar"]
weeks = calendar["weeks"]

total = calendar["totalContributions"]
followers = user["followers"]["totalCount"]

repositories = user["repositories"]
repo_count = repositories["totalCount"]

stars = sum(
    repo["stargazerCount"]
    for repo in repositories["nodes"]
)

os.makedirs("dist", exist_ok=True)

# -----------------------------
# CONTRIBUTION ACTIVITY GRAPH
# -----------------------------

colors = {
    "NONE": "#161b22",
    "FIRST_QUARTILE": "#312e81",
    "SECOND_QUARTILE": "#4338ca",
    "THIRD_QUARTILE": "#6d28d9",
    "FOURTH_QUARTILE": "#a78bfa"
}

cell = 12
gap = 4
step = cell + gap

width = 900
height = 175

svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" '
    f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
    '<rect width="100%" height="100%" rx="14" fill="#0d1117"/>',
    '<text x="20" y="28" fill="#c4b5fd" '
    'font-size="17" font-family="Arial" font-weight="bold">'
    f'{total:,} contributions in the last year</text>'
]

for week_index, week in enumerate(weeks):
    for day in week["contributionDays"]:
        weekday = datetime.strptime(
            day["date"], "%Y-%m-%d"
        ).weekday()

        x = 20 + week_index * step
        y = 48 + weekday * step

        color = colors[day["contributionLevel"]]

        svg.append(
            f'<rect x="{x}" y="{y}" width="{cell}" '
            f'height="{cell}" rx="3" fill="{color}">'
            f'<title>{day["date"]}: '
            f'{day["contributionCount"]} contributions</title>'
            f'</rect>'
        )

svg.append(
    '<text x="20" y="158" fill="#8b949e" '
    'font-size="11" font-family="Arial">'
    'Less activity</text>'
)

for i, color in enumerate(colors.values()):
    svg.append(
        f'<rect x="{110 + i * 20}" y="149" '
        f'width="12" height="12" rx="2" fill="{color}"/>'
    )

svg.append(
    '<text x="230" y="158" fill="#8b949e" '
    'font-size="11" font-family="Arial">'
    'More activity</text>'
)

svg.append("</svg>")

with open("dist/contribution-activity.svg", "w") as file:
    file.write("\n".join(svg))


# -----------------------------
# DEVELOPER TROPHY CARD
# -----------------------------

safe_name = html.escape(user["name"] or USERNAME)

stats = [
    ("CONTRIBUTIONS", f"{total:,}"),
    ("PUBLIC REPOS", f"{repo_count:,}"),
    ("TOTAL STARS", f"{stars:,}"),
    ("FOLLOWERS", f"{followers:,}")
]

svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" '
    'width="900" height="230" viewBox="0 0 900 230">',
    '<rect width="900" height="230" rx="16" fill="#0d1117"/>',
    '<text x="28" y="40" fill="#c4b5fd" '
    'font-size="22" font-family="Arial" font-weight="bold">'
    f'{safe_name} | Developer Statistics</text>',
    '<text x="28" y="65" fill="#8b949e" '
    'font-size="12" font-family="Arial">'
    'A snapshot of public GitHub activity</text>'
]

for i, (label, value) in enumerate(stats):
    x = 28 + i * 218

    svg.extend([
        f'<rect x="{x}" y="92" width="200" height="105" '
        'rx="12" fill="#161b22" stroke="#4338ca"/>',
        f'<text x="{x + 16}" y="132" fill="#a78bfa" '
        'font-size="13" font-family="Arial">'
        f'{label}</text>',
        f'<text x="{x + 16}" y="169" fill="#ffffff" '
        'font-size="27" font-family="Arial" font-weight="bold">'
        f'{value}</text>'
    ])

svg.append(
    '<text x="28" y="218" fill="#8b949e" '
    'font-size="10" font-family="Arial">'
    'Generated automatically from GitHub GraphQL data'
    '</text>'
)

svg.append("</svg>")

with open("dist/developer-trophies.svg", "w") as file:
    file.write("\n".join(svg))

print("Profile graphics generated successfully!")
