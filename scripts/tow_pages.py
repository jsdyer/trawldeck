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
    return {"<!-- featured-links -->":homepage_links, "<!-- period -->":f'{summary["start"][:4]}–{summary["through"][:4]}',
            "<!-- coverage -->":coverage}


def measurement(value, unit):
    return label(value) + " " + unit if value is not None else "not recorded"


def detail(body):
    return '''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{{DESCRIPTION}}"><title>{{TITLE}} | Trawl Deck · CoolCode</title><link rel="stylesheet" href="{{ASSET_PREFIX}}style.css">{{VISIT_COUNTER}}</head>
<body data-tool-id="{{TOOL_ID}}"><a class="skip" href="#main">Skip to tow log</a><header class="top"><div class="wrap nav"><a href="https://coolcode.ca/">← CoolCode.ca</a><a href="{{ASSET_PREFIX}}">Trawl Deck ↗</a></div></header><main class="wrap detail" id="main"><h1>{{TITLE}}</h1>''' + body + '''
<h2>Source</h2><p>Clark, D. and Emberley, J., Population Ecology Division, Fisheries and Oceans Canada, Dartmouth, Nova Scotia. The summer survey publishes tow records, catches and species codes. Each log joins its mission and set number to the catch table.</p><p><a href="''' + CONFIG["source"] + '''">Maritimes Summer Research Vessel Surveys ↗</a> · <a href="https://open.canada.ca/en/open-government-licence-canada">Open Government Licence – Canada</a></p>{{COMMITMENTS}}</main><footer class="wrap"><a href="{{SOURCE_URL}}">Source code &amp; refresh instructions</a>{{ISSUE_LINK}}</footer></body></html>'''
