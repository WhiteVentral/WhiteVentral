import csv
import json
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen


OWNER = "WhiteVentral"
EXTRA_REPOSITORIES = ("0xiaoFu0/Video-TED",)
HISTORY_DAYS = 30
OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "project-stars.svg"


def get_github(path):
    request = Request(
        f"https://api.github.com{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2026-03-10",
            "User-Agent": "github-profile-project-stars",
        },
    )
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def tracked_repositories():
    repositories = {}
    page = 1
    while True:
        batch = get_github(f"/users/{OWNER}/repos?type=owner&per_page=100&page={page}")
        repositories.update((repo["id"], repo) for repo in batch)
        if len(batch) < 100:
            break
        page += 1

    for name in EXTRA_REPOSITORIES:
        repo = get_github(f"/repos/{name}")
        repositories[repo["id"]] = repo
    return repositories.values()


def collect_stars(repositories, dates):
    daily = dict.fromkeys(dates, 0)
    total = 0
    for repo in repositories:
        count = repo["stargazers_count"]
        total += count
        if count == 0:
            continue

        weeks = get_github(f"/repos/{repo['full_name']}/stargazers/history?per_page=6")
        for week in weeks:
            first_day = datetime.fromtimestamp(week["week"], timezone.utc).date()
            for offset, stars in enumerate(week["days"]):
                day = first_day + timedelta(days=offset)
                if day in daily:
                    daily[day] += stars
    return total, daily


