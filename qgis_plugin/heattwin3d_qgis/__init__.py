def classFactory(iface):  # noqa: N802 (QGIS plugin entry point)
    from .plugin import HeatTwin3DPlugin
    return HeatTwin3DPlugin(iface)
