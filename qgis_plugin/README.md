# HeatTwin3D QGIS plugin (experimental)

QGIS 3.34+ opens 3D Tiles as a *tiled scene* layer, but draws only the geometry: it cannot colour buildings by
their `EXT_structural_metadata`. This plugin closes that gap. One click adds

- the **LoD2 model** as a tiled scene layer (the real roofs, hidden by default), and
- the **same buildings as footprints with their heat-planning attributes** (`specific_heat_kwh_m2a`,
  `heat_demand_cal_kwh_a`, `function_group`, `address`, `confidence`, `height_m`), coloured with the classes of
  the HeatTwin3D web viewer in the 2D map and **extruded to their height and coloured in the 3D map view**.

The attributes are ordinary QGIS fields: attribute table, filters, joins with your own data, statistics,
print layouts and exports all work.

![2D map](../docs/img/qgis_plugin_2d.jpg)
![3D map view](../docs/img/qgis_plugin_3d.jpg)

## Install

Download `heattwin3d_qgis.zip` from the [latest release](https://github.com/reza-geospatial/heattwin3d/releases/latest), or build it:

```bash
cd qgis_plugin && zip -r heattwin3d_qgis.zip heattwin3d_qgis
```

QGIS → *Plugins → Manage and Install Plugins → Install from ZIP* → `heattwin3d_qgis.zip`.
Then *Web → HeatTwin3D → Load HeatTwin3D city…* (or the toolbar button).

## Data

- **Ehingen (Donau), public demo** (preset): the tileset and footprints are streamed from
  `https://waerme-kaelte-atlas.de/3d/data/ehingen/`.
- **Your own city:** build it with the command-line tool, then pick the two files in the dialog:

  ```bash
  pip install heattwin3d
  heattwin3d lod2 --gml-dir <LoD2 CityGML folder> --out out/lod2 ...
  heattwin3d footprints --lod2 out/lod2 --out out/footprints.geojson
  ```

  Use `out/lod2/tileset_ellipsoid.json` (buildings on h = 0) unless you load a terrain in QGIS.
  Footprints from heattwin3d < 0.3.4 have no `height_m`: they get the 2D style only.

For 3D: *View → 3D Map Views → New 3D Map View*. Switch on the LoD2 model layer to see the real roofs
(it sits in the same place as the coloured blocks).

## Check without the QGIS window

```bash
QT_QPA_PLATFORM=offscreen python3 qgis_plugin/check_plugin.py <tileset.json> <footprints.geojson> [out_2d.png]
```

Tested with QGIS 3.34.4 (Ubuntu 24.04) on the Ehingen model: 11,937 buildings, every building in exactly one
colour class, 2D and 3D rendering.
