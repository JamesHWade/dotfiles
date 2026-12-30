#!/usr/bin/env python3
"""Turn a JSON file of questions into one HTML page with a Copy answers button.

    ask-page.py questions.json              writes questions.html
    ask-page.py questions.json -o page.html

../question-page.md describes the JSON. Plain fields are escaped. The *_html fields go in
as written, so they can hold tables, code, images and SVG.
"""

import argparse
import json
import sys
from html import escape
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "page.html"

PAGE_FIELDS = {"title", "context", "questions"}
QUESTION_FIELDS = {"title", "why", "evidence_html", "options", "multi", "placeholder"}
OPTION_FIELDS = {"label", "detail", "visual_html", "facts", "recommended"}


class SpecError(ValueError):
    """The JSON can't make a page. The message says what to fix."""


def check_fields(item, allowed, required, where):
    if not isinstance(item, dict):
        raise SpecError(f"{where} must be an object")
    unknown = sorted(set(item) - allowed)
    if unknown:
        raise SpecError(
            f"{where} has unknown fields: {', '.join(unknown)}. "
            f"Use: {', '.join(sorted(allowed))}"
        )
    if not isinstance(item.get(required), str) or not item[required].strip():
        raise SpecError(f"{where} needs a {required}")


def check(spec):
    check_fields(spec, PAGE_FIELDS, "title", "The page")
    questions = spec.get("questions")
    if not isinstance(questions, list) or not questions:
        raise SpecError("The page needs at least one question")
    for number, question in enumerate(questions, 1):
        where = f"Question {number}"
        check_fields(question, QUESTION_FIELDS, "title", where)
        options = question.get("options", [])
        if not isinstance(options, list) or len(options) == 1:
            raise SpecError(f"{where} needs two or more options, or none for text")
        for option in options:
            check_fields(option, OPTION_FIELDS, "label", f"An option in {where}")
            if not isinstance(option.get("facts", {}), dict):
                raise SpecError(f"facts in {where} must be an object")
        labels = [option["label"] for option in options]
        if len(set(labels)) < len(labels):
            raise SpecError(f"{where} has two options with the same label")
        recommended = [option for option in options if option.get("recommended")]
        if len(recommended) > 1 and not question.get("multi"):
            raise SpecError(f"{where} takes one answer, so recommend only one")


def render_option(option, name, multi, parts):
    recommended = bool(option.get("recommended"))
    flags = " data-recommended checked" if recommended else ""
    facts = "".join(
        f"<div><dt>{escape(str(key))}</dt><dd>{escape(str(value))}</dd></div>"
        for key, value in option.get("facts", {}).items()
    )
    blocks = {
        "detail": f'<span class="detail">{escape(option.get("detail", ""))}</span>',
        "visual_html": f'<div class="visual">{option.get("visual_html", "")}</div>',
        "facts": f'<dl class="facts">{facts}</dl>',
    }
    return (
        '<label class="option"><span class="name">'
        f'<input type="{"checkbox" if multi else "radio"}" name="{name}" '
        f'value="{escape(option["label"])}"{flags}>'
        f"<span>{escape(option['label'])}</span>"
        f"{'<small>Recommended</small>' if recommended else ''}</span>"
        f"{''.join(blocks[part] for part in parts)}</label>"
    )


def render_question(question, number):
    options = question.get("options", [])
    multi = bool(question.get("multi"))
    kind = "text" if not options else "multi" if multi else "single"
    title = escape(question["title"])
    name = f"q{number}"
    why = question.get("why", "") + (" Pick any that apply." if multi else "")
    subtitle = f'<p class="soft">{escape(why.strip())}</p>' if why else ""
    parts = [
        f'<section class="question" data-kind="{kind}" data-title="{title}"',
        f'  role="group" aria-labelledby="{name}-title">',
        f'<div class="ask"><span class="number">{number}</span>',
        f'<h2 id="{name}-title">{title}</h2>{subtitle}</div>',
    ]
    if question.get("evidence_html"):
        parts.append(f'<div class="evidence">{question["evidence_html"]}</div>')
    if options:
        # Every card gets the same rows, so they line up side by side.
        used = [
            part
            for part in ("detail", "visual_html", "facts")
            if any(option.get(part) for option in options)
        ]
        cards = "".join(render_option(option, name, multi, used) for option in options)
        parts.append(
            f'<div class="options" style="--rows: {len(used) + 1}">{cards}</div>'
        )
        other = (
            f'<label><input type="radio" name="{name}" data-other>Something else</label>'
            if not multi
            else ""
        )
        hint = question.get("placeholder", "Add a note or your own answer")
        parts.append(
            f'<div class="own">{other}<input type="text" data-words '
            f'placeholder="{escape(hint)}" aria-label="Note for question {number}"></div>'
        )
    else:
        hint = question.get("placeholder", "Your answer")
        parts.append(
            f'<textarea data-words rows="3" placeholder="{escape(hint)}" '
            f'aria-labelledby="{name}-title"></textarea>'
        )
    parts.append("</section>")
    return "\n".join(parts)


def render(spec):
    check(spec)
    title = escape(spec["title"])
    header = f"<h1>{title}</h1>"
    if spec.get("context"):
        header += f'\n<p class="soft">{escape(spec["context"])}</p>'
    questions = "\n".join(
        render_question(question, number)
        for number, question in enumerate(spec["questions"], 1)
    )
    # Questions go last because their HTML isn't escaped.
    page = TEMPLATE.read_text(encoding="utf-8")
    page = page.replace("<!-- TITLE -->", title)
    page = page.replace("<!-- HEADER -->", header)
    return page.replace("<!-- QUESTIONS -->", questions)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("spec", type=Path, help="JSON file of questions")
    parser.add_argument("-o", "--output", type=Path, help="HTML file to write")
    args = parser.parse_args()
    output = args.output or args.spec.with_suffix(".html")
    try:
        if output.resolve() == args.spec.resolve():
            raise SpecError("The output would overwrite the questions file")
        page = render(json.loads(args.spec.read_text(encoding="utf-8")))
        output.write_text(page, encoding="utf-8")
    except (OSError, ValueError) as error:
        sys.exit(f"ask-page: {error}")
    print(output.resolve())


if __name__ == "__main__":
    main()
