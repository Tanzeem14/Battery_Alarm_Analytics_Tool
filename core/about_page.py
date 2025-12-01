from PyQt5 import QtWidgets, uic
import os
from core.utils import resource_path


class AboutPage(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        ui_file = resource_path("frontend/pages/AboutPage.ui")
        # Load the UI
        uic.loadUi(ui_file, self)