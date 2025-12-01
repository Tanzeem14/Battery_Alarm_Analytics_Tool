from PyQt5 import uic
from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import QTimer # Imports QTimer for periodic updates
import subprocess # Allows running system commands (used for opening settings)
from PyQt5.QtWidgets import QApplication
from PyQt5 import QtWidgets,uic,QtCore # Imports PyQt5 widgets and UI loader to load GUI
import psutil  # Used for accessing system battery information
from core.utils import resource_path


class QuickViewPage(QWidget):
    def __init__(self):
        super().__init__()
        ui_file = resource_path("frontend/pages/quickview.ui")
        uic.loadUi(ui_file, self)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_discharge_time)
        self.timer.start(60000)  # Update every 60 seconds
        self.update_discharge_time()  # Call once at start

         #Connect button to a function
        self.btnWiFi.clicked.connect(self.open_wifi_settings)
        self.btnBluetooth.clicked.connect(self.open_bluetooth_settings)
        self.btnLocation.clicked.connect(self.open_location_settings)
        self.btnHotspot.clicked.connect(self.open_hotspot_settings)
        self.btnRotation.clicked.connect(self.open_Rotation_settings)
        self.btnAirplane.clicked.connect(self.open_Airplane_settings)
        self.btnBattery.clicked.connect(self.open_Battery_settings)
        self.btnSettings.clicked.connect(self.open_system_settings)
        self.btnDataUse.clicked.connect(self.open_datause_settings)
        self.btnRefresh.clicked.connect(self.update_battery_ui)
        self.update_battery_ui()

    def open_wifi_settings(self):
        try:
            # Open the WiFi settings using the system's command
            subprocess.run("start ms-settings:network-wifi",shell=True)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to open WiFi settings:\n{e}")

    def open_bluetooth_settings(self):
        try:
            # Open the Bluetooth settings using the system's command
            subprocess.run("start ms-settings:bluetooth", shell=True)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to open Bluetooth settings:\n{e}")

    def open_location_settings(self):
        try:
            # Open the Location settings using the system's command
            subprocess.run("start ms-settings:privacy-location", shell=True)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to open Location settings:\n{e}")

    def open_hotspot_settings(self):
        try:
            # Open the Mobile Hotspot settings using the system's command
            subprocess.run("start ms-settings:network-mobilehotspot", shell=True)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to open Mobile Hotspot settings:\n{e}")

    def open_Rotation_settings(self):
        try:
            # Open the Rotation settings using the system's command
            subprocess.run("start ms-settings:display", shell=True)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to open Rotation settings:\n{e}")

    def open_Airplane_settings(self):
        try:
            subprocess.run("start ms-settings:network-airplanemode",shell=True)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to open Airplane settings:\n{e}")

    def open_Battery_settings(self):
        try:
            subprocess.run("start ms-settings:batterysaver-settings",shell=True)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to open Battery settings:\n{e}")
    
    def open_system_settings(self):
        try:
            subprocess.run("start ms-settings:about", shell=True)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to open System settings:\n{e}")

    def open_datause_settings(self):
        try:
            subprocess.run("start ms-settings:network & internet", shell=True)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to open Background Apps settings:\n{e}")

    def get_battery_info(self):
        battery_info = {
        "Percent": "N/A",
        "Plugged": "N/A",
        "TimeLeft": "N/A"
    }
        try:
            battery = psutil.sensors_battery()
            if battery:
                battery_info["Percent"] = f"{battery.percent}%"
                battery_info["Plugged"] = "Yes" if battery.power_plugged else "No"
                secs = battery.secsleft
                if secs == psutil.POWER_TIME_UNLIMITED:
                    battery_info["TimeLeft"] = "Charging"
                elif secs == psutil.POWER_TIME_UNKNOWN:
                    battery_info["TimeLeft"] = "Unknown"
                else:
                    mins = secs // 60
                    battery_info["TimeLeft"] = f"{mins} min"
        except Exception as e:
            print("Error reading battery info:", e)

        return battery_info

    def update_battery_ui(self):
        battery_info=self.get_battery_info()
        percent=int(battery_info["Percent"].replace("%",""))if battery_info["Percent"]!="N/A" else 0

        # Update the circular progress bar
        
        
        self.lblPercentValue.setText(battery_info["Percent"])
        self.batteryProgressBar.setValue(percent)
        self.lblPluggedValue.setText(battery_info["Plugged"])

            # Dynamically set progress bar color
        if percent >= 50:
            color = "#4CAF50"  # Green
        elif 20 <= percent < 50:
            color = "#FF9800"  # Orange
        else:
            color = "#F44336"  # Red

        self.batteryProgressBar.setStyleSheet(f"""
            QProgressBar {{
                border-radius: 25px;
                background-color: #f0f0f0;
                border: 2px solid #e0e0e0;
                text-align: center;
            }}
            QProgressBar::chunk {{
                border-radius: 25px;
                background-color: {color};
            }}
        """)
       
    def update_discharge_time(self):
        battery = psutil.sensors_battery()
        if battery and battery.secsleft not in (psutil.POWER_TIME_UNLIMITED, psutil.POWER_TIME_UNKNOWN):
            hours = battery.secsleft // 3600
            minutes = (battery.secsleft % 3600) // 60
            self.lblDisChargeTime.setText(f"~ {hours:02d} h : {minutes:02d} m")
        else:
            self.lblDisChargeTime.setText("Calculating...")

