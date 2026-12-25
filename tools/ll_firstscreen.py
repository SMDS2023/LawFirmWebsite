#!/usr/bin/env python3
"""Put the Lotter Law contact panel and lead counter on every page.

    python3 tools/ll_firstscreen.py                  # every page
    python3 tools/ll_firstscreen.py blog/x/index.html  # one page (new posts)
    python3 tools/ll_firstscreen.py --check          # change nothing, exit 1 if a page is out of date
    python3 tools/ll_firstscreen.py --table          # list the heading each page gets
    python3 tools/ll_firstscreen.py --count-only     # add the lead counter, no visible change

Safe to run again and again: it replaces what it wrote last time (everything
between the "ll:" markers) and leaves the rest of the page alone, byte for byte.
Uses only the Python standard library, so the blog factory can call it too.

To change the panel's words, edit WORDS or TOPICS below and run it again.
"""
from __future__ import annotations

import argparse
import re
import sys
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------- words
# Any change here is a wording change on the live site: Jeff approves it first.

PHONE = {"en": "407-500-7000", "es": "407-536-7508"}  # main line, Spanish line

WORDS = {
    "sub": ("Free consultation with Lotter Law in Orlando.",
            "Consulta gratuita con Lotter Law en Orlando."),
    "call": ("Call {}", "Llame {}"),
    "text": ("Text us", "Texto"),
    "name": ("Name", "Nombre"),
    "phone": ("Phone", "Teléfono"),
    # Same consent sentence the firm already uses on /car/.
    "sms": ("I agree to receive SMS from Lotter Law at this number (optional). Msg frequency varies. "
            "Msg & data rates may apply. Reply HELP for help or STOP to unsubscribe.",
            "Acepto recibir SMS de Lotter Law en este número (opcional). La frecuencia de mensajes varía. Pueden "
            "aplicarse tarifas de mensajes y datos. Responda HELP para ayuda o STOP para cancelar la suscripción."),
    "send": ("Call me back", "Quiero que me llamen"),
    "fine": ("Sending this form does not create an attorney-client relationship.",
             "Enviar este formulario no crea una relación abogado-cliente."),
    "lang": ("Español", "English"),
    "region": ("Contact Lotter Law", "Comuníquese con Lotter Law"),
}

# topic: (English heading, Spanish heading, English text line, Spanish text line, case type)
# Case types must be ones the lead service accepts.
TOPICS = {
    "dui": ("Questions about a DUI?", "¿Preguntas sobre un DUI?",
            "a DUI", "un DUI", "DUI"),
    "toll": ("Questions about toll violations?", "¿Preguntas sobre violaciones de peaje?",
             "toll violations", "violaciones de peaje", "Traffic"),
    "license": ("Questions about your license?", "¿Preguntas sobre su licencia?",
                "my driver license", "mi licencia de conducir", "Driver License"),
    "registration": ("Questions about a tag or registration charge?", "¿Preguntas sobre un cargo de placa o registro?",
                     "a tag or registration charge", "un cargo de placa o registro", "Traffic"),
    "traffic": ("Questions about a traffic ticket?", "¿Preguntas sobre una multa de tránsito?",
                "a traffic ticket", "una multa de tránsito", "Traffic"),
    "crimtraffic": ("Questions about a criminal traffic charge?", "¿Preguntas sobre un cargo criminal de tránsito?",
                    "a criminal traffic charge", "un cargo criminal de tránsito", "Traffic"),
    "crash": ("Questions about a crash or hit and run?", "¿Preguntas sobre un choque o abandono de la escena?",
              "a crash or hit and run", "un choque o abandono de la escena", "Traffic"),
    "weapons": ("Questions about a weapons charge?", "¿Preguntas sobre un cargo de armas?",
                "a weapons charge", "un cargo de armas", "Criminal"),
    "battery": ("Questions about a battery or domestic violence charge?",
                "¿Preguntas sobre un cargo de agresión o violencia doméstica?",
                "a battery or domestic violence charge", "un cargo de agresión o violencia doméstica", "Criminal"),
    "drugs": ("Questions about a drug charge?", "¿Preguntas sobre un cargo de drogas?",
              "a drug charge", "un cargo de drogas", "Criminal"),
    "theft": ("Questions about a theft charge?", "¿Preguntas sobre un cargo de hurto o robo?",
              "a theft charge", "un cargo de hurto o robo", "Criminal"),
    "seal": ("Questions about clearing your record?", "¿Preguntas sobre limpiar su récord?",
             "clearing my record", "limpiar mi récord", "Criminal"),
    "probation": ("Questions about probation?", "¿Preguntas sobre la libertad condicional (probation)?",
                  "probation", "mi libertad condicional", "Criminal"),
    "criminal": ("Questions about a criminal case?", "¿Preguntas sobre un caso criminal?",
                 "a criminal case", "un caso criminal", "Criminal"),
    "general": ("Questions about your case?", "¿Preguntas sobre su caso?",
                "my case", "mi caso", "Other"),
}

