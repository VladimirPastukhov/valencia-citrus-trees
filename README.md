# Citrus Trees of Valencia

A small, fast map of the citrus trees in Valencia's streets and parks: https://vladimirpastukhov.github.io/valencia-citrus-trees/

- `site/` is the whole page; any static host can serve it.
- `build_data.py` rebuilds `site/trees.js` from the city inventory (Python 3, no dependencies).
- `.github/workflows/daily-sync.yml` runs it once a day and publishes the result.

Trees: [Ajuntament de València](https://opendata.vlci.valencia.es/dataset/arbratge-arbolado), CC BY 4.0, citrus only, with duplicates removed.
Background map: [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Map library: [Leaflet](https://leafletjs.com).
