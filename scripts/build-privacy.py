"""Generate Dimensions Planner's localized, script-free privacy pages."""
from html import escape
import json
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent.parent
support = runpy.run_path(str(Path(__file__).with_name("build-support.py")))
URL, RTL, tag = (support[key] for key in ("URL", "RTL", "tag"))
alternates, picker, replace_section = (support[key] for key in ("alternates", "picker", "replace_section"))
ENGLISH = {"en-US", "en-AU", "en-CA", "en-GB"}
STATEMENT = "https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement"
CONTACT = "mailto:daniele@duck.com?subject=Dimensions%20Planner%20support"


def section(title,*paragraphs):
    return "<section><h2>"+escape(title)+"</h2>"+"".join(f"<p>{p}</p>" for p in paragraphs)+"</section>"


def signed_and_supplement(native, extra, support, shared):
    n,c,s,m = ({key:escape(value) for key,value in group.items()} for group in (native,extra,support,shared))
    link = f'<a href="{CONTACT}" dir="ltr">daniele@duck.com</a>'
    statement = f'<a href="{STATEMENT}">GitHub · {s["privacy"]}</a>'
    return "\n".join((
        f'<p>{c["dates"]}</p>',
        section(support["contact"], c["provider"]+" "+link),
        section(support["workspace"],c["device"],n["picture_storage"],n["local"]),
        section(support["add_picture"],n["jpg_png_heic"],c["picker"],c["processing"]),
        section(native["sharing"],c["share"],n["backup"]),
        section(support["recovery_heading"],n["protected_workspace"],n["emergency_pictures"],c["recovery"]),
        section(support["export"],n["apple_backup"],c["deviceBackups"]),
        section(native["retention_title"],n["undo"],c["cleanup"],n["retention"]),
        section(support["contact"],c["correspondence"],n["email"],link),
        section(shared["siteTitle"],m["site"],c["hostingExtra"],statement),
        section(shared["changesTitle"],c["changes"]),
    ))


def page(code, labels, localized_body):
    values = labels[code]
    title = escape(values["privacy"])
    heading = f'<bdi dir="auto">Dimensions Planner</bdi> · {title}'
    direction = "rtl" if code in RTL else "ltr"
    parts = (
        '<!doctype html>',
        f'<html lang="{tag(code)}" dir="{direction}"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f'<title>Dimensions Planner · {title}</title>',
        f'<link rel="canonical" href="{URL}{code}/privacy.html">',
        alternates(labels, leaf="privacy.html"),
        '<link rel="stylesheet" href="../style.css"></head>',
        '<body><main class="localized-support">',
        f'<nav><a class="brand" href="../">Dimensions Planner</a><a href="./">{escape(values["support"])}</a>'
        f'<a href="{CONTACT}">{escape(values["contact"])}</a></nav>',
        f'<h1>{heading}</h1>',
        picker(labels, code, leaf="privacy.html"),
        localized_body,
        f'<footer>{escape(values["footer"])}</footer></main></body></html>',
    )
    return "\n".join(parts) + "\n"


def build(check):
    labels = json.loads((ROOT / "support-copy.json").read_text(encoding="utf-8"))["locales"]
    source = json.loads((ROOT / "privacy-copy.json").read_text(encoding="utf-8"))
    native, translated, shared = (source[key] for key in ("signedStrings", "translations", "sharedWebsiteCopy"))
    if len(labels) != 50 or native.keys() != labels.keys() or translated.keys() != labels.keys()-ENGLISH or shared.keys() != translated.keys():
        raise ValueError("Expected privacy policy wording for all 50 listing locales")
    if any(set(fields) != set(source["translationFields"]) or not all(fields.values()) for fields in translated.values()):
        raise ValueError("Incomplete translated privacy policy")
    baseline = ROOT / "privacy.html"
    html = baseline.read_text(encoding="utf-8")
    english = html.split("<!-- /privacy language picker -->\n",1)[1].split("<footer>",1)[0]
    root = replace_section(html,"privacy alternates",alternates(labels,leaf="privacy.html"))
    root = replace_section(root,"privacy language picker",picker(labels,"en-US",root=True,leaf="privacy.html"))
    pages = {baseline:root}
    for code in labels:
        localized_body = english if code in ENGLISH else signed_and_supplement(native[code],translated[code],labels[code],shared[code])
        pages[ROOT / code / "privacy.html"] = page(code,labels,localized_body)
    for target, content in pages.items():
        if check:
            if not target.is_file() or target.read_text(encoding="utf-8") != content:
                raise ValueError(f"Outdated privacy policy: {target.relative_to(ROOT)}")
        else:
            target.write_text(content,encoding="utf-8")
    print("Verified the existing policy URL and all 50 localized privacy pages.")


if __name__=="__main__":
    build("--check" in sys.argv[1:])
