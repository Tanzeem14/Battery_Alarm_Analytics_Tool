from PyQt5.QtCore import QThread, pyqtSignal
import wmi
import pythoncom
import time

class CpuTempMonitor(QThread):
    overheat_signal = pyqtSignal(float)

    def __init__(self, threshold=75):
        super().__init__()
        self.threshold = threshold
        self.running = False

    def run(self):
        pythoncom.CoInitialize()   # ✅ Important fix for WMI inside thread
        self.running = True
        try:
            w = wmi.WMI(namespace="root\\OpenHardwareMonitor")
            while self.running:
                sensors = w.Sensor()
                for sensor in sensors:
                    if sensor.SensorType == "Temperature" and "CPU" in sensor.Name:
                        if sensor.Value >= self.threshold:
                            self.overheat_signal.emit(sensor.Value)
                time.sleep(5)
        except Exception as e:
            print(f"Error reading temperature: {e}")

    # def run(self):
    #     import random
    #     import time

    #     # ⚡ Fake testing loop (remove later when using real temps)
    #     while self.running:
    #         fake_temp = random.randint(1, 10)  # simulate CPU temp
    #         print("Simulated Temp:", fake_temp)  # debug print
    #         if fake_temp >= self.threshold:
    #             self.overheat_signal.emit(fake_temp)
    #         time.sleep(5)  # check every 5 sec


    def stop(self):
        self.running = False
        self.quit()
        self.wait()
