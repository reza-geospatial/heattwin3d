"""Self-check of the QGIS plugin without the QGIS window (run with the Python that ships with QGIS >= 3.34).

    QT_QPA_PLATFORM=offscreen python3 check_plugin.py <tileset.json> <footprints.geojson> [out_2d.png]

Loads both layers through the plugin, checks styling and attributes, builds the dialog, optionally renders the 2D map.
"""
import os
import sys

from qgis.core import QgsApplication, QgsMapRendererSequentialJob, QgsMapSettings, QgsProject
from qgis.PyQt.QtCore import QSize

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

QgsApplication.setPrefixPath("/usr", True)
app = QgsApplication([], True)
app.initQgis()

from heattwin3d_qgis.loader import CLASSES, load_city  # noqa: E402
from heattwin3d_qgis.plugin import LoadDialog  # noqa: E402

tileset, footprints = sys.argv[1], sys.argv[2]
proj = QgsProject.instance()
scene, fp = load_city(tileset, footprints, "Test")
assert scene.isValid() and fp.isValid()
assert proj.crs().authid() == "EPSG:25832"
assert fp.featureCount() > 0 and {"height_m", "specific_heat_kwh_m2a", "address"} <= set(fp.fields().names())
r = fp.renderer()
assert r.type() == "graduatedSymbol" and len(r.ranges()) == len(CLASSES)
assert fp.renderer3D().type() == "rulebased" and len(fp.renderer3D().rootRule().children()) == len(CLASSES)
# every building falls into exactly one 3D rule
rules = [c.filterExpression() for c in fp.renderer3D().rootRule().children()]
from qgis.core import QgsExpression, QgsExpressionContext  # noqa: E402
ctx = QgsExpressionContext()
for f in fp.getFeatures():
    ctx.setFeature(f)
    hits = sum(bool(QgsExpression(e).evaluate(ctx)) for e in rules)
    assert hits == 1, (f["specific_heat_kwh_m2a"], hits)
assert not proj.layerTreeRoot().findLayer(scene.id()).isVisible()
try:
    load_city(tileset, "/nonexistent.geojson")
    raise AssertionError("missing file must raise")
except ValueError:
    pass
dlg = LoadDialog()
assert dlg.tileset.text().startswith("https://") and dlg.footprints.text().endswith("footprints.geojson")
print(f"ok: {fp.featureCount()} buildings, {len(r.ranges())} classes")

if len(sys.argv) > 3:
    ms = QgsMapSettings()
    ms.setLayers([fp])
    ms.setDestinationCrs(proj.crs())
    from qgis.core import QgsCoordinateTransform, QgsRectangle  # noqa: E402
    e = QgsCoordinateTransform(fp.crs(), proj.crs(), proj).transformBoundingBox(fp.extent())
    c = e.center()
    ms.setExtent(QgsRectangle(c.x() - 900, c.y() - 560, c.x() + 900, c.y() + 560))
    ms.setOutputSize(QSize(1600, 1000))
    job = QgsMapRendererSequentialJob(ms)
    job.start()
    job.waitForFinished()
    job.renderedImage().save(sys.argv[3])
    print("saved", sys.argv[3])
os._exit(0)   # skip Qt teardown, which can crash headless
