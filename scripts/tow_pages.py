"""Build a small, linked directory of fully readable survey logs."""
from datetime import date
from html import escape
import json
from history import histories, comparison
from pathlib import Path

CONFIG = json.loads((Path(__file__).resolve().parents[1] / "config/survey.json").read_text())


def label(value):
    if value is None:
        return "Not recorded"
    if 0 < abs(value) < 0.001:
        return f"{value:.3g}"
    return f"{value:,.3f}".rstrip("0").rstrip(".")


def weigh_example(tow):
    examples = {
        "NED2020025-67": (4511, 2550, "pieces", "Compare short-fin squid with American lobster"),
        "NED1993190-37": (60, 30, "kg", "Compare Atlantic herring with Atlantic halibut"),
        "TEL2023010-149": (64, 6611, "pieces", "Compare capelin with common sea cucumber"),
    }
    if tow["id"] not in examples:
        return ""
    a, b, unit, label = examples[tow["id"]]
    if not {a, b} <= {code for code, kg, pieces in tow["catch"] if kg and pieces}:
        raise ValueError("Check the featured catch comparison for " + tow["id"])
    query = f'year={tow["day"][:4]}&tow={tow["id"]}&measure={unit}&pair={a}.{b}'
    return f'<p><a href="../../?{escape(query)}">{label} →</a></p>'


def squid_example(tow):
    """Keep the reverse calculation tied to the actual archived row."""
    if tow["id"] != "NED2017020-116":
        return ""
    squid = next((r for r in tow["catch"] if str(r[0]) == "4511"), None)
    distance = tow["distance"]
    if not distance or not squid or None in squid[1:]:
        return ""
    _, kg, count = squid
    scale = distance / 1.75
    return (f'<aside class="calculation"><h2>How can a count include part of a squid?</h2>'
            f'<p>The survey reports {label(count)} short-fin squid weighing {label(kg)} kg. '
            'One way to compare nets dragged different distances is to scale each catch to the same tow length. '
            'DFO describes a standard distance of 1.75 nautical miles.</p>'
            f'<p>This tow covered {distance:g} nautical miles. Try reversing that adjustment.</p>'
            f'<strong>{label(count)} × {distance:g} ÷ 1.75 ≈ {count*scale:,.0f} squid</strong>'
            f'<strong>{label(kg)} kg × {distance:g} ÷ 1.75 ≈ {kg*scale:,.2f} kg</strong>'
            '<p>Both numbers fit that explanation. They are estimates reconstructed from the published row. '
            'The archive gives no separate deck tally that would confirm every adjustment.</p>'
            '<a href="https://coolcode.ca/field-notes/scotian-shelf-survey-catches/">Read the Field Note and check the original survey records →</a></aside>')


