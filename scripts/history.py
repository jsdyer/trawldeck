"""Count distinct survey tows with positive evidence for each DFO code."""
import json


def summarize(tows):
    groups = {}
    for tow in tows:
        seen = set()
        for code, kg, pieces in tow["catch"]:
            if code in seen:
                raise ValueError("Duplicate catch code in tow " + tow["id"])
            seen.add(code)
            row = groups.setdefault(str(code), dict(entries=0, positive=0, largest=None, tow=None))
            row["entries"] += 1
            if (kg or 0) > 0 or (pieces or 0) > 0:
                row["positive"] += 1
            if (kg or 0) > (row["largest"] or 0):
                row.update(largest=kg, tow=tow["id"])
    return dict(total=len(tows), groups=groups)


def histories(data, stage, config):
    index = json.loads((data / "index.json").read_text())
    history = {year: summarize(json.loads((data / f"{year}.json").read_text()))
               for year in index["years"]}
    observed = set().union(*(s["groups"] for s in history.values()))
    if not set(config["shortcuts"]) <= observed or str(config["default_code"]) not in observed:
        raise ValueError("Check featured codes against the survey archive")
    # Fetch only the chosen code. The initial page needs one small file,
    # even when the survey covers hundreds of other groups.
    folder = stage / "data/history"
    folder.mkdir()
    for code in observed:
        series = [dict(year=y, total=s["total"], **s["groups"].get(code, {})) for y,s in history.items()]
        (folder / f"{code}.json").write_text(json.dumps(series, separators=(",", ":")))
    index.update(defaultCode=config["default_code"], shortcuts=config["shortcuts"],
                 observed=sorted(observed, key=int))
    (stage / "data/index.json").write_text(json.dumps(index, separators=(",", ":")))
    return history


def comparison(history):
    def count(s, code):
        return s["groups"].get(code, {}).get("positive", 0)

    def sentence(year):
        s = history[year]
        return (f'In {year}, {count(s,"10")} of {s["total"]} research tows recorded Atlantic cod '
                f'and {count(s,"2550")} recorded American lobster.')

    def cell(y, s, code):
        n = count(s,code)
        share = 100 * n / s["total"]
        name = "Atlantic cod" if code == "10" else "American lobster"
        return (f'<td><a href="../../?year={y}&amp;taxon={code}#explore" aria-label="{name} in {y}, '
                f'{n} of {s["total"]} tows, {share:.1f}%">{n} · {share:.1f}%</a></td>')

    first, last = min(history), max(history)
    smallest = min(history, key=lambda y:history[y]["total"])
    lines, rows = [], []
    for y,s in history.items():
        rows.append(f'<tr><th scope="row">{y}</th><td>{s["total"]}</td>{cell(y,s,"10")}{cell(y,s,"2550")}</tr>')
    for code,color in [("10","#11645f"),("2550","#b14c12")]:
        segments, segment = [], []
        for y,s in history.items():
            if y-1 not in history and segment:
                segments.append(segment)
                segment = []
            segment.append(f'{58+600*(y-first)/max(1,last-first):.2f},{228-200*count(s,code)/s["total"]:.2f}')
        for points in segments+[segment]:
            lines.append(f'<polyline fill="none" stroke="{color}" stroke-width="3" points="{" ".join(points)}"/>')
    ticks = ''.join(f'<text x="50" y="{234-v*2}" text-anchor="end">{v}%</text>'
                    f'<path d="M58 {228-v*2}h600" stroke="#b5c3b6"/>' for v in (0,25,50,75,100))
    dates = ''.join(f'<text x="{58+600*(y-first)/max(1,last-first)}" y="255" text-anchor="middle">{y}</text>'
                    for y in range(first,last+1,10))
    return (f'<p>{sentence(first)} {sentence(last)} A tow can count for both. Select a percentage below to see '
            'the map and inspect the original entries for that summer.</p>'
            f'<p><a class="open-map" href="../../?year={last}&amp;taxon=2550#explore">Map lobster in {last} →</a> '
            f'<a href="../../?year={first}&amp;taxon=10#explore">Map cod in {first} →</a></p>'
            '<h2>Share of all summer tows with a positive weight or count</h2>'
            '<p><strong style="color:#11645f">Atlantic cod (teal)</strong> · '
            '<strong style="color:#a24212">American lobster (orange)</strong></p>'
            f'<svg viewBox="0 0 690 270" role="img" aria-label="Annual percentages for both species. Exact values follow in the table." '
            f'style="width:100%;font-size:17px;fill:#153743">{ticks}{dates}{"".join(lines)}</svg>'
            f'<p><strong>Why the sharp swings?</strong> Check how many tows went into each point. In {smallest}, '
            f'the archive contains only {history[smallest]["total"]} tows. A change in one record can move the percentage considerably.</p>'
            '<h2>Did lobster replace cod?</h2><p>These records alone cannot tell us. The crews sampled different places and used '
            'different gear over time. A missing entry could mean the animal went unrecorded. A net also samples only part '
            'of the water. Estimating how many animals lived across the shelf takes more than counting these tows.</p>'
            '<p>For each summer, divide the number of tows with a positive reported weight or piece count for the chosen '
            'code by all archived tows that summer, including those without identified catches. DFO codes are 10 for Atlantic cod '
            'and 2550 for American lobster. Each tow counts once per code regardless of the size of its catch.</p>'
            '<div class="tablescroll"><table class="comparison"><caption>Number of qualifying tows and percentage of all tows</caption>'
            '<thead><tr><th>Year</th><th>All tows</th><th>Cod</th><th>Lobster</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div><p><a href="../">Browse survey tow logs</a></p>')
