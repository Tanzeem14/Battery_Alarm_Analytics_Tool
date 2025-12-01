from PyQt5 import uic
from PyQt5.QtWidgets import QWidget,QCheckBox
import psutil
from plyer import notification
from PyQt5.QtCore import QTimer
import winsound
from core.utils import resource_path
from core.theft_alarm import TheftAlarmWindow
from PyQt5.QtCore import QSettings
from .cpu_temp_monitor import CpuTempMonitor

class SettingsPage(QWidget):
    def __init__(self):
        super().__init__()
        ui_file = resource_path("frontend/pages/SettingsPage.ui")
        # Load the UI
        uic.loadUi(ui_file, self)

        self.cpu_monitor = CpuTempMonitor(threshold=80)  # set threshold for overheating
        self.cpu_monitor.overheat_signal.connect(self.handle_overheat)

        # Create QSettings (App name + Organization name)
        self.settings = QSettings("BatteryAnalytics", "BatteryAlarmApp")

        # Map the toggle checkboxes to their status labels
        self.toggles = {
            self.toggleCheckBox: self.periodicLabel,   # switch → label
            self.silentNotificationCheckBox: self.silentLabel,   # switch → label
            self.toggleCheckBox_3: self.fullchargeLabel,
            self.toggleCheckBox_4: self.loopLabel,
            self.toggleCheckBox_5: self.theftLabel,
            self.toggleCheckBox_6: self.chargeaboveLabel,
            self.toggleCheckBox_7: self.chargebelowLabel, # this is for spinbox
            self.toggleCheckBox_8: self.cpuTempLabel
        }
        
        # Silent notification toggle
        self.silent_toggle = self.silentNotificationCheckBox

 # Identify the silent toggle checkbox by its objectName in Qt Designer
        self.silent_toggle = self.findChild(QCheckBox, "silentNotificationCheckBox")
        if self.silent_toggle:
            self.silent_toggle.stateChanged.connect(self.handle_silent_toggle)
        else:
            print("Silent notification checkbox not found!")
        # Initialize labels and connect signals
        for checkbox, label in self.toggles.items():
            label.setText("Off")  # default
            checkbox.toggled.connect(self.update_toggle)
        
        # Initialize labels and connect signals
        for checkbox, label in self.toggles.items():
            label.setText("Off")  # default
            checkbox.toggled.connect(self.update_toggle)

        # Extra connection for Theft Alarm
        self.toggleCheckBox_5.toggled.connect(self.toggle_theft_alarm)


        self.spinBox.setEnabled(False)   # start disabled

        # Disable the spinBox initially
        self.spinBox_2.setEnabled(False)

        # ✅ Create the timer once here
        # battery_timer → handles periodic battery notifications (every 1 min).
        # full_charge_timer → handles checking if battery is full (every 5 sec for testing).
        self.battery_timer = QTimer()
        self.battery_timer.timeout.connect(self.show_battery_notification)

        self.full_charge_timer = QTimer()  # <--- FIX: define full charge timer
        self.full_charge_timer.timeout.connect(self.check_full_charge)

        # 🔹 Define charge_above_timer
        self.charge_above_timer = QTimer()
        self.charge_above_timer.timeout.connect(self.check_charge_above)

        # 🔹 Define charge_below_timer in __init__
        self.charge_below_timer = QTimer()
        self.charge_below_timer.timeout.connect(self.check_charge_below)

        self.toggleCheckBox_5.toggled.connect(self.toggle_theft_alarm)

        # Add a separate toggle for looping full charge
        self.loop_full_charge_timer = QTimer()
        self.loop_full_charge_timer.timeout.connect(self.loop_full_charge_alarm)
        self.loop_full_charge_toggle = self.toggleCheckBox_4
        self.loop_full_charge_toggle.toggled.connect(self.toggle_loop_full_charge)

        # Restore states of all toggles
        for checkbox in self.toggles.keys():
            saved_state = self.settings.value(checkbox.objectName(), False, type=bool)
            checkbox.setChecked(saved_state)

        # Restore spinBox values
        self.spinBox.setValue(self.settings.value("chargeAboveValue", 80, type=int))
        self.spinBox_2.setValue(self.settings.value("chargeBelowValue", 20, type=int))

        # Save them whenever user changes
        self.spinBox.valueChanged.connect(lambda val: (self.settings.setValue("chargeAboveValue", val),self.settings.sync()))
        self.spinBox_2.valueChanged.connect(lambda val: (self.settings.setValue("chargeBelowValue", val),self.settings.sync()))

        # CPU Monitor (disabled at start)
    def update_toggle(self, state):
        sender = self.sender()
        label = self.toggles.get(sender)
        if label:
            label.setText("On" if state else "Off")

         # Start/stop periodic battery notifications
        if sender == self.toggleCheckBox:  # This is the periodic toggle
            if state:
                self.battery_timer.start(1200000)  # every 1 minutes (300000 ms)
            else:
                self.battery_timer.stop()
        
        # Full charge alarm
        if sender == self.toggleCheckBox_3:  
            if state:
                self.full_charge_timer.start(5000)
        # Debug prints to check visibility
            else:
                # print("🔘 Full charge alarm OFF")
                self.charge_above_timer.stop()
        # In update_toggle
        if sender == self.toggleCheckBox_6:
            if state:
                self.spinBox.setEnabled(True)   # user can set value
                self.charge_above_timer.start(5000)
            else:
                self.spinBox.setEnabled(False)  # greyed out
                self.charge_above_timer.stop()

        # Charge-below notification (with spinbox)
        if sender == self.toggleCheckBox_7:
            if state:
                self.spinBox_2.setEnabled(True)
                self.charge_below_timer.start(5000)   # check every 5s
          
            else:
                self.spinBox_2.setEnabled(False)
                self.charge_below_timer.stop()
        
    # Save properly (toggled gives bool)
        self.settings.setValue(sender.objectName(), sender.isChecked())
        self.settings.sync()
        # print("Saving:", sender.objectName(), sender.isChecked())

        # CPU Temperature Monitor
        if sender == self.toggleCheckBox_8:  # CPU Temp Toggle
            if state:
                self.cpu_monitor.running = True   # <--- IMPORTANT
                self.cpu_monitor.start()
            else:
                self.cpu_monitor.stop()


    def show_battery_notification(self):
        battery = psutil.sensors_battery()
        if battery:
            plugged = "Charging" if battery.power_plugged else "Discharging"
            percent = battery.percent
            time_left = (
                f"{battery.secsleft // 3600}h {(battery.secsleft % 3600) // 60}m"
                if battery.secsleft != psutil.POWER_TIME_UNLIMITED
                else "Calculating..."
            )

            notification.notify(
                title="🔋 Battery Status",
                message=f"Battery: {percent}% ({plugged})\nTime left: {time_left}",
                timeout=5
            )

