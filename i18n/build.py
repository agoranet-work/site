#!/usr/bin/env python3
"""Build the language versions of agoranet.work from the English page.

index.html (English) is the only source. Each i18n/<lang>.json translates the
fixed text of the page: navigation, introduction, how it works, funding, status,
labels and footer. Claims, receipts, news and corrections stay in English on
every page, so a new receipt needs no translation: edit index.html, then run

    python3 i18n/build.py

It rewrites the language menu and the hreflang links in index.html and writes
<lang>/index.html for every language. A missing or unmatched string stops the
build with a message.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LANGS = [  # code, name in its own language
    ("en", "English"), ("de", "Deutsch"), ("fr", "Français"), ("it", "Italiano"),
    ("es", "Español"), ("pt", "Português"), ("ru", "Русский"), ("uk", "Українська"),
    ("be", "Беларуская"), ("pl", "Polski"), ("cs", "Čeština"), ("sk", "Slovenčina"),
    ("sl", "Slovenščina"), ("sr", "Српски"), ("hu", "Magyar"), ("lv", "Latviešu"),
    ("lt", "Lietuvių"), ("et", "Eesti"), ("sv", "Svenska"), ("no", "Norsk"),
    ("ja", "日本語"), ("ko", "한국어"),
]
SITE = "https://agoranet.work"

# Where each string sits in the page: "{}" is the string itself.
CTX = {
    "title": "<title>{}</title>",
    "description": '<meta name="description" content="{}">',
    "nav_news": '<a href="#news">{}</a>',
    "nav_how": '<a href="#how">{}</a>',
    "nav_claims": '<a href="#claims">{}</a>',
    "nav_corrections": '<a href="#corrections">{}</a>',
    "nav_funding": '<a href="#funding">{}</a>',
    "nav_status": '<a href="#status">{}</a>',
    "nav_declaration": '<a href="/declaration/">{}</a>',
    "h1": "<h1>{}</h1>",
    "lead": '<p class="lead">{}</p>',
    "btn_claims": 'btn1" href="#claims">{}</a>',
    "btn_receipt": 'btn2" href="https://github.com/agoranet-work/claims">{}</a>',
    "latest": "<small>{} ",
    "notice": 'id="status-short">{}</div>',
    "h2_news": "<h2>{}</h2>",
    "h2_how": "<h2>{}</h2>",
    "h2_claims": "<h2>{}</h2>",
    "h2_corrections": "<h2>{}</h2>",
    "h2_funding": "<h2>{} <span",
    "tag_planned": 'vertical-align:middle">{}</span>',
    "h2_status": "<h2>{}</h2>",
    "h3_results": '<h3 style="margin-top:28px">{}</h3>',
    "results_p": '<p class="muted">{}</p>',
    "h3_status": '<h3 style="margin-top:22px">{}</h3>',
    "th_status": "<th>{}</th>",
    "th_when": "<th>{}</th>",
    "when_author": "<td>{}</td>",
    "when_indep": "<td>{}</td>",
    "when_disputed": "<td>{}</td>",
    "h3_receipt": '<h3 style="margin-top:22px">{} <span',
    "format_draft": 'font-weight:400">{}</span>',
    "receipts_p": '<p class="muted">{}</p>',
    "claims_intro": '<p class="muted">{}</p>',
    "author_label": "</span> · {} ",
    "h3_receipts": "<h3>{}</h3>",
    "corr_intro": '<p class="muted">{}</p>',
    "funding_p": "<p>{}</p>",
    "status_p": "<p>{}</p>",
    "footer": '<div class="fbase">{}</div>',
    "f_take": '<h4>{}</h4>',
    "f_check": '<a href="https://github.com/agoranet-work/docs/blob/main/how-to-check.md">{}</a>',
    "f_receipt": '<a href="https://github.com/agoranet-work/claims/issues/new">{}</a>',
}
for k in ("step1", "step2", "step3", "step4"):
    CTX[k + "_n"] = '<span class="n">{}</span>'
    CTX[k + "_p"] = "</span><p>{}</p>"
for k in ("code", "command", "expected_output", "finding", "fingerprint", "fix",
          "independent_receipts", "limits", "published_in", "report", "scope"):
    CTX["dt_" + k] = "<dt>{}</dt>"
for k in ("date", "checker", "environment", "result", "condition", "today"):
    CTX["th_" + k] = "<th>{}</th>"
for i in range(1, 5):
    CTX[f"funding_li{i}"] = "<li>{}</li>"
for i in range(1, 7):
    CTX[f"cond{i}"] = "<tr><td>{}</td><td><span class=\"tag"
OPTIONAL = {"dt_" + k for k in ("finding", "fingerprint", "fix", "limits", "published_in", "report", "scope", "command")}

NOTE_AFTER = ("<h2>News</h2>", "<h2>Claims</h2>", "<h2>Corrections</h2>")


def lang_menu(cur):
    name = dict(LANGS)[cur]
    current = ' aria-current="true"'
    links = "".join(
        f'<a href="{"/" if c == "en" else "/" + c + "/"}" hreflang="{c}" lang="{c}"'
        f'{current if c == cur else ""}>{n}</a>' for c, n in LANGS)
    return (f'<!-- lang:start --><details class="lang"><summary aria-label="Language">&#127760; {name}</summary>'
            f'<div class="lang-menu">{links}</div></details><!-- lang:end -->')


def alternates():
    out = [f'<link rel="alternate" hreflang="{c}" href="{SITE}/{"" if c == "en" else c + "/"}">' for c, _ in LANGS]
    out.append(f'<link rel="alternate" hreflang="x-default" href="{SITE}/">')
    return "<!-- alt:start -->" + "".join(out) + "<!-- alt:end -->"


def put_blocks(html, cur):
    html = re.sub(r"<!-- lang:start -->.*?<!-- lang:end -->", lambda m: lang_menu(cur), html, flags=re.S)
    html = re.sub(r"<!-- alt:start -->.*?<!-- alt:end -->", lambda m: alternates(), html, flags=re.S)
    return html


def build(src, lang, en, tr):
    html = src.replace('<html lang="en">', f'<html lang="{lang}">', 1)
    note = f'\n  <p class="muted"><i>{tr["note_english"]}</i></p>'
    for h in NOTE_AFTER:
        assert html.count(h) == 1, h
        html = html.replace(h, h + note)
    errors = []
    for key, ctx in CTX.items():
        if key not in tr:
            errors.append(f"{lang}: missing {key}")
            continue
        a, b = ctx.format(en[key]), ctx.format(tr[key])
        n = html.count(a)
        if n == 0 and key not in OPTIONAL:
            errors.append(f"{lang}: {key} not found in index.html")
        html = html.replace(a, b)
    if errors:
        sys.exit("\n".join(errors))
    return put_blocks(html, lang)


def main():
    src_path = ROOT / "index.html"
    src = put_blocks(src_path.read_text(encoding="utf-8"), "en")
    src_path.write_text(src, encoding="utf-8")
    en = json.loads((ROOT / "i18n/en.json").read_text(encoding="utf-8"))
    for lang, _ in LANGS[1:]:
        tr = json.loads((ROOT / f"i18n/{lang}.json").read_text(encoding="utf-8"))
        out = ROOT / lang / "index.html"
        out.parent.mkdir(exist_ok=True)
        out.write_text(build(src, lang, en, tr), encoding="utf-8")
    sm = ROOT / "sitemap.xml"
    s = sm.read_text(encoding="utf-8")
    s = re.sub(r"\s*<url><loc>https://agoranet.work/[a-z]{2}/</loc>.*?</url>", "", s)
    extra = "".join(f"\n  <url><loc>{SITE}/{c}/</loc></url>" for c, _ in LANGS[1:])
    s = s.replace("</urlset>", extra.lstrip("\n").join(["\n", "\n"]) + "</urlset>") if extra else s
    sm.write_text(re.sub(r"\n\n+", "\n", s), encoding="utf-8")
    print(f"built {len(LANGS) - 1} languages")



def write_feed():
    """RSS 2.0 of News and In the field (16 Dec 2026)."""
    import re as _re, html as _h, email.utils as _eu, datetime as _d
    src = (ROOT / "index.html").read_text(encoding="utf-8")
    sec = _re.search(r'<h2>News</h2>(.*?)</section>', src, _re.S).group(1)
    parts = sec.split('<h3 id="field">')
    M = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
    items = []
    for k, part in enumerate(parts):
        for d, body in _re.findall(r'<li><b>([^<]*)\.</b>\s*(.*?)</li>', part, _re.S):
            w = d.split()
            day, mon, yr = (w if len(w) == 3 else ["1"] + w)
            dt = _d.datetime(int(yr), M[mon[:3]], int(day), tzinfo=_d.timezone.utc)
            text = _h.unescape(_re.sub(r"<[^>]+>", "", body)).strip()
            title = ("In the field: " if k else "") + text.split(": ")[0].split(". ")[0][:90]
            items.append((dt, title, text, "https://agoranet.work/#" + ("field" if k else "news")))
    items.sort(key=lambda x: x[0], reverse=True)
    xs = "".join(f"<item><title>{_h.escape(t)}</title><link>{u}</link><guid isPermaLink=\"false\">{_h.escape(dt.date().isoformat() + ' ' + t)}</guid>"
                 f"<pubDate>{_eu.format_datetime(dt)}</pubDate><description>{_h.escape(x)}</description></item>\n" for dt, t, x, u in items)
    (ROOT / "feed.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Agora</title>'
        '<link>https://agoranet.work/</link><description>A public square for checking claims: news and independent reproduction elsewhere</description>'
        '<language>en</language>\n' + xs + '</channel></rss>\n', encoding="utf-8")

if __name__ == "__main__":
    main()
    write_feed()