# First match wins, tested against the page's path. Order matters: the
# narrow subjects come before the broad ones.
RULES = [
    ("seal", r"seal|expung|clear-your-record|mugshot"),
    ("probation", r"probation"),
    ("toll", r"toll"),
    ("dui", r"dui|dwi|intox|breath|hgn|sfst|interlock|formal-review|asleep-behind"),
    ("crash", r"hit-and-run|leav(e|ing)-scene|crash-investigation"),
    ("registration", r"registration|license-plate-frames"),
    ("license", r"licen[sc]e-(suspension|restoration)|suspended|go/license|dwls|hto|dl-number"),
    ("weapons", r"weapon|firearm|concealed|uscca"),
    ("battery", r"dv(\.html|/)|domestic|battery|assault"),
    ("drugs", r"drug|marijuana|cannabis"),
    ("theft", r"theft|burglary|stolen|restitution"),
    ("crimtraffic", r"reckless|racing|fleeing|criminal-traffic"),
    ("traffic", r"speed|traffic|careless|ticket|tint|left-lane|moving-violation|insurance|school-zone|driverless"),
    ("criminal", r"criminal|arrest|probable-cause|warrant|court|motion|hearsay|richardson|suppress|resist|"
                 r"stand-your-ground|castle|eyewitness|pretrial|pre-trial|disorderly|stop|search|evidence|other-crimes|flock"),
]
# Pages whose address does not say what they are about.
PINNED = {
    "index.html": "general", "es/index.html": "general", "blog/start-here/index.html": "general",
    "blog/withhold-wildcard-drug-offender-probation/index.html": "drugs",
    "blog/veterans-treatment-court-orlando/index.html": "criminal",
    "blog/florida-laws-july-2025/index.html": "general",
    "blog/careless-driving-chain-reaction-not-guilty/index.html": "traffic",
    "blog/single-incident-dv-injunction-sb32-florida/index.html": "battery",
    "blog/disorderly-conduct-intoxication-defense/index.html": "criminal",
    "blog/crimes-of-moral-turpitude-florida/index.html": "criminal",
    "blog/discovery-delays-ongoing-investigation/index.html": "criminal",
    "blog/withhold-wisdom-prior-withholds-not-convictions/index.html": "criminal",
    "blog/florida-privacy-rights-beyond-miranda/index.html": "criminal",
    "blog/restitution-evidence-florida/index.html": "criminal",
    "blog/driverless-cars-no-steering-wheel-florida/index.html": "general",
    "blog/fhp-champions-gate-grand-theft-charges/index.html": "general",
    "blog/orange-county-court-data-15000-records/index.html": "general",
    "blog/police-liability-bad-decisions-florida/index.html": "general",
    "blog/ai-criminal-defense-judicial-system/index.html": "general",
    "blog/data-driven-defense-weekly-court-filings/index.html": "general",
    "blog/help-family-member-find-criminal-lawyer-orlando/index.html": "criminal",
}

# Pages that get nothing, and why. Everything else must have the panel.
SKIP = {
    "blog/domestic-violence-defense-guide/index.html": "instant redirect",
    "blog/dui-defense-guide/index.html": "instant redirect",
    "blog/theft-defense-guide/index.html": "instant redirect",
    "es/practice-areas/dv.html": "instant redirect",
    "practice-areas/dv.html": "instant redirect",
    "intox8000_Anomalies/index.html": "instant redirect",
}
# Internal files, not visitor pages.
SKIP_FOLDERS = ("reports/",)

ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" '
        'aria-hidden="true"><path d="{}"/></svg>')
