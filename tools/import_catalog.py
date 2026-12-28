"""Offline catalog builder. Run manually. Only the public TVmaze API is queried."""
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen
import json
import time

PERSONALITIES = Path(__file__).resolve().parents[1] / 'personalities'
SHOWS = {495: "Naruto", 488: "Naruto Shippuden",
         23796: "Boruto", 216: "Rick and Morty"}


def get(path):
    request = Request("https://api.tvmaze.com/" + path,
                      headers={"User-Agent": "ChhalAI-PrototypeCatalog/1.0"})
    for delay in (1, 4, 15, 30):
        time.sleep(0.55)
        try:
            with urlopen(request, timeout=30) as response:
                return json.load(response)
        except OSError as exc:
            if getattr(exc, "code", 0) in (401, 403, 404) or delay == 30:
                raise
            time.sleep(delay)


def record(ep, title, text, aliases):
    assert ep["url"].startswith("https://www.tvmaze.com/episodes/")
    return dict(title=title, url=ep["url"], text=text, kind="catalog",
                aliases=list(dict.fromkeys(aliases)))


def entries(show_id):
    series = SHOWS[show_id]
    episodes = get(f"shows/{show_id}/episodes")
    for index, ep in enumerate(episodes, 1):
        number, season = ep["number"], ep["season"]
        assert number and season and ep["name"] and ep["name"] != "TBA"
        aired = date.fromisoformat(ep["airdate"])
        if aired > date.today():
            continue
        code = f"S{season:02}E{number:02}"
        title = ep["name"]
        label = f"{series} {code}"
        aliases = [f"{series} episode {index}", label,
                   f"{series} season {season} episode {number}", title]
        # TVmaze groups the Japanese series by broadcast year, unlike the
        # seasonal numbering used by many streamers. Prefer absolute order.
        if season >= 1900:
            label = aliases[0]
            reference = label
        else:
            reference = f"{series} season {season}, episode {number} (episode {index} overall)"
        yield record(ep, f"{label} · {title}",
                     f"{reference} is titled “{title}” and aired on {aired.isoformat()}.", aliases)
        if show_id != 216:
            continue
        credits = get(f"episodes/{ep['id']}?embed[]=guestcast&embed[]=guestcrew")["_embedded"]
        staff = defaultdict(set)
        roles = defaultdict(set)
        for credit in credits["guestcrew"]:
            staff[credit["guestCrewType"]].add(credit["person"]["name"])
        for credit in credits["guestcast"]:
            roles[credit["character"]["name"]].add(credit["person"]["name"])
        for group, heading in [(staff, "credit"), (roles, "voice")]:
            for role, names in sorted(group.items()):
                people = sorted(names)
                yield record(ep, f"{label} · {heading} · {role}",
                             f"TVmaze lists {', '.join(people)} for the {heading} role "
                             f"“{role}” in {label}, “{title}”.",
                             [*aliases, role, *people])


def build():
    for key, shows in [("kishimoto", [495, 488, 23796]), ("rick", [216])]:
        rows = [row for show in shows for row in entries(show)]
        assert len({r["text"] for r in rows}) == len(rows)
        path = PERSONALITIES / key / "catalog.json"
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf8", newline="\n")
        print(path.name, len(rows), flush=True)


if __name__ == "__main__":
    build()