# If battery percent = 100 (for testing) AND laptop is charging →
# Shows notification.
# Plays a 10-sec beep sound + system alert sound.
# Stops the timer and switches OFF the toggle so alarm doesn’t repeat endlessly.
    def check_full_charge(self):
        battery = psutil.sensors_battery()
        if battery and battery.percent == 36 and battery.power_plugged:
            # 🔔 Show notification
            notification.notify(
                title="⚡ Full Charge Alarm",
                message="Battery is fully charged. Please unplug your charger!",
                timeout=8
            )

            # 🔊 Play beep sound (frequency=1000 Hz, duration=1500 ms)
            winsound.Beep(2000, 10000)

            # Or play system default sound
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)

            # Stop further alarms until user re-enables
            self.full_charge_timer.stop()
            self.toggleCheckBox_3.setChecked(False)

    # Charge-above notification
    def check_charge_above(self):
        """Check if battery is above threshold from spinBox"""
        battery = psutil.sensors_battery()
        if battery:
            threshold = self.spinBox.value()  # user-set threshold
            if battery.percent >= threshold and battery.power_plugged:
                notification.notify(
                    title="⚠️ Battery Level Alert",
                    message=f"Battery has reached {battery.percent}% (above {threshold}%).",
                    timeout=8
                )
                winsound.Beep(1500, 2000)
                self.charge_above_timer.stop()
                self.toggleCheckBox_6.setChecked(False)

    # Charge-below notification
    def check_charge_below(self):
        """Check if battery is below threshold from spinBox_below"""
        battery = psutil.sensors_battery()
        if battery:
            threshold = self.spinBox_2.value()
            if battery.percent <= threshold and not battery.power_plugged:
                notification.notify(
                    title="⚠️ Low Battery Alert",
                    message=f"Battery has dropped to {battery.percent}% (below {threshold}%).",
                    timeout=8
                )
                winsound.Beep(1000, 2000)  # lower tone for low battery
                self.charge_below_timer.stop()
                self.toggleCheckBox_7.setChecked(False)

    def toggle_theft_alarm(self, checked):
        if checked:
            self.theftWindow = TheftAlarmWindow()
            self.theftWindow.closed.connect(self.show_again)  # <-- Add this line!
            self.theftWindow.showFullScreen()
        else:
            if hasattr(self, "theftWindow"):
                self.theftWindow.timer.stop()
                self.theftWindow.clock_timer.stop()
                self.theftWindow.close() 

    def check_theft_alarm(self):
        battery = psutil.sensors_battery()
        if battery is not None:
            if not battery.power_plugged:  # unplugged
                winsound.Beep(2500, 1000)  # Theft alarm sound
                notification.notify(
                    title="⚠️ Theft Alarm",
                    message="Power source was disconnected!",
                    timeout=10
                )
                # keep beeping until user turns toggle off if you want
    def open_theft_alarm(self):
        self.theft_alarm = TheftAlarmWindow()
        self.theft_alarm.closed.connect(self.show_again)  # reconnect back
        self.theft_alarm.show()
        self.hide()  # hide settings page while theft alarm is open

    def show_again(self):
        # Reset the toggle when Theft Alarm is closed
        # print("show_again called")
        self.toggleCheckBox_5.setChecked(False)
        self.show()

    def handle_silent_toggle(self, state):
        # Loop through all QCheckBox widgets in this page
        for cb in self.findChildren(QCheckBox):
            if cb != self.silent_toggle:  # skip silent toggle itself
                cb.setDisabled(state == 2)  # disable if checked, enable if unchecked

        # Show or hide warning label
        if self.warning_label:
            if state == 2:  # Silent toggle ON
                self.warning_label.setText("Please turn off Silent Notification to use other options")
                self.warning_label.show()
            else:  # Silent toggle OFF
                self.warning_label.hide()

        # Toggle function
    def toggle_loop_full_charge(self, state):
        if state:
            self.loop_full_charge_timer.start(5000)  # check every 5 seconds
        else:
            self.loop_full_charge_timer.stop()

    # Alarm function
    def loop_full_charge_alarm(self):
        battery = psutil.sensors_battery()
        if battery and battery.percent >= 100 and battery.power_plugged:
            # Notification
            notification.notify(
                title="⚡ Loop Full Charge Alarm",
                message="Battery is fully charged! Please unplug your charger.",
                timeout=5
            )

            # Beep sound
            winsound.Beep(2000, 1500)
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)

    def handle_overheat(self, temp):
        from plyer import notification
        import winsound

        notification.notify(
            title="🔥 CPU Overheating!",
            message=f"CPU temperature reached {temp:.1f}°C",
            timeout=8
        )
        winsound.Beep(2500, 2000)

    

    

