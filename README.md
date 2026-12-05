# Trawl Deck

[Explore the survey chart](https://coolcode.ca/trawldeck/) · [Read a tow log](https://coolcode.ca/trawldeck/results/)

Select a year, taxon and tow in Fisheries and Oceans Canada's Maritimes Summer Research Vessel Survey archive. The chart plots reported start coordinates. Each tow log displays the recorded gear, depth, duration, distance, temperatures and published catch table. A permanent link reopens any chosen tow.

<!-- coolcode:guide -->
Choose a summer and a fish or invertebrate to map tows with a corresponding catch entry. Click a start point or choose a mission and set from the tow list to inspect weights and surface and bottom temperatures. The archive includes published zeros, missing measurements and some fractional piece counts.
<!-- /coolcode:guide -->

## Sources and interpretation

Clark, D. and Emberley, J., Population Ecology Division, Fisheries and Oceans Canada, Dartmouth, Nova Scotia. [Maritimes Summer Research Vessel Surveys](https://open.canada.ca/data/en/dataset/1366e1f1-e2c8-4905-89ae-e10f1be0a164). Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). Coastline polygons come from the [Natural Earth 1:50m public-domain land layer](https://www.naturalearthdata.com/downloads/50m-physical-vectors/50m-land/).

The source archive's included spreadsheet defines `GSINF.DEPTH` in metres, `DUR` in minutes, `DIST` in nautical miles, `SURF_TEMP` and `BOTT_TEMP` in °C. `GSCAT.TOTWGT` is kilograms and `TOTNO` is pieces. The tool preserves published values, including fractional counts and recorded zeros. The display rounds to three decimal places and retains small, nonzero values. Some tows have no identified catches. Selecting a taxon selects rows by code, even when the reported mass or count is zero or missing.

The app joins the tables on both `MISSION` and `SETNO`, then resolves `GSCAT.SPEC` through `GSSPECIES.CODE`. The initial archive had 9,437 unique tows across 54 summers, 139,465 identified catch rows and two blank catch rows with no code, weight or count. Conditions measure each tow, so the map uses its start point, not a reconstructed path. For population estimates, DFO uses survey design, strata and other adjustments. The initial CSV ended August 7, 2023. The latest available observation date appears on the tool and in its data receipt. DFO publishes subsequent survey reports separately.

All survey filtering runs locally. Opening a new year fetches its static file from CoolCode. Each tow link encodes year, tow ID and any taxon filter in the URL. Reading a link sends its query to the site as part of the normal page request.

## Expand or customize

Edit `config/survey.json` to set the reviewed official archive, choose the default tow ID or add a field log with a unique slug, mission-set ID and a descriptive title. Every year, tow, taxon filter and measurement in the interface derives from the actual source tables. The importer validates the three joined tables in a staging directory before replacing the saved edition. A schema change or an unexpected loss of observation coverage stops publication for review. Use the true retrieval date for a saved archive. Review any scope change and regional chart bounds before publishing.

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
