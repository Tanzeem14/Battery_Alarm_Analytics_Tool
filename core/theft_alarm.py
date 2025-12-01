from datetime import datetime
from PyQt5 import uic
from PyQt5 import QtWidgets
import psutil
from PyQt5.QtCore import QTimer,QTime
import winsound
from plyer import notification
from PyQt5.QtCore import pyqtSignal
from core.utils import resource_path

class TheftAlarmWindow(QtWidgets.QMainWindow):

    closed = pyqtSignal()   # 🔹 signal to notify SettingsPage

    def __init__(self):
        super().__init__()
        ui_file = resource_path("frontend/pages/TheftAlarmWindow.ui")
        # Load the UI
        uic.loadUi(ui_file, self)
         # Start battery status timer
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_status)
        self.timer.start(2000)  # check every 2 sec

        # Start clock timer
        self.clock_timer = QTimer()
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)  # update every 1s
    
        # call once immediately (so labels are not blank/old)
        self.update_labels()

         # 👇 Go Back button
        self.backButton.clicked.connect(self.go_back)


    def update_labels(self):
        battery = psutil.sensors_battery()
        if battery:
            self.batteryLabel.setText(f"Battery: {battery.percent}%")
            self.statusLabel.setText("Plugged In" if battery.power_plugged else "On Battery")

        # current time
        now = datetime.now().strftime("%H:%M:%S")
        self.clockLabel.setText(f"Time: {now}")
        
    def update_status(self):
        battery = psutil.sensors_battery()
        if battery:
            if battery.power_plugged:
                self.statusLabel.setText("Currently charging...") 
            else:
                self.statusLabel.setText("⚠️ Power source disconnected!")
                winsound.Beep(2500, 2000)
                notification.notify(
                    title="⚠️ Theft Alarm",
                    message="Laptop unplugged while Theft Alarm ON",
                    timeout=10
                )

    def update_clock(self):
        current_time = QTime.currentTime().toString("hh:mm:ss AP")
        self.clockLabel.setText(current_time)   # 👈 QLabel in your .ui

    def go_back(self):
        """Close Theft Alarm and return to SettingsPage"""
        self.timer.stop()
        self.clock_timer.stop()
        self.closed.emit()   # 🔹 notify SettingsPage
        self.close()   # This closes the TheftAlarmWindow

    def closeEvent(self, event):
        self.closed.emit()
        super().closeEvent(event)