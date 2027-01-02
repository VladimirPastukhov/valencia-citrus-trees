# Citrus Trees of Valencia

A small, fast map of the citrus trees in Valencia's streets and parks: https://vladimirpastukhov.github.io/valencia-citrus-trees/

- `site/` is the whole page; any static host can serve it.
- `build_data.py` rebuilds `site/trees.js` from the city inventory (Python 3, no dependencies).
- "Can you reach the fruit?" is an estimate from two fields in the city inventory: tree height (`altura`) and where the branches start (`cruz`). Branches from below 2.5 m count as "yes, probably" on trees up to 4 m and "some of it" on taller ones; higher branches as "no, too high". Nobody has checked the trees one by one.
- `older_citrus.json` and `valenciaverde_citrus.json` hold citrus trees, mostly in parks, from earlier releases of the city inventory. They do not update; the build drops an entry once the current inventory has anything at its spot.
- `.github/workflows/daily-sync.yml` runs it once a day and publishes the result.

Trees: [Ajuntament de València](https://opendata.vlci.valencia.es/dataset/arbratge-arbolado), CC BY 4.0, citrus only, with duplicates removed. Older release as processed by [Universitat de València](https://www.uv.es/dataenhance/datasets/2526020016.html) and as shown on [valenciaverde.es](https://www.valenciaverde.es/arbolado/mapa-del-arbolado).
Background map: [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Map library: [Leaflet](https://leafletjs.com).
