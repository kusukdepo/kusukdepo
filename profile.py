"""Renders dark_mode.svg / light_mode.svg: a neofetch-style profile card with live GitHub stats."""

import base64
import json
import os
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
USER = os.environ.get("USER_NAME", "kusukdepo")
TOKEN = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
JOINED = date(2024, 10, 13)
WIDTH = 56  # characters in the info column

THEMES = {
    "dark": {
        "bg": "#0d0d0f", "border": "#2a2418", "ascii": "#c9a24a", "text": "#f3ead3",
        "key": "#e8b84a", "value": "#f3ead3", "dots": "#4a4536", "head": "#e8b84a",
        "up": "#3ddc84", "down": "#ff5d5d",
    },
    "light": {
        "bg": "#f7f1e3", "border": "#e2d6b8", "ascii": "#9a7220", "text": "#2b2618",
        "key": "#9a6400", "value": "#2b2618", "dots": "#c4b693", "head": "#9a6400",
        "up": "#1a7f37", "down": "#cf222e",
    },
}


def graphql(query: str, variables: dict) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if "errors" in body:
        raise RuntimeError(body["errors"])
    return body["data"]


def fetch_stats() -> dict:
    uid = graphql("query($login:String!){ user(login:$login){ id } }", {"login": USER})["user"]["id"]
    q = """query($login:String!, $uid:ID!, $cursor:String){ user(login:$login){
      followers{totalCount}
      repositories(ownerAffiliations:OWNER, first:50, after:$cursor){
        totalCount pageInfo{ hasNextPage endCursor }
        nodes{ stargazerCount isFork
          languages(first:20){ totalSize edges{ node{ name } } }
          defaultBranchRef{ target{ ... on Commit{ history(author:{id:$uid}){ totalCount } } } } }
      }
    }}"""
    cursor, nodes, user = None, [], {}
    while True:
        user = graphql(q, {"login": USER, "uid": uid, "cursor": cursor})["user"]
        page = user["repositories"]
        nodes += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    own = [n for n in nodes if not n["isFork"]]
    return {
        "repos": user["repositories"]["totalCount"],
        "stars": sum(n["stargazerCount"] for n in nodes),
        "commits": sum(
            ((n["defaultBranchRef"] or {}).get("target") or {}).get("history", {}).get("totalCount", 0) for n in own
        ),
        "bytes": sum(n["languages"]["totalSize"] for n in own),
        "languages": len({e["node"]["name"] for n in own for e in n["languages"]["edges"]}),
        "followers": user["followers"]["totalCount"],
    }


