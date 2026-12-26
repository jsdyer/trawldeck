# Trawl Deck

[Explore the survey chart](https://coolcode.ca/trawldeck/) · [Compare fishing seasons](https://coolcode.ca/trawldeck/?view=effort) · [Compare cod and lobster](https://coolcode.ca/trawldeck/results/cod-and-lobster/) · [Read a tow log](https://coolcode.ca/trawldeck/results/)

Select a year, taxon and tow in Fisheries and Oceans Canada's Maritimes Summer Research Vessel Survey archive. The chart plots reported start coordinates. Each tow log displays the recorded gear, depth, duration, distance, temperatures and published catch table. A permanent link reopens any chosen tow.

<!-- coolcode:guide -->
A 30-minute tow off Nova Scotia lists 234 short-fin squid and 41 American lobsters. Try Kilograms to see which weighed more. Open “A 1993 tie” for one Atlantic halibut and 34 Atlantic herring, each entry weighing 8 kg. Four more pairs in that tow also match on weight. Select either number for the full catch table or choose a dot on the map to try another tow.
<!-- /coolcode:guide -->

## One net, two ways to compare it

[Start with July 20, 2020](https://coolcode.ca/trawldeck/?year=2020&tow=NED2020025-67&measure=pieces&pair=4511.2550). The half-hour tow at 133.502 m lists 15 catch entries. Compare the 234 pieces of short-fin squid with 41 pieces of American lobster. Switch to [kilograms](https://coolcode.ca/trawldeck/?year=2020&tow=NED2020025-67&measure=kg&pair=4511.2550). Squid have about 5.7 times the reported count, but the lobster entry weighs about 2.8 times as much. [Open the full log](https://coolcode.ca/trawldeck/results/squid-and-lobster-2020/).

| Date and tow | Pair of DFO codes | Reported pieces | Reported kilograms |
| --- | --- | ---: | ---: |
| July 20, 2020 · NED2020025-67 | Short-fin squid (4511) and American lobster (2550) | 234 and 41 | 19.75 and 54.79 |
| July 25, 1993 · NED1993190-37 | Atlantic herring (60) and Atlantic halibut (30) | 34 and 1 | 8 and 8 |
| July 25, 1993 · NED1993190-37 | American plaice (40) and Atlantic cod (10) | 22 and 1 | 2 and 2 |
| July 22, 2023 · TEL2023010-149 | Capelin (64) and common sea cucumber (6611) | 9,841.12 and 506.831 | 40.667 and 232.406 |

In [the July 1993 tow](https://coolcode.ca/trawldeck/?year=1993&tow=NED1993190-37&measure=kg&pair=60.30), choose **Piece count** and **Next tie**. The [catch log](https://coolcode.ca/trawldeck/results/herring-and-halibut-1993/) also has three 4 kg entries. Their three possible pairings plus a pair at 8 kg and [another at 2 kg](https://coolcode.ca/trawldeck/?year=1993&tow=NED1993190-37&measure=pieces&pair=40.10) give five ties with different counts. A tie uses identical published weights before display rounding. The source measurements may themselves be rounded. The [2023 tow](https://coolcode.ca/trawldeck/?year=2023&tow=TEL2023010-149&measure=pieces&pair=64.6611) shows why a reported piece count can include fractions. Survey adjustments can affect both values.

**Choose two entries** works on any tow with at least two catch rows that have strictly positive values in both units. Other entries remain in the complete table. The opening pair uses the highest eligible piece count and the highest eligible weight among the remaining codes. Ties for a starting position favour the lower code. **Next switch** looks through the visible map tows in file order, looping once, to find another whose opening pair reverses order. **Find a tie** cycles through all exact weight matches with different piece counts in the current tow. A colour occupies its row’s fraction of the sum of the two displayed values. The multiple divides the larger by the smaller at source precision. Each graphic describes two rows only, and the animal drawings are illustrative.

The linked quantities jump to the same rows in the catch table. For the [DFO ZIP](https://api-proxy.edh-cde.dfo-mpo.gc.ca/catalogue/records/1366e1f1-e2c8-4905-89ae-e10f1be0a164/attachments/SUMMER_csv.zip) retrieved December 2, 2026, split each tow ID above into MISSION and SETNO, then look up the two SPEC values in GSCAT. Check the archive receipt below for the current edition.

To continue through summers, [open the 1970 cod example](https://coolcode.ca/trawldeck/?year=1970&tow=ATC1970175-1&taxon=10#explore). Pick a bar to change years. Check the denominator, especially the two survey tows in 2021. The separate Fishing hours tab lets you compare the same month and coastal rectangle across two years.

## Sources and interpretation

Clark, D. and Emberley, J., Population Ecology Division, Fisheries and Oceans Canada, Dartmouth, Nova Scotia. [Maritimes Summer Research Vessel Surveys](https://open.canada.ca/data/en/dataset/1366e1f1-e2c8-4905-89ae-e10f1be0a164). Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). Coastline polygons come from the [Natural Earth 1:50m public-domain land layer](https://www.naturalearthdata.com/downloads/50m-physical-vectors/50m-land/).

The source archive's included spreadsheet defines `GSINF.DEPTH` in metres, `DUR` in minutes, `DIST` in nautical miles, `SURF_TEMP` and `BOTT_TEMP` in °C. `GSCAT.TOTWGT` is kilograms and `TOTNO` is pieces. The tool preserves published values, including fractional counts and recorded zeros. The display rounds to three decimal places and retains small, nonzero values. Some tows have no identified catches. Selecting a taxon selects rows by code, even when the reported mass or count is zero or missing.

The app joins the tables on both `MISSION` and `SETNO`, then resolves `GSCAT.SPEC` through `GSSPECIES.CODE`. The initial archive had 9,437 unique tows across 54 summers, 139,465 identified catch rows and two blank catch rows with no code, weight or count. Conditions measure each tow, so the map uses its start point, not a reconstructed path. For population estimates, DFO uses survey design, strata and other adjustments. The initial CSV ended August 7, 2023. The latest available observation date appears on the tool and in its data receipt. DFO publishes subsequent survey reports separately.

The history counts a tow once for a DFO code if its reported weight or piece count exceeds zero. A zero weight with a positive piece count qualifies. The denominator includes every archived tow that summer, even one without an identified catch. Map dots include all matching entries, with radius proportional to the square root of reported weight relative to the largest in that year and a minimum visible size for small, missing or zero values. Largest means the largest positive reported weight for that code in one tow, with ties opening the first in file order. A code may group animals or overlap another code. Changes in reporting, places sampled, gear or effort can move these shares. They cannot establish changes in population size.

The build creates one small annual history file per observed code from the same year tables as the map. The cod and lobster comparison uses DFO codes 10 and 2550. Its static table links every year back to the matching map. The selected logs and the comparison remain readable without JavaScript.

All survey filtering runs locally. Opening a new year or species fetches its static file from CoolCode. Each tow link encodes year, tow ID and any taxon filter in the URL. Pair links also record the two DFO codes and selected unit. Reading a link sends its query to the site as part of the normal page request.

## Expand or customize

To add a fishing area, follow [Monthly apparent fishing effort](#monthly-apparent-fishing-effort) below, push the reviewed configuration and run the effort check in Actions. The regular workflow tests the interface and publishes the validated snapshot. To redraw the optional locator maps, run `python3 scripts/effort_map.py`. For bounds outside the two locator maps, the view shows the coordinates alone.

Edit `config/survey.json` to set the reviewed official archive, choose the default tow ID and matching `default_code`, add code-to-label pairs to `shortcuts`, or add a field log with a unique slug, mission-set ID and a descriptive title. Reimport the saved archive as shown below after changing the default. The browser reads the default tow from the generated survey index. Worked links in `web/index.html`, `web/weigh.mjs` and `scripts/tow_pages.py` use the same mission and set numbers as the linked logs. Check these links, the worked examples, the field codes in `tests/model.test.mjs` and the illustrated IDs in `web/style.css` if an edition changes. Every year, tow, taxon filter and measurement in the interface derives from the actual source tables. The importer validates the three joined tables in a staging directory before replacing the saved edition. A schema change or an unexpected loss of observation coverage stops publication for review. Use the true retrieval date for a saved archive. Review any scope change and regional chart bounds before publishing.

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
