"""Add a HeatTwin3D city to a QGIS project: LoD2 3D Tiles + footprints with heat attributes, styled.

No GUI code here, so it also runs headless (see ../check_plugin.py).
"""
from qgis._3d import QgsPhongMaterialSettings, QgsPolygon3DSymbol, QgsRuleBased3DRenderer, QgsTiledSceneLayer3DRenderer
from qgis.core import (QgsAbstract3DSymbol, QgsCoordinateReferenceSystem, QgsFillSymbol, QgsGraduatedSymbolRenderer,
                       QgsProject, QgsProperty, QgsRendererRange, QgsTiledSceneLayer, QgsVectorLayer)
from qgis.PyQt.QtGui import QColor

EHINGEN_TILESET = "https://waerme-kaelte-atlas.de/3d/data/ehingen/lod2/tileset_ellipsoid.json"
EHINGEN_FOOTPRINTS = "https://waerme-kaelte-atlas.de/3d/data/ehingen/footprints.geojson"
ATTRIBUTION = "LoD2: LGL BW, dl-de/by-2-0. Heat demand: HeatTwin3D model calibrated to Wärmeatlas BW."

FIELD = "specific_heat_kwh_m2a"
GREY = "#bdbdbd"
# same classes and colours as the HeatTwin3D web viewer and the Sandcastle example (kWh/m²a); -1 = no heat data
CLASSES = [(-1, -1, GREY, "no heat data"), (0, 50, "#1a9850", "≤ 50"), (50, 100, "#91cf60", "50 – 100"),
           (100, 150, "#d9ef8b", "100 – 150"), (150, 200, "#fee08b", "150 – 200"), (200, 250, "#fc8d59", "200 – 250"),
           (250, 1e9, "#d73027", "> 250")]


def _uri(p: str) -> str:
    return p if p.startswith(("http://", "https://", "file://")) else f"file://{p}"


def load_city(tileset: str, footprints: str, name: str = "HeatTwin3D", project: QgsProject | None = None):
    """Add both layers to the project; returns (tiled_scene_layer, footprints_layer). Raises ValueError if one fails."""
    project = project or QgsProject.instance()
    scene = QgsTiledSceneLayer(f"url={_uri(tileset)}", f"{name} – LoD2 model (3D Tiles)", "cesiumtiles")
    if not scene.isValid():
        raise ValueError(f"QGIS could not open the tileset {tileset}: {scene.error().summary()}")
    src = footprints if footprints.startswith(("http://", "https://")) else footprints.removeprefix("file://")
    if src.startswith("http"):
        src = f"/vsicurl/{src}"
    fp = QgsVectorLayer(src, f"{name} – heat demand per building", "ogr")
    if not fp.isValid():
        raise ValueError(f"QGIS could not open the footprints {footprints}")
    if FIELD not in fp.fields().names():
        raise ValueError(f"{footprints} has no field '{FIELD}' - create it with 'heattwin3d footprints'")

    scene.setRenderer3D(QgsTiledSceneLayer3DRenderer())
    for lyr in (scene, fp):
        lyr.setAttribution(ATTRIBUTION)
    style_2d(fp)
    if "height_m" in fp.fields().names():   # files from heattwin3d < 0.3.4 have no height: 2D only
        style_3d(fp)

    if not project.crs().isValid() or project.crs().isGeographic():
        project.setCrs(QgsCoordinateReferenceSystem("EPSG:25832"))   # the 3D map view needs a projected CRS
    project.addMapLayer(scene)
    project.addMapLayer(fp)   # added last = drawn on top in 2D
    # the coloured blocks and the grey LoD2 roofs occupy the same space: show the coloured ones by default
    project.layerTreeRoot().findLayer(scene.id()).setItemVisibilityChecked(False)
    return scene, fp


def style_2d(fp: QgsVectorLayer) -> None:
    ranges = []
    for lo, hi, colour, label in CLASSES:
        sym = QgsFillSymbol.createSimple({"color": colour, "outline_color": "#555555", "outline_width": "0.1"})
        ranges.append(QgsRendererRange(lo, hi, sym, f"{label}" + ("" if lo < 0 else " kWh/m²a")))
    fp.setRenderer(QgsGraduatedSymbolRenderer(FIELD, ranges))


def style_3d(fp: QgsVectorLayer) -> None:
    root = QgsRuleBased3DRenderer.Rule(None)
    for lo, hi, colour, label in CLASSES:
        sym = QgsPolygon3DSymbol()
        sym.dataDefinedProperties().setProperty(QgsAbstract3DSymbol.PropertyExtrusionHeight,
                                                QgsProperty.fromField("height_m"))
        mat = QgsPhongMaterialSettings()
        mat.setDiffuse(QColor(colour))
        mat.setAmbient(QColor(colour).darker(250))
        mat.setSpecular(QColor("#202020"))
        sym.setMaterialSettings(mat)
        expr = f'"{FIELD}" < 0' if lo < 0 else f'"{FIELD}" {">=" if lo == 0 else ">"} {lo} AND "{FIELD}" <= {hi}'
        root.appendChild(QgsRuleBased3DRenderer.Rule(sym, expr, label))
    fp.setRenderer3D(QgsRuleBased3DRenderer(root))
