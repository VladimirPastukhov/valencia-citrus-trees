# Every Tree in Valencia

A small, fast map of Valencia's municipal trees: https://vladimirpastukhov.github.io/valencia-trees/

- `site/` is the whole page; any static host can serve it.
- `build_data.py` rebuilds `site/trees.js` from the city inventory (Python 3, no dependencies).
- `.github/workflows/daily-sync.yml` runs it once a day and publishes the result.

Trees: [Ajuntament de València](https://opendata.vlci.valencia.es/dataset/arbratge-arbolado), CC BY 4.0, with duplicates and empty planting spots removed.
Background map: [IGN España](https://www.ign.es), CC BY 4.0. Map library: [Leaflet](https://leafletjs.com).