def render_card(total, daily, repository_count):
    days = list(daily.items())
    latest_day, today = days[-1]
    maximum = max(daily.values())
    ceiling = max(3, ((maximum + 2) // 3) * 3)
    plot_start, plot_end = 72, 679
    plot_top, plot_bottom = 227, 285
    plot_height = plot_bottom - plot_top
    step = (plot_end - plot_start) / len(days)
    bar_width = 11
    daily_text = ", ".join(f"{day:%Y-%m-%d}: {count}" for day, count in days)
    description = escape(
        f"{total:,} current stars across {repository_count} public repositories. "
        f"{today:,} stars so far today. Daily counts: {daily_text}."
    )

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 358" '
        'width="720" height="358" role="img" aria-labelledby="title description">',
        '<title id="title">GitHub Project Stars</title>',
        f'<desc id="description">{description}</desc>',
        '<defs>',
        '<linearGradient id="background" x1="0" y1="1" x2="1" y2="0">'
        '<stop stop-color="#11141d"/><stop offset="0.65" stop-color="#171b2a"/>'
        '<stop offset="1" stop-color="#222641"/></linearGradient>',
        '<linearGradient id="today-bar" x1="0" y1="0" x2="0" y2="1">'
        '<stop stop-color="#dfddff"/><stop offset="1" stop-color="#9389f8"/></linearGradient>',
        '</defs>',
        '<rect x="0.5" y="0.5" width="719" height="357" rx="20" '
        'fill="url(#background)" stroke="#343a52"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
        '<rect x="32" y="23" width="34" height="34" rx="10" fill="#2b3050" stroke="#414668"/>',
        '<path d="M49 30l2.8 5.7 6.3.9-4.6 4.4 1.1 6.3-5.6-3-5.6 3 1.1-6.3'
        '-4.6-4.4 6.3-.9z" fill="#cecbff"/>',
        '<text x="79" y="47" fill="#f6f5ff" font-size="20" font-weight="700">Project Stars</text>',
        f'<text x="688" y="45" fill="#b5bdd6" font-size="13" text-anchor="end">'
        f'{repository_count} public repositories</text>',
        '<text x="32" y="93" fill="#b5bdd6" font-size="14">Total stars</text>',
        f'<text x="28" y="151" fill="#f6f5ff" font-size="63" font-weight="700" '
        f'letter-spacing="-2">{total:,}</text>',
        '<rect x="492" y="78" width="196" height="78" rx="14" fill="#2b2f53" stroke="#444970"/>',
        '<text x="510" y="103" fill="#cac7ed" font-size="13">Today so far</text>',
        f'<text x="508" y="139" fill="#dfddff" font-size="32" font-weight="700" '
        f'letter-spacing="-0.6">+{today:,}</text>',
        '<rect x="22" y="176" width="676" height="146" rx="14" fill="#141823" stroke="#2c3247"/>',
        '<text x="39" y="201" fill="#f6f5ff" font-size="14" font-weight="700">Daily stars</text>',
        '<text x="679" y="201" fill="#b5bdd6" font-size="12" text-anchor="end">Last 30 days</text>',
    ]

    for tick in range(4):
        value = ceiling * tick // 3
        y = plot_bottom - plot_height * tick / 3
        dash = ' stroke-dasharray="3 5"' if tick else ''
        parts.append(f'<path d="M{plot_start} {y:.2f}H{plot_end}" stroke="#353b52"{dash}/>')
        parts.append(
            f'<text x="62" y="{y + 4:.2f}" fill="#a8b1cd" font-size="10" '
            f'text-anchor="end">{value:,}</text>'
        )

    for index, (day, count) in enumerate(days):
        center = plot_start + step * (index + 0.5)
        is_latest = day == latest_day
        bar_color = "url(#today-bar)" if is_latest else "#9198c5"
        label = f"<title>{day.isoformat()}: {count:,} stars</title>"
        if count:
            height = max(2, count / ceiling * plot_height)
            top = plot_bottom - height
            parts.append(
                f'<rect x="{center - bar_width / 2:.2f}" y="{top:.2f}" '
                f'width="{bar_width}" height="{height:.2f}" rx="3" fill="{bar_color}">{label}</rect>'
            )
            if maximum < 100:
                value_color = "#dfddff" if is_latest else "#c8cbe9"
                parts.append(
                    f'<text x="{center:.2f}" y="{top - 6:.2f}" fill="{value_color}" font-size="10" '
                    f'text-anchor="middle">{count}</text>'
                )
        else:
            dot_color = "#b7aaff" if is_latest else "#555e80"
            parts.append(
                f'<circle cx="{center:.2f}" cy="{plot_bottom}" r="1.4" fill="{dot_color}">{label}</circle>'
            )

    parts.extend([
        f'<text x="{plot_start}" y="306" fill="#a8b1cd" font-size="11">{days[0][0]:%b %d}</text>',
        f'<text x="{plot_end}" y="306" fill="#c6c4f6" font-size="11" '
        f'text-anchor="end">{latest_day:%b %d}</text>',
    ])
    for index in (7, 14, 21):
        center = plot_start + step * (index + 0.5)
        parts.append(
            f'<text x="{center:.2f}" y="306" fill="#a8b1cd" font-size="11" '
            f'text-anchor="middle">{days[index][0]:%b %d}</text>'
        )
    parts.extend([
        '<text x="32" y="343" fill="#a8b1cd" font-size="11">Current stars by GitHub day</text>',
        '<text x="688" y="343" fill="#c6c4f6" font-size="11" '
        'text-anchor="end">View daily counts &#8599;</text>',
        '</g>',
        '</svg>',
    ])
    return "\n".join(parts) + "\n"


def main():
    repositories = list(tracked_repositories())
    today = datetime.now(timezone.utc).date()
    dates = [today - timedelta(days=offset) for offset in range(HISTORY_DAYS - 1, -1, -1)]
    total, daily = collect_stars(repositories, dates)
    OUTPUT.write_text(render_card(total, daily, len(repositories)), encoding="utf-8")
    with OUTPUT.with_suffix(".csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("Date", "Stars"))
        writer.writerows(reversed(daily.items()))
    print(f"{len(repositories)} repositories, {total} total stars, {daily[today]} stars today.")


if __name__ == "__main__":
    main()