def tow_pages(root, stage, tool, render):
    read = lambda path: json.loads(path.read_text())
    data = root / "web/data"
    summary = read(data / "status.json")
    taxa = read(data / "index.json")["taxa"]
    folder = stage / "results"
    folder.mkdir()
    links = []
    canonical = "https://coolcode.ca" + tool["url"]
    is_official = tool["source"] == "https://github.com/jsdyer/" + tool["id"]
    urls = [canonical,canonical + "results/"]
    history = histories(data,stage,CONFIG)
    slug = "cod-and-lobster"
    title = "How often did survey nets bring up cod and lobster off Nova Scotia?"
    target = folder / slug
    target.mkdir()
    info = dict(tool,title=title,description="Compare the share of summer research tows reporting Atlantic cod and American lobster. Open each year on a map.",url=tool["url"]+"results/"+slug+"/")
    (target / "index.html").write_text(render(detail(comparison(history)),info,"../../"))
    links.append((slug,title))
    urls.append(canonical+"results/"+slug+"/")
    for item in CONFIG["logs"]:
        year = item["id"][3:7]
        tows = read(data / (year + ".json"))
        tow = next(t for t in tows if t["id"] == item["id"])
        title = item["title"]
        rows = []
        for code,mass,pieces in sorted(tow["catch"], key=lambda r: -(r[1] if r[1] is not None else -1)):
            common, sci = taxa[str(code)]
            name = f'<a href="../../?year={year}&amp;tow={tow["id"]}&amp;taxon={code}#explore">{escape(common or sci or str(code))}</a>'
            if common and sci:
                name += "<small>" + escape(sci) + "</small>"
            rows.append(f"<tr><td>{name}</td><td>{label(mass)}</td><td>{label(pieces)}</td></tr>")
        day = date.fromisoformat(tow["day"]).strftime("%B %d, %Y").replace(" 0"," ")
        intro = (f"Research tow {tow['id']} began on {day} at {tow['lat']:.3f}° N, {abs(tow['lon']):.3f}° W. "
                 f"DFO’s catch table has {len(rows)} identified entries for this tow.")
        facts = " · ".join((tow["gear"], f"Stratum {tow['stratum']}",
                "Depth " + measurement(tow["depth"], "m"), "Duration " + measurement(tow["duration"], "min"),
                "Distance " + measurement(tow["distance"], "nmi")))
        body = (f'<p>{escape(intro)}</p><p>{escape(facts)}</p>'
                f'<p>Surface temperature {measurement(tow["surface"],"°C")} · Bottom temperature {measurement(tow["bottom"],"°C")}</p>'
                f'<p><a class="open-map" href="../../?year={year}&amp;tow={tow["id"]}">Open this tow on the chart →</a></p>'
                f'{weigh_example(tow)}{squid_example(tow)}'
                '<h2>Recorded catch</h2><p>DFO reports weights in kilograms. The published piece counts can include decimals.</p>'
                '<div class="tablescroll"><table><thead><tr><th scope="col">Species or taxonomic group</th><th scope="col">Weight (kg)</th>'
                '<th scope="col">Pieces</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>'
                '<p><a href="../">Browse survey tow logs</a></p>')
        slug = item["slug"]
        target = folder / slug
        target.mkdir()
        page_tool = dict(tool,title=title,description=intro,url=tool["url"] + "results/" + slug + "/")
        (target / "index.html").write_text(render(detail(body), page_tool, "../../"))
        links.append((slug,title))
        urls.append(canonical + "results/" + slug + "/")
    directory = "Maritimes research trawl survey tow logs"
    intro = "Read individual research tow logs for the Scotian Shelf and Bay of Fundy, including catch weights, gear, depth and source coordinates."
    items = "".join(f'<li><a href="./{slug}/">{escape(title)}</a></li>' for slug,title in links)
    body = "<p>" + intro + "</p><ul>" + items + '</ul><p><a class="open-map" href="../">Explore the full survey chart →</a></p>'
    (folder / "index.html").write_text(render(detail(body),dict(tool,title=directory,description=intro,url=tool["url"] + "results/"),"../"))
    if is_official:
        entries = "".join(f'<url><loc>{escape(url)}</loc></url>' for url in urls)
        (stage / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + entries + '</urlset>\n')
    homepage_links = "<ul>" + "".join(f'<li><a href="./results/{slug}/">{escape(title)}</a></li>' for slug,title in links) + '</ul><a href="./results/">All featured tow logs →</a>'
    coverage = (f'This archive holds {summary["records"]:,} tow starts between {summary["start"]} and {summary["through"]}, '
                f'with {summary["catches"]:,} identified catch entries. The current archive was retrieved {escape(summary["retrieved"])}.')
    if summary.get("checked_at"):
        coverage += f' CoolCode last checked the DFO archive on {escape(summary["checked_at"][:10])} (UTC).'
    return {"<!-- net-archive -->":escape(summary["archive"]), "<!-- net-retrieved -->":escape(summary["retrieved"]),
            "<!-- featured-links -->":homepage_links, "<!-- period -->":f'{summary["start"][:4]}–{summary["through"][:4]}',
            "<!-- coverage -->":coverage}


def measurement(value, unit):
    return label(value) + " " + unit if value is not None else "not recorded"


def detail(body):
    return '''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{{DESCRIPTION}}"><title>{{TITLE}} | Trawl Deck · CoolCode</title><meta name="theme-color" content="#153d50"><link rel="icon" href="{{ASSET_PREFIX}}trawl.svg" type="image/svg+xml"><link rel="stylesheet" href="{{ASSET_PREFIX}}style.css">{{VISIT_COUNTER}}</head>
<body data-tool-id="{{TOOL_ID}}"><a class="skip" href="#main">Skip to tow log</a><header class="top"><div class="wrap nav"><a href="https://coolcode.ca/">← CoolCode.ca</a><a class="log-brand" href="{{ASSET_PREFIX}}"><img src="{{ASSET_PREFIX}}trawl.svg" width="40" height="40" alt="">Trawl Deck</a></div></header><main class="wrap detail" id="main"><h1>{{TITLE}}</h1>''' + body + '''
<h2>Source</h2><p>Clark, D. and Emberley, J., Population Ecology Division, Fisheries and Oceans Canada, Dartmouth, Nova Scotia. The summer survey publishes tow records, catches and species codes. Each log joins its mission and set number to the catch table.</p><p><a href="''' + CONFIG["source"] + '''">Maritimes Summer Research Vessel Surveys ↗</a> · <a href="https://open.canada.ca/en/open-government-licence-canada">Open Government Licence – Canada</a></p>{{COMMITMENTS}}</main><footer class="wrap"><a href="{{SOURCE_URL}}">Source code &amp; refresh instructions</a>{{ISSUE_LINK}}</footer></body></html>'''