ICON_CALL = ICON.format("M3 5a2 2 0 0 1 2-2h3.3l2 5-2.6 1.6a11 11 0 0 0 5.7 5.7L15 12.7l5 2V19a2 2 0 0 1-2 2A15 15 0 0 1 3 5z")
ICON_TEXT = ICON.format("M21 12c0 4.4-4 8-9 8a10 10 0 0 1-4.3-1L3 20l1.4-3.7A7.5 7.5 0 0 1 3 12c0-4.4 4-8 9-8s9 3.6 9 8z")


# --------------------------------------------------------------------- panel

def topic_for(rel: str) -> str:
    if rel in PINNED:
        return PINNED[rel]
    for topic, pattern in RULES:
        if re.search(pattern, rel, re.I):
            return topic
    return "general"


def page_label(rel: str) -> str:
    """Short name of a page, put in the text message so the text can be traced."""
    label = re.sub(r"(/index)?\.html$", "", rel)
    label = re.sub(r"^blog/", "", label)
    return "home" if label == "index" else label


def panel_html(rel: str, lang: str, panel_id: str = "ll-contact", place: str = "first_screen") -> str:
    """The contact panel for one page, in one language, with the other built in."""
    topic = TOPICS[topic_for(rel)]
    first, other = (1, 0) if lang == "es" else (0, 1)
    langs = ("en", "es")

    def both(key: str, tag: str, attrs: str = "", fill: bool = False) -> str:
        """One element showing this language, carrying the other in data-alt."""
        pair = [w.format(PHONE[langs[i]]) if fill else w for i, w in enumerate(WORDS[key])]
        return f'<{tag}{attrs} data-alt="{escape(pair[other])}">{escape(pair[first], quote=False)}</{tag}>'

    def tel(i: int) -> str:
        return f"tel:{PHONE[langs[i]]}"

    def sms(i: int) -> str:
        opener = ("Hi, I have a question about {}. [page: {}]", "Hola, tengo una pregunta sobre {}. [página: {}]")[i]
        return f"sms:{PHONE[langs[i]]}?&body={quote(opener.format(topic[2 + i], page_label(rel)))}"

    def links(make) -> str:
        return f'href="{escape(make(first))}" data-alt-href="{escape(make(other))}"'

    # The inline version is the form alone, for a section lower down that
    # already has its own heading and phone links.
    inline = " ll-inline" if place != "first_screen" else ""
    heading = "" if inline else (
        '<div class="ll-lead">'
        f'<p class="ll-h" data-alt="{escape(topic[other])}">{escape(topic[first], quote=False)}</p>'
        f'{both("sub", "p", """ class="ll-s" """.rstrip())}'
        f'{both("lang", "button", f""" type="button" class="ll-lang" lang="{langs[other]}" hidden""")}'
        "</div>\n")
    buttons = "" if inline else (
        '<div class="ll-now">'
        f'<a class="ll-b ll-call" {links(tel)}>{ICON_CALL}{both("call", "span", fill=True)}</a>'
        f'<a class="ll-b ll-text" {links(sms)}>{ICON_TEXT}{both("text", "span")}</a>'
        "</div>\n")
    return (
        f'<section class="ll{inline}" id="{panel_id}" data-ll="{place}" data-lang="{lang}" lang="{lang}" '
        f'data-case="{topic[4]}" aria-label="{escape(WORDS["region"][first])}" data-nosnippet>\n'
        '<div class="ll-in">\n'
        f'{heading}{buttons}'
        '<form class="ll-f" novalidate>'
        '<div class="ll-row">'
        f'<label class="ll-field">{both("name", "span")}<input type="text" name="name" autocomplete="name" required></label>'
        f'<label class="ll-field">{both("phone", "span")}<input type="tel" name="phone" autocomplete="tel" required></label>'
        "</div>"
        f'<label class="ll-sms"><input type="checkbox" name="sms">{both("sms", "span")}</label>'
        f'{both("send", "button", """ type="submit" class="ll-send" """.rstrip())}'
        '<div class="ll-trap" aria-hidden="true"><input type="text" name="website" tabindex="-1" autocomplete="off"></div>'
        '<p class="ll-note" role="status" tabindex="-1"></p>'
        f'{both("fine", "p", """ class="ll-fine" """.rstrip())}'
        "</form>\n</div>\n</section>")


# --------------------------------------------------------------------- pages

MARK = "<!-- ll:{0} -->{1}<!-- /ll:{0} -->"


