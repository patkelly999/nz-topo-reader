# nz-topo-reader

Turns LINZ Topo50 map sheets into page images for an Xteink X4 Classic running CrossPoint.

- `convert.py <sheet.tif> <out.xtch> <title>` converts one sheet into 90 map pages and an index page.
- `style.py` holds the drawing style.
- `check.py` asks the LINZ Data Service how the Topo50 layer can be exported. It needs a key in the repository secret `LINZ_API_KEY`. Run it from **Actions > Check LINZ > Run workflow**. The result goes to the `report` branch.

Maps: sourced from the LINZ Data Service, licensed for reuse under CC BY 4.0. Converted sheets are modified. Not for navigation.

`run/maps.json` chooses the sheets: a list such as `["CF10"]` for a test, or `"all"`. Pushing a change to it starts **Make maps**, which asks LINZ for the layer once, then converts the sheets. With `"all"` the result is the release `topo50`.
