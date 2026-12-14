"""Generate the Dimensions Planner support guides and their language selector."""
from html import escape
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
URL = "https://syymza.github.io/dimensions-planner-support/"
RTL = {"ar-SA", "he", "ur-PK"}


def tag(code):
    return "nb" if code == "no" else code


def text(copy, key):
    return escape(copy[key])


def paragraphs(copy, *keys):
    return "".join(f"<p>{text(copy, key)}</p>\n" for key in keys)


def choices(copy, *keys):
    return "<ul>" + "".join(f"<li>{text(copy, key)}</li>" for key in keys) + "</ul>\n"


def section(copy, title, content):
    return f'<section><h2>{text(copy, title)}</h2>\n{content}</section>\n'


def alternates(labels):
    links = [f'<link rel="alternate" hreflang="x-default" href="{URL}">']
    links += [f'<link rel="alternate" hreflang="{tag(locale)}" href="{URL}{locale}/">' for locale in sorted(labels)]
    return "\n".join(links)


def picker(labels, code, *, root=False):
    items = []
    for locale in sorted(labels):
        current = ' aria-current="page"' if locale == code and not root else ""
        parent = "" if root else "../"
        items.append(f'<li><a href="{parent}{locale}/" lang="{tag(locale)}" dir="auto"{current}>{text(labels[locale], "languageName")}</a></li>')
    return (f'<details class="support-language"><summary>{text(labels[code], "language")} · '
            f'<span dir="auto">{text(labels[code], "languageName")}</span></summary>\n<ul>'
            + "\n".join(items) + "</ul></details>")


def measurements(copy, *rows):
    return '<dl class="measurements">\n' + "".join(
        f'<div><dt>{text(copy, key)}</dt><dd><bdi class="measurement">{value}</bdi></dd></div>\n'
        for key, value in rows
    ) + "</dl>\n"


def planner(copy):
    return section(copy, "planner", (
        paragraphs(copy, "range") + choices(copy, "source", "canvas", "lock", "done")
        + f'<h3>{text(copy, "example")}</h3>\n'
        + measurements(copy, ("source", "4032 × 3024 px"), ("canvas", "1920 × 1080 px"))
        + f'<h3>{text(copy, "fit")}</h3>\n'
        + measurements(copy, ("rendered", "1440 × 1080 px"), ("empty_side", "240 px"))
        + paragraphs(copy, "fit_explain")
        + f'<h3>{text(copy, "fill")}</h3>\n'
        + measurements(copy, ("kept", "75%"), ("crop_side", "378 px"))
        + paragraphs(copy, "fill_explain") + choices(copy, "share")
    ))


def guidance(copy):
    return "".join((
        section(copy, "calculator", paragraphs(copy, "ratio_action", "ratio_precision") + choices(copy, "ratio_apply")),
        planner(copy),
        section(copy, "add_picture", choices(copy, "photos", "files") + paragraphs(copy, "picture_formats", "picture_original")
                + choices(copy, "rotate", "remove", "picture_ratio")
                + f'<details><summary>{text(copy, "picture_error")}</summary>' + paragraphs(copy, "picture_limit") + "</details>\n"),
        section(copy, "projects", paragraphs(copy, "save_plan", "delete_explain")
                + choices(copy, "save_project", "find", "edit", "reorder_early", "reorder_late", "undo_delete")),
        section(copy, "sharing", f'<p>{text(copy, "settings")} · {text(copy, "workspace")}</p>\n'
                + f'<h3>{text(copy, "export")}</h3><p><code dir="ltr">.dimensionsplanner</code></p>\n'
                + paragraphs(copy, "backup_contents", "backup_retention")
                + f'<h3>{text(copy, "import")}</h3>' + paragraphs(copy, "backup_merge")),
        section(copy, "recovery_heading", paragraphs(copy, "save_error", "recovery_keep")
                + f'<h3>{text(copy, "recovery_export")}</h3>\n' + paragraphs(copy, "recovery_pictures")),
        section(copy, "language", choices(copy, "open_language") + paragraphs(copy, "language_help")),
    ))


def page(labels, code):
    copy = labels[code]
    rtl = code in RTL
    privacy_note = "" if code.startswith("en-") else ' <span lang="en" dir="ltr">(English)</span>'
    title = f'Dimensions Planner · {text(copy, "support")}'
    heading = (f'<bdi dir="auto">Dimensions Planner</bdi> <span>{text(copy, "support")}</span>' if rtl else title)
    return f"""<!doctype html>
<html lang="{tag(code)}" dir="{'rtl' if rtl else 'ltr'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="canonical" href="{URL}{code}/">
{alternates(labels)}
<link rel="stylesheet" href="../style.css">
</head>
<body><main class="localized-support">
<nav aria-label="{text(copy, "support")}"><a class="brand" href="../" hreflang="en">Dimensions Planner</a><a href="../privacy.html">{text(copy, "privacy")}{privacy_note}</a><a href="#contact">{text(copy, "contact")}</a></nav>
<h1>{heading}</h1>
{picker(labels, code)}
{paragraphs(copy, "intro")}<p class="support-platforms"><bdi>iPhone · iOS 17+</bdi><bdi>iPad · iPadOS 17+</bdi></p>
{guidance(copy)}
<section id="contact"><h2>{text(copy, "contact")}</h2>
{paragraphs(copy, "contact_help")}<p><a href="mailto:daniele@duck.com?subject=Dimensions%20Planner%20support" dir="ltr">daniele@duck.com</a></p></section>
<footer>{text(copy, "footer")}</footer>
</main></body></html>
"""


def replace_section(html, name, content):
    start, end = f"<!-- {name} -->", f"<!-- /{name} -->"
    if html.count(start) != 1 or html.count(end) != 1:
        raise ValueError(f"Missing or duplicate {name} markers")
    before, rest = html.split(start)
    return before + start + "\n" + content + "\n" + end + rest.split(end)[1]


def build(check):
    data = json.loads((ROOT / "support-copy.json").read_text(encoding="utf-8"))
    labels = data["locales"]
    expected = set(data["runtimeKeys"]) | {"languageName", "privacy"}
    if len(labels) != 50 or not RTL <= labels.keys() or any(row.keys() != expected or not all(row.values()) for row in labels.values()):
        raise ValueError("The guide requires complete copy for all 50 listing locales")
    index = ROOT / "index.html"
    existing = replace_section(index.read_text(encoding="utf-8"), "support alternates", alternates(labels))
    existing = replace_section(existing, "support language picker", picker(labels, "en-US", root=True))
    targets = {ROOT / locale / "index.html": page(labels, locale) for locale in labels}
    targets[index] = existing
    for path, contents in targets.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != contents:
                raise ValueError(f"Generated support guide is out of date: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(contents, encoding="utf-8")
    print(f"Verified the existing support URL and {len(labels)} locale routes.")


if __name__ == "__main__":
    build("--check" in sys.argv[1:])
