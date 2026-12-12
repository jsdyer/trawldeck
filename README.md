# Trawl Deck

[Explore the survey chart](https://coolcode.ca/trawldeck/) · [Compare fishing seasons](https://coolcode.ca/trawldeck/?view=effort) · [Compare cod and lobster](https://coolcode.ca/trawldeck/results/cod-and-lobster/) · [Read a tow log](https://coolcode.ca/trawldeck/results/)

Select a year, taxon and tow in Fisheries and Oceans Canada's Maritimes Summer Research Vessel Survey archive. The chart plots reported start coordinates. Each tow log displays the recorded gear, depth, duration, distance, temperatures and published catch table. A permanent link reopens any chosen tow.

<!-- coolcode:guide -->
Try American lobster in 1970 and 2023. Pick a bar to change summers, then open the largest recorded weight or choose a dot to read the tow log. Follow any catch table name across the archive. Check how many tows underlie each percentage, especially the two in 2021. For a different view, open Fishing hours and choose a coast, gear type and two years. Tap a month to compare estimated hours in the same rectangle.
<!-- /coolcode:guide -->

## Sources and interpretation

Clark, D. and Emberley, J., Population Ecology Division, Fisheries and Oceans Canada, Dartmouth, Nova Scotia. [Maritimes Summer Research Vessel Surveys](https://open.canada.ca/data/en/dataset/1366e1f1-e2c8-4905-89ae-e10f1be0a164). Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). Coastline polygons come from the [Natural Earth 1:50m public-domain land layer](https://www.naturalearthdata.com/downloads/50m-physical-vectors/50m-land/).

The source archive's included spreadsheet defines `GSINF.DEPTH` in metres, `DUR` in minutes, `DIST` in nautical miles, `SURF_TEMP` and `BOTT_TEMP` in °C. `GSCAT.TOTWGT` is kilograms and `TOTNO` is pieces. The tool preserves published values, including fractional counts and recorded zeros. The display rounds to three decimal places and retains small, nonzero values. Some tows have no identified catches. Selecting a taxon selects rows by code, even when the reported mass or count is zero or missing.

The app joins the tables on both `MISSION` and `SETNO`, then resolves `GSCAT.SPEC` through `GSSPECIES.CODE`. The initial archive had 9,437 unique tows across 54 summers, 139,465 identified catch rows and two blank catch rows with no code, weight or count. Conditions measure each tow, so the map uses its start point, not a reconstructed path. For population estimates, DFO uses survey design, strata and other adjustments. The initial CSV ended August 7, 2023. The latest available observation date appears on the tool and in its data receipt. DFO publishes subsequent survey reports separately.

The history counts a tow once for a DFO code if its reported weight or piece count exceeds zero. A zero weight with a positive piece count qualifies. The denominator includes every archived tow that summer, even one without an identified catch. Map dots include all matching entries, with radius proportional to the square root of reported weight relative to the largest in that year and a minimum visible size for small, missing or zero values. Largest means the largest positive reported weight for that code in one tow, with ties opening the first in file order. A code may group animals or overlap another code. Changes in reporting, places sampled, gear or effort can move these shares. They cannot establish changes in population size.

The build creates one small annual history file per observed code from the same year tables as the map. The cod and lobster comparison uses DFO codes 10 and 2550. Its static table links every year back to the matching map. The nine selected logs and the comparison remain readable without JavaScript.

All survey filtering runs locally. Opening a new year or species fetches its static file from CoolCode. Each tow link encodes year, tow ID and any taxon filter in the URL. Reading a link sends its query to the site as part of the normal page request.

## Expand or customize

To add a fishing area, follow [Monthly apparent fishing effort](#monthly-apparent-fishing-effort) below, push the reviewed configuration and run the effort check in Actions. The regular workflow tests the interface and publishes the validated snapshot. To redraw the optional locator maps, run `python3 scripts/effort_map.py`. For bounds outside the two locator maps, the view shows the coordinates alone.

Edit `config/survey.json` to set the reviewed official archive, choose the default tow ID and matching `default_code`, add code-to-label pairs to `shortcuts`, or add a field log with a unique slug, mission-set ID and a descriptive title. Every year, tow, taxon filter and measurement in the interface derives from the actual source tables. The importer validates the three joined tables in a staging directory before replacing the saved edition. A schema change or an unexpected loss of observation coverage stops publication for review. Use the true retrieval date for a saved archive. Review any scope change and regional chart bounds before publishing.

```sh
python3 scripts/import_survey.py
# Or reproduce using an existing downloaded CSV ZIP
python3 scripts/import_survey.py --zip /path/to/SUMMER_csv.zip --retrieved 2026-12-02
# Optional coastline regeneration from the pinned Natural Earth release
python3 scripts/prepare_coast.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m http.server --directory dist
```

The Pages workflow checks the official ZIP on January 10, April 10, July 10 and October 10 at 15:23 UTC. To check it sooner, open **Actions → Browser tool · Check and publish → Run workflow** on `main` and enable **Retrieve and validate the DFO tow archive**. Ordinary builds stay offline. The workflow saves a validated change after its tests pass, including Chromium at phone and desktop widths. The [schedule guard](.github/workflows/schedule-guard.yml) checks GitHub’s activity status, and CoolCode’s independent watchdog monitors the work and published receipt.

[The archive receipt](https://coolcode.ca/trawldeck/data/status.json) separates the time of the latest successful online check (`checked_at`), the original retrieval date of the current bytes (`retrieved`), and the latest tow observation date in the archive (`through`). An unchanged ZIP can advance `checked_at` while retaining both other dates. A local ZIP import does not record a new online check.

Run `python3 -m pip install -r tests/browser-requirements.txt`, `python3 -m playwright install chromium` and `python3 tests/browser_smoke.py` to run the browser checks locally.

## Survey logo and squid example

The homepage and tow logs share `web/trawl.svg`, also used in the CoolCode directory. The [2017 squid example](https://coolcode.ca/trawldeck/results/squid-2017/) reverses a possible distance adjustment using the published distance, weight and count for NED2017020-116. The table preserves DFO’s values. If this row changes, review the headline in `config/survey.json`, the linked Field Note and the browser assertions. Run the build and browser checks above, then push to main for Pages.

## Monthly apparent fishing effort

[Powered by Global Fishing Watch.](https://globalfishingwatch.org/) [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Trawl Deck requests spatially aggregated [4Wings reports](https://globalfishingwatch.org/our-apis/documentation/docs/v3/4wings/report) from the public AIS fishing effort dataset, grouped by month and gear. CoolCode rounds hours to two decimal places and computes totals. These are estimates from vessel signals. Coverage changes through time, especially for smaller boats. They do not measure landings, population or the research survey's sampling effort.

In GitHub Actions, set the repository secret `GLOBAL_FISHING_WATCH_TOKEN`. The scheduled Pages workflow includes the reports in its existing quarterly check. To refresh them alone, run it on main with **Check monthly apparent fishing hours by area** selected. Offline builds use `records/effort.json`, copied to [data/effort.json](https://coolcode.ca/trawldeck/data/effort.json). Change the list of study rectangles in `config/effort.json` with a unique id, a descriptive name and [west, south, east, north] bounds in degrees. A region is a sampling window, not a jurisdiction. Only completed months ending at least five days ago are requested. Requests cover at most 11 months each, one at a time. New areas start at the configured first month. Later refreshes check the last 18 months again and keep older history. To recheck all historical estimates, run the importer in a private working copy with the previous record moved aside, compare coverage and restore the saved record on any failure. Missing estimates are excluded from both sums, with the number of common months shown beside the chart. A separate total is calculated before rounding for all gear. Use the “Link to this view” address to reopen both years and the selected month. The collector rejects duplicate months per gear or disappearing coverage before replacing its saved release. Never commit the token or put it in a client. Downstream charts must display the linked credit above and respect the noncommercial licence.