def uptime(start: date, today: date) -> str:
    months = (today.year - start.year) * 12 + today.month - start.month
    if today.day < start.day:
        months -= 1
    anchor_month = start.month + months
    anchor = date(start.year + (anchor_month - 1) // 12, (anchor_month - 1) % 12 + 1, start.day)
    days = (today - anchor).days
    years, months = divmod(months, 12)

    def unit(n: int, word: str) -> str:
        return f"{n} {word}{'' if n == 1 else 's'}"

    return ", ".join([unit(years, "year"), unit(months, "month"), unit(days, "day")])


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def kv(key: str, value: str, width: int = WIDTH) -> str:
    dots = max(1, width - len(". ") - len(key) - len(": ") - len(value) - 1)
    return (
        f'<tspan class="d">. </tspan><tspan class="k">{esc(key)}</tspan>:'
        f'<tspan class="d"> {"." * dots} </tspan><tspan class="v">{esc(value)}</tspan>'
    )


def kv_pair(k1: str, v1: str, k2: str, v2: str) -> str:
    half = WIDTH // 2
    return kv(k1, v1, half - 1) + '<tspan class="d"> | </tspan>' + kv(k2, v2, half - 2).replace(
        '<tspan class="d">. </tspan>', "", 1
    )


def header(title: str) -> str:
    rule = "—" * (WIDTH - len(title) - 1)
    return f'<tspan class="h">{esc(title)}</tspan><tspan class="d"> {rule}</tspan>'


def render(theme: dict, stats: dict, today: date) -> str:
    font = lambda w: base64.b64encode((ROOT / f"assets/jbmono-{w}.woff2").read_bytes()).decode()  # noqa: E731
    ascii_rows = (ROOT / "assets/ascii.txt").read_text().splitlines()
    fmt = lambda n: f"{n:,}"  # noqa: E731

    info = [
        header("shari@billionaire"),
        kv("OS", "BillionaireOS (timeline: pending)"),
        kv("Uptime", uptime(JOINED, today)),
        kv("Host", "Bedroom (Multinational HQ)"),
        kv("Kernel", "Computer Scientist, Founder"),
        kv("Net Worth", "$1,000,000,000 (pending)"),
        kv("IDE", "Claude Code, 128GB of ambition"),
        "",
        kv("Languages.Code", "TypeScript, Rust, Python, Swift"),
        kv("Languages.Computer", "HTML, CSS, SQL, YAML"),
        kv("Languages.Real", "English, Sarcasm, Corporate"),
        "",
        kv("Hobbies.Software", "Manufacturing the future"),
        kv("Hobbies.Other", "Microwaving, ignoring reality"),
        "",
        header("- Investor Relations"),
        kv("Investors", "2 (parents). Returns: pending"),
        kv("Competitors", "0 (just parallel researchers)"),
        kv("Awards", "TIME Person of the Year 2006"),
        kv("Press", "Forbes, use a decent photograph"),
        "",
        header("- GitHub Stats"),
        kv_pair("Repos", fmt(stats["repos"]), "Stars", fmt(stats["stars"])),
        kv_pair("Commits", fmt(stats["commits"]), "Followers", fmt(stats["followers"])),
        kv("Code shipped", f"{stats['bytes'] / 1_000_000:.1f} MB in {stats['languages']} languages"),
    ]

    line_h, top, x_info = 20, 34, 448
    height = top + line_h * (max(len(info), len(ascii_rows)) + 1) + 8
    ascii_svg = "".join(
        f'<tspan x="22" y="{top + i * line_h}">{esc(r)}</tspan>' for i, r in enumerate(ascii_rows)
    )
    info_svg = "".join(
        f'<tspan x="{x_info}" y="{top + i * line_h}">{line}</tspan>' for i, line in enumerate(info) if line
    )
    prompt_y = top + len(info) * line_h + line_h
    t = theme
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{height}" viewBox="0 0 1000 {height}" font-family="JB, ui-monospace, Menlo, Consolas, monospace" font-size="15px">
<style>
@font-face{{font-family:JB;font-weight:400;src:url(data:font/woff2;base64,{font(400)}) format('woff2');}}
@font-face{{font-family:JB;font-weight:700;src:url(data:font/woff2;base64,{font(700)}) format('woff2');}}
text,tspan{{white-space:pre}}
.a{{fill:{t['ascii']}}}
.k{{fill:{t['key']};font-weight:700}}
.v{{fill:{t['value']}}}
.d{{fill:{t['dots']}}}
.h{{fill:{t['head']};font-weight:700}}
.p{{fill:{t['up']};font-weight:700}}
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
.cur{{animation:blink 1.1s steps(1) infinite}}
</style>
<rect width="1000" height="{height}" rx="16" fill="{t['bg']}"/>
<rect x=".5" y=".5" width="999" height="{height - 1}" rx="16" fill="none" stroke="{t['border']}"/>
<text class="a">{ascii_svg}</text>
<text fill="{t['text']}" >{info_svg}</text>
<text x="{x_info}" y="{prompt_y}"><tspan class="p">shari@billionaire</tspan><tspan class="d">:</tspan><tspan class="k">~</tspan><tspan class="v">$ </tspan><tspan class="v cur">█</tspan></text>
</svg>
"""


def main() -> None:
    stats = fetch_stats()
    today = date.today()
    for name, theme in THEMES.items():
        (ROOT / f"{name}_mode.svg").write_text(render(theme, stats, today))
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
