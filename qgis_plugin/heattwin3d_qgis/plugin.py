"""QGIS GUI: menu entry, toolbar button and a small dialog that calls loader.load_city."""
from pathlib import Path

from qgis.core import Qgis, QgsCoordinateTransform, QgsProject
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import (QAction, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout,
                                 QLabel, QLineEdit, QPushButton, QWidget)

from .loader import EHINGEN_FOOTPRINTS, EHINGEN_TILESET, load_city

PRESETS = {"Ehingen (Donau) – public demo": ("Ehingen", EHINGEN_TILESET, EHINGEN_FOOTPRINTS),
           "My own city (local files)": ("HeatTwin3D", "", "")}


class LoadDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("HeatTwin3D – load city")
        self.preset = QComboBox()
        self.preset.addItems(PRESETS)
        self.name = QLineEdit()
        self.tileset = QLineEdit()
        self.footprints = QLineEdit()
        form = QFormLayout(self)
        form.addRow("City", self.preset)
        form.addRow("Layer name", self.name)
        form.addRow("LoD2 tileset (URL or tileset.json)", self._with_browse(self.tileset, "3D Tiles (*.json)"))
        form.addRow("Footprints (URL or GeoJSON)", self._with_browse(self.footprints, "GeoJSON (*.geojson *.json)"))
        hint = QLabel('Own city: <code>heattwin3d lod2 …</code>, then <code>heattwin3d footprints --lod2 out/lod2 '
                      '--out footprints.geojson</code>. <a href="https://reza-geospatial.github.io/heattwin3d/">Docs</a>')
        hint.setOpenExternalLinks(True)
        hint.setWordWrap(True)
        form.addRow(hint)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        self.preset.currentTextChanged.connect(self._fill)
        self._fill(self.preset.currentText())

    def _fill(self, key):
        for w, v in zip((self.name, self.tileset, self.footprints), PRESETS[key]):
            w.setText(v)

    def _with_browse(self, edit, filt):
        btn = QPushButton("…")
        btn.clicked.connect(lambda: edit.setText(QFileDialog.getOpenFileName(self, "Choose file", "", filt)[0]
                                                 or edit.text()))
        box = QWidget()
        lay = QHBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(edit)
        lay.addWidget(btn)
        return box


class HeatTwin3DPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.action = None

    def initGui(self):  # noqa: N802 (QGIS API)
        self.action = QAction(QIcon(str(Path(__file__).with_name("icon.svg"))), "Load HeatTwin3D city…",
                              self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.iface.addPluginToWebMenu("HeatTwin3D", self.action)
        self.iface.addToolBarIcon(self.action)

    def unload(self):
        self.iface.removePluginWebMenu("HeatTwin3D", self.action)
        self.iface.removeToolBarIcon(self.action)

    def run(self):
        dlg = LoadDialog(self.iface.mainWindow())
        if not dlg.exec_():
            return
        try:
            _, fp = load_city(dlg.tileset.text().strip(), dlg.footprints.text().strip(), dlg.name.text().strip()
                              or "HeatTwin3D")
        except ValueError as e:
            self.iface.messageBar().pushMessage("HeatTwin3D", str(e), level=Qgis.Critical, duration=0)
            return
        canvas = self.iface.mapCanvas()
        proj = QgsProject.instance()
        canvas.setExtent(QgsCoordinateTransform(fp.crs(), canvas.mapSettings().destinationCrs(), proj)
                         .transformBoundingBox(fp.extent()))
        canvas.refresh()
        self.iface.messageBar().pushMessage(
            "HeatTwin3D", f"{fp.featureCount()} buildings loaded. 3D: View → 3D Map Views → New 3D Map View "
            "(switch on the LoD2 model layer for the real roofs).", level=Qgis.Success, duration=10)
