# nz-topo-reader

Turns LINZ Topo50 map sheets into page images for an Xteink X4 Classic running CrossPoint.

- `convert.py <sheet.tif> <out.xtch> <title>` converts one sheet into 90 map pages and an index page.
- `check.py` asks the LINZ Data Service how the Topo50 layer can be exported. It needs a key in the repository secret `LINZ_API_KEY`. Run it from **Actions > Check LINZ > Run workflow**. The result goes to the `report` branch.

Maps: sourced from the LINZ Data Service, licensed for reuse under CC BY 4.0. Converted sheets are modified. Not for navigation.
