from PyQt5 import QtWidgets,uic,QtCore
import sys
import os
from core.advanced_analytics import Advance_analytic
from core.faq import FaqPage
from core.quick_view import QuickViewPage
from core.system_page import SystemPage
from core.analytics_page import AnalyticsPage
from core.about_page import AboutPage
from core.settings_page import SettingsPage
from core.utils import resource_path
from PyQt5.QtWidgets import QSystemTrayIcon, QMenu, QAction
from PyQt5.QtGui import QIcon

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super(MainWindow, self).__init__()

        # Load UI
        ui_file = resource_path("frontend/mainwindow.ui")
        uic.loadUi(ui_file, self)

        # System Tray: create icon & menu
        icon_path = resource_path("frontend/icons/appicon.png")
        tray_icon = QIcon(icon_path) if os.path.exists(icon_path) else QIcon()
        self.tray = QSystemTrayIcon(tray_icon, self)
        self.tray.setToolTip("Battery Alarm Analytics")

        tray_menu = QMenu()
        open_action = QAction("Open")
        open_action.triggered.connect(self.show_main_window)
        tray_menu.addAction(open_action)

        toggle_action = QAction("Show/Hide")
        toggle_action.triggered.connect(self.toggle_visibility)
        tray_menu.addAction(toggle_action)

        tray_menu.addSeparator()
        exit_action = QAction("Exit")
        exit_action.triggered.connect(self.exit_app)
        tray_menu.addAction(exit_action)

        self.tray.setContextMenu(tray_menu)
        self.tray.activated.connect(self.on_tray_activated)
        self.tray.show()

        # Create pages
        self.quickview = QuickViewPage()
        self.system = SystemPage()
        self.analytics= AnalyticsPage()
        self.about= AboutPage()
        self.settings=SettingsPage()
        self.advanced_analytics=Advance_analytic()
        self.faq=FaqPage()

        # Add pages to stackedWidget
        self.stackedWidget.addWidget(self.quickview)
        self.stackedWidget.addWidget(self.system)
        self.stackedWidget.addWidget(self.analytics)
        self.stackedWidget.addWidget(self.about)
        self.stackedWidget.addWidget(self.settings)
        self.stackedWidget.addWidget(self.advanced_analytics)
        self.stackedWidget.addWidget(self.faq)

        self.setWindowTitle("Battery Alarm Analytics")

        # Connect buttons to stackedWidget pages
        self.btnQuickView.clicked.connect(lambda: self.switch_page(self.btnQuickView, self.quickview))
        self.btnSystem.clicked.connect(lambda: self.switch_page(self.btnSystem, self.system))
        self.btnAnalytics.clicked.connect(lambda: self.switch_page(self.btnAnalytics, self.analytics))
        self.btnAbout.clicked.connect(lambda:self.switch_page(self.btnAbout,self.about))
        self.btnSettings.clicked.connect(lambda:self.switch_page(self.btnSettings,self.settings))
        self.btnAdvAnalytics.clicked.connect(lambda: self.switch_page(self.btnAdvAnalytics, self.advanced_analytics))
        self.btnFaq.clicked.connect(lambda: self.switch_page(self.btnFaq, self.faq))

        self.hide()  # Start hidden in tray

    def show_main_window(self):
        self.showMaximized()
        self.raise_()
        self.activateWindow()

    def toggle_visibility(self):
        if self.isVisible():
            self.hide()
        else:
            self.show_main_window()

    def exit_app(self):
        QtWidgets.qApp.quit()

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger or reason == QSystemTrayIcon.DoubleClick:
            self.show_main_window()

    def closeEvent(self, event):
        event.ignore()
        self.hide()
        self.tray.showMessage("Battery Alarm Analytics", "App minimized to tray. Right-click tray icon to exit.",
                              QSystemTrayIcon.Information, 3000)

    def set_active_button(self, active_button):
        buttons = [self.btnQuickView, self.btnSystem, self.btnSettings, self.btnAnalytics, self.btnAdvAnalytics, self.btnFaq, self.btnAbout]
        for btn in buttons:
            btn.setProperty("active", btn == active_button)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def switch_page(self, button, page_widget):
        self.set_active_button(button)
        for btn in [self.btnQuickView, self.btnSystem, self.btnAnalytics,self.btnAbout,self.btnSettings]:
            btn.setStyleSheet("")
        self.stackedWidget.setCurrentWidget(page_widget)

if __name__ == "__main__":
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)

    app = QtWidgets.QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    window = MainWindow()
    window.show()
    # Do not show window on startup; only show when user clicks tray icon
    sys.exit(app.exec_())