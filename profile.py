"""Renders hero.svg ("the dark horse") and redacted.svg with live GitHub stats."""

import base64
import json
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
USER = os.environ.get("USER_NAME", "kusukdepo")
TOKEN = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
SINCE = 2024

INK = "#070708"
GOLD = "#e8b84a"
GOLD_DIM = "#8a6c2c"
CREAM = "#efe6cf"
MUTED = "#6f6a5c"
RED = "#ff4d4d"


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
      repositories(ownerAffiliations:OWNER, first:50, after:$cursor){
        totalCount pageInfo{ hasNextPage endCursor }
        nodes{ isFork isPrivate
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
        "public": sum(1 for n in nodes if not n["isPrivate"]),
        "commits": sum(
            ((n["defaultBranchRef"] or {}).get("target") or {}).get("history", {}).get("totalCount", 0) for n in own
        ),
        "mb": sum(n["languages"]["totalSize"] for n in own) / 1_000_000,
        "languages": len({e["node"]["name"] for n in own for e in n["languages"]["edges"]}),
    }


def b64(path: str) -> str:
    return base64.b64encode((ROOT / path).read_bytes()).decode()


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


FONTS = (
    "@font-face{{font-family:JB;font-weight:400;src:url(data:font/woff2;base64,{r}) format('woff2');}}"
    "@font-face{{font-family:JB;font-weight:700;src:url(data:font/woff2;base64,{b}) format('woff2');}}"
    "@font-face{{font-family:PF;font-style:italic;src:url(data:font/woff2;base64,{i}) format('woff2');}}"
)


def fonts() -> str:
    return FONTS.format(r=b64("assets/jbmono-400.woff2"), b=b64("assets/jbmono-700.woff2"), i=b64("assets/pf-italic.woff2"))


def hero(s: dict) -> str:
    W, H = 1000, 440
    hidden = s["repos"] - s["public"]
    lines = [
        (f"{s['repos']} repositories. {s['public']} are public.", CREAM),
        (f"{s['commits']:,} commits you haven't seen.", CREAM),
        (f"{s['mb']:.1f} MB of code in {s['languages']} languages.", CREAM),
        (f"building quietly since {SINCE}.", CREAM),
        ("you'll hear about it.", GOLD),
    ]
    line_svg, line_css = "", ""
    for i, (txt, col) in enumerate(lines):
        y = 236 + i * 30
        line_svg += (
            f'<text x="60" y="{y}" class="ln" fill="{col}"><tspan fill="{GOLD_DIM}">&gt; </tspan>{esc(txt)}</text>'
        )
    cursor_y = 236 + len(lines) * 30
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
<style>{fonts()}
.mono{{font:400 12px JB;letter-spacing:3px;fill:{MUTED}}}
.ttl{{font:italic 700 76px PF;fill:url(#gold)}}
.ln{{font:400 15px JB;white-space:pre}}
.cur{{font:700 15px JB;fill:{GOLD};animation:blink 1.1s steps(1) infinite}}
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
.rec{{animation:blink 1.6s steps(1) infinite}}
{line_css}
@keyframes scan{{from{{transform:translateY(-60px)}}to{{transform:translateY({H}px)}}}}
.scan{{animation:scan 4.5s linear infinite}}
@keyframes glitch{{0%,93%,100%{{transform:translate(0,0)}}94%{{transform:translate(-8px,0)}}95.5%{{transform:translate(6px,0)}}97%{{transform:translate(-2px,0)}}}}
.gl{{animation:glitch 6s infinite}}
@keyframes breathe{{0%,100%{{opacity:.85}}50%{{opacity:1}}}}
.horse{{animation:breathe 5s ease-in-out infinite}}
</style>
<linearGradient id="gold" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#fff3cf"/><stop offset=".6" stop-color="{GOLD}"/><stop offset="1" stop-color="#9c7424"/></linearGradient>
<linearGradient id="fadeL" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".35" stop-color="#fff" stop-opacity="1"/></linearGradient>
<linearGradient id="fadeB" x1="0" x2="0" y1="0" y2="1"><stop offset=".7" stop-color="#fff" stop-opacity="1"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<mask id="m"><rect x="470" y="0" width="530" height="{H}" fill="url(#fadeL)"/></mask>
<mask id="m2"><rect x="0" y="0" width="{W}" height="{H}" fill="url(#fadeB)"/></mask>
<pattern id="lines" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" opacity=".35"/></pattern>
<radialGradient id="vig" cx=".5" cy=".5" r=".75"><stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".7"/></radialGradient>
<clipPath id="card"><rect width="{W}" height="{H}" rx="18"/></clipPath>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="{INK}"/>
<g mask="url(#m)"><g mask="url(#m2)"><g class="gl horse">
<image href="data:image/png;base64,{b64('assets/avatar.png')}" x="470" y="-40" width="560" height="560" preserveAspectRatio="xMidYMid slice"/>
</g></g></g>
<rect width="{W}" height="{H}" fill="url(#lines)"/>
<rect class="scan" x="0" y="0" width="{W}" height="60" fill="{GOLD}" opacity=".05"/>
<rect width="{W}" height="{H}" fill="url(#vig)"/>

<circle class="rec" cx="66" cy="62" r="5" fill="{RED}"/>
<text class="mono" x="80" y="66">FILE 0x{s['repos']:02X} · SUBJECT: {USER.upper()} · STATUS: STEALTH</text>
<text class="ttl" x="54" y="172">the dark horse.</text>
{line_svg}
<text class="cur" x="60" y="{cursor_y}">_</text>
<text class="mono" x="{W - 40}" y="{H - 28}" text-anchor="end">{hidden} OF {s["repos"]} CLASSIFIED</text>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" fill="none" stroke="{GOLD}" stroke-opacity=".25"/>
</svg>
'''


OPS = [
    ("OP-01", 11, "artificial intelligence", "ACTIVE"),
    ("OP-02", 8, "healthcare", "ACTIVE"),
    ("OP-03", 13, "real estate", "ACTIVE"),
    ("OP-04", 7, "hardware", "STEALTH"),
    ("OP-05", 10, "games", "STEALTH"),
    ("OP-06", 9, "[redacted]", "████████"),
]


def redacted() -> str:
    W = 1000
    row_h, top = 44, 96
    H = top + row_h * (len(OPS) - 1) + 40
    rows = ""
    for i, (op, bar, sector, status) in enumerate(OPS):
        y = top + i * row_h
        col = GOLD if status == "ACTIVE" else MUTED
        rows += (
            f'<line x1="40" x2="{W - 40}" y1="{y - 28}" y2="{y - 28}" stroke="#1c1b18"/>'
            f'<text class="op" x="40" y="{y}">{op}</text>'
            f'<rect class="bar b{i % 3}" x="130" y="{y - 15}" width="{bar * 18}" height="20" fill="{CREAM}"/>'
            f'<text class="sec" x="420" y="{y}">{esc(sector)}</text>'
            f'<text class="st" x="{W - 40}" y="{y}" text-anchor="end" fill="{col}">{esc(status)}</text>'
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs><style>{fonts()}
.hd{{font:700 12px JB;letter-spacing:4px;fill:{GOLD}}}
.sub{{font:400 12px JB;letter-spacing:3px;fill:{MUTED}}}
.op{{font:700 14px JB;fill:{MUTED}}}
.sec{{font:400 15px JB;fill:{CREAM}}}
.st{{font:700 12px JB;letter-spacing:3px}}
.bar{{opacity:.92}}
@keyframes flick{{0%,96%,100%{{opacity:.92}}97%{{opacity:.15}}98%{{opacity:.92}}99%{{opacity:.3}}}}
.b0{{animation:flick 7s infinite}}.b1{{animation:flick 9s 2s infinite}}.b2{{animation:flick 11s 4s infinite}}
</style></defs>
<rect width="{W}" height="{H}" rx="18" fill="{INK}"/>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" fill="none" stroke="{GOLD}" stroke-opacity=".25"/>
<text class="hd" x="40" y="44">ACTIVE OPERATIONS</text>
<text class="sub" x="{W - 40}" y="44" text-anchor="end">DETAILS WITHHELD UNTIL LAUNCH</text>
{rows}
</svg>
'''


def main() -> None:
    stats = fetch_stats()
    (ROOT / "hero.svg").write_text(hero(stats))
    (ROOT / "assets/redacted.svg").write_text(redacted())
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
