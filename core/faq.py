from PyQt5 import QtWidgets,uic,QtCore
from PyQt5.QtWidgets import QWidget
from core.utils import resource_path
class FaqPage(QWidget):
    def __init__(self):
        super().__init__()
        ui_file = resource_path('frontend/pages/faq.ui')
        uic.loadUi(ui_file, self)