def strip_old(html: str) -> str:
    """Remove everything this tool wrote before. The inline form keeps its place."""
    html = re.sub(r"<!-- ll:inline -->.*?<!-- /ll:inline -->", "<!--LL-INLINE-->", html, flags=re.S)
    return re.sub(r"\n?<!-- ll:([a-z]+) -->.*?<!-- /ll:\1 -->", "", html, flags=re.S)


def page_lang(rel: str) -> str:
    return "es" if rel.startswith("es/") else "en"


def rebuild(rel: str, html: str, count_only: bool = False) -> str:
    """Return the page with an up-to-date counter and panel."""
    html = strip_old(html)
    if rel in SKIP or rel.startswith(SKIP_FOLDERS):
        return html
    if not count_only:
        # The landing pages' embedded Jotform becomes the firm's own short form,
        # so those leads reach the same place and carry their page.
        html = re.sub(r'<iframe\b[^>]*id="JotFormIFrame-[^>]*>\s*</iframe>', "<!--LL-INLINE-->", html)
        # Helper scripts left behind by Jotform embeds.
        html = re.sub(r"[ \t]*<script[^>]*for-form-embed-handler\.js[^>]*></script>\r?\n?", "", html)
        html = re.sub(r"[ \t]*<script>\s*window\.jotformEmbedHandler\([^<]*</script>\r?\n?", "", html)
    inline = panel_html(rel, page_lang(rel), "ll-contact-2", "page_form")
    html = html.replace("<!--LL-INLINE-->", MARK.format("inline", "\n" + inline + "\n"))
    # 404.html is served at any depth, so it needs addresses from the root.
    up = "/" if rel == "404.html" else "../" * rel.count("/")

    head = f'<script defer src="{up}assets/ll-track.js"></script>'
    if not count_only:
        head = f'<link rel="stylesheet" href="{up}assets/ll.css">{head}<script defer src="{up}assets/ll.js"></script>'
    close = re.search(r"[ \t]*</head>", html)
    if not close:
        raise ValueError(f"{rel}: no </head>")
    html = html[:close.start()] + MARK.format("head", head).lstrip() + "\n" + html[close.start():]
    if count_only:
        return html

    # Older bars pinned to the bottom of the phone screen. ll.css hides them on
    # phones, where the new bar does their job.
    html = re.sub(r'(<div class=")(?!ll-old-bar)(fixed bottom-0 left-0 right-0 [^"]*md:hidden)', r"\1ll-old-bar \2", html)

    panel = MARK.format("panel", "\n" + panel_html(rel, page_lang(rel)) + "\n")
    body = re.search(r"<body[^>]*>", html)
    if not body:
        raise ValueError(f"{rel}: no <body>")
    # Straight after the site header (or menu). Pages without one: top of the
    # body, after the tag manager's noscript block.
    header = re.search(r"</header>", html[body.end():]) or re.search(r"</nav>", html[body.end():])
    first_title = re.search(r"<h1", html[body.end():])
    if header and (not first_title or header.start() < first_title.start()):
        at = body.end() + header.end()
    else:
        noscript = re.match(r"\s*(<!--.*?-->\s*)*<noscript>.*?</noscript>(\s*<!-- End Google Tag Manager \(noscript\) -->)?",
                            html[body.end():], re.S)
        at = body.end() + (noscript.end() if noscript else 0)
    return html[:at] + "\n" + panel + html[at:]


def all_pages() -> list[str]:
    return sorted(p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*.html")
                  if not {".git", "node_modules", "output"} & set(p.relative_to(ROOT).parts)
                  and not p.relative_to(ROOT).as_posix().startswith(SKIP_FOLDERS))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pages", nargs="*", help="page paths from the site root; default is every page")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--table", action="store_true")
    ap.add_argument("--count-only", action="store_true")
    args = ap.parse_args()

    changed = 0
    for rel in args.pages or all_pages():
        if args.table:
            print(f"{SKIP.get(rel) or TOPICS[topic_for(rel)][0]}\t{rel}")
            continue
        path = ROOT / rel
        # newline="" keeps each file's own line endings.
        with path.open(encoding="utf-8", newline="") as f:
            old = f.read()
        new = rebuild(rel, old, args.count_only)
        if new != old:
            changed += 1
            if args.check:
                print(f"out of date: {rel}")
            else:
                with path.open("w", encoding="utf-8", newline="") as f:
                    f.write(new)
    if not args.table:
        print(f"{changed} page(s) {'out of date' if args.check else 'changed'}")
    return 1 if args.check and changed else 0


if __name__ == "__main__":
    sys.exit(main())
