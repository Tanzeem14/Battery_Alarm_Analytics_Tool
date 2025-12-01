import os,socket,ctypes,locale,subprocess,platform,psutil,winreg,ctypes
from PyQt5 import uic
from PyQt5.QtWidgets import QWidget
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from PyQt5.QtWidgets import QFileDialog, QMessageBox
from core.utils import resource_path

class SystemPage(QWidget):
    def get_machine_id(self):
        system = platform.system()
        try:
            if system == "Windows":
                output = subprocess.check_output("wmic csproduct get uuid", shell=True).decode(errors="ignore").strip().split("\n")
                return output[1].strip() if len(output) > 1 else "Unknown"
            elif system == "Linux":
                if os.path.exists("/etc/machine-id"):
                    return open("/etc/machine-id").read().strip()
            elif system == "Darwin":
                output = subprocess.check_output(["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"]).decode()
                for line in output.splitlines():
                    if "IOPlatformUUID" in line:
                        return line.split('"')[-2]
        except Exception:
            pass
        return "Unknown"
    def __init__(self):
        super().__init__()
        ui_file = resource_path("frontend/pages/SystemPage.ui")
         # Load the UI
        uic.loadUi(ui_file, self)
        self.scrollArea.setWidgetResizable(True)

         # button related system page
        self.refresh.clicked.connect(self.refresh_method)
        self.btnexport.clicked.connect(self.open_export_file)

        # Quick Actions buttons
        self.appsfeatures.clicked.connect(lambda: subprocess.Popen("start ms-settings:appsfeatures", shell=True))
        self.defaultapps.clicked.connect(lambda: subprocess.Popen("start ms-settings:defaultapps", shell=True))
        self.email.clicked.connect(lambda: subprocess.Popen("start outlookmail:", shell=True))
        self.sync.clicked.connect(lambda: subprocess.Popen("start ms-settings:sync", shell=True))
        self.date_time.clicked.connect(lambda: subprocess.Popen("start ms-settings:dateandtime", shell=True))
        self.win_update.clicked.connect(lambda: subprocess.Popen("start ms-settings:windowsupdate", shell=True))
        self.win_defender.clicked.connect(lambda: subprocess.Popen("start windowsdefender:", shell=True))
        self.recovery.clicked.connect(lambda: subprocess.Popen("start ms-settings:recovery", shell=True))
        #  # 🚀 Load system info right away
        self.update_system_info()
        #system page
    
    def open_export_file(self):

        # Gather all info from labels (excluding quick action section)
        info = {
            "Device Model": self.labelDeviceModel.text(),
            "Device Family": self.labelDeviceFamily.text(),
            "Device Manufacturer": self.labelDeviceManufacturer.text(),
            "App Name": self.labelAppName.text(),
            "OS Architecture": self.labelOSArch.text(),
            "OS Version": self.labelOSVersion.text(),
            "System Language": self.labelSystemLanguage.text(),
            "Machine Name": self.labelMachineName.text(),
            "Model": self.labelModel.text(),
            "Device Form": self.labelDeviceForm.text(),
            "Logical Processor": self.labelLogicalProcessor.text(),
            "Processor": self.labelProcessor.text(),
            "Page Size": self.labelPageSize.text(),
            "Memory Physical": self.labelMemoryPhysical.text(),
            "Memory Pagefile": self.labelMemoryPagefile.text(),
            "Memory Virtual": self.labelMemoryVirtual.text(),
            "Pagefile Disk": self.labelPagefileDisk.text(),
            "Memory Load": self.labelMemoryLoad.text(),
            "AC Line Status": self.labelACLineStatus.text(),
            "Battery Charge Status": self.labelBatteryChargeStatus.text(),
            "Battery Saver": self.labelBatterySaver.text(),
            "Battery Life": self.labelBatteryLife.text(),
            "Disk Total": self.labelDiskTotal.text(),
            "Disk Free": self.labelDiskFree.text(),
            "Domain Name": self.labelDomainName.text(),
            "Host Address": self.labelHostAddress.text(),
            "Address Type": self.labelAddressType.text(),
            "Node Type": self.labelNodeType.text(),
            "Connected Profile": self.labelConnectedProfile.text(),
            "IANA Type": self.labelIANAType.text(),
            "Inbound Speed": self.labelInboundSpeed.text(),
            "Outbound Speed": self.labelOutboundSpeed.text(),
        }

        # Ask user for file location
        filePath, _ = QFileDialog.getSaveFileName(self, "Export System Info as PDF", "system_info.pdf", "PDF Files (*.pdf)")
        if not filePath:
            return

        try:
            c = canvas.Canvas(filePath, pagesize=letter)
            width, height = letter
            y = height - 40
            c.setFont("Helvetica-Bold", 16)
            c.drawString(40, y, "System Information Report")
            y -= 30
            c.setFont("Helvetica", 11)
            for key, value in info.items():
                c.drawString(40, y, f"{key}: {value}")
                y -= 18
                if y < 50:
                    c.showPage()
                    y = height - 40
                    c.setFont("Helvetica", 11)
            c.save()
            QMessageBox.information(self, "Export Successful", f"System information exported to {filePath}")
        except Exception as e:
            QMessageBox.critical(self, "Export Failed", f"Error exporting PDF: {e}")
   
    def refresh_method(self):
        self.update_system_info()

    def get_device_model(self):
        system=platform.system()
        try:
            if system == "Windows":
                output=subprocess.check_output(
                    "wmic computersystem get model",shell=True
                ).decode(errors="ignore").strip().split("\n")
                return output[1].strip() if len(output) > 1 else "Unknown"
            elif system == "Linux":
                path="/sys/devices/virtual/dmi/id/product_name"
                if os.path.exists(path):
                    
                    return open(path).read().strip()
        except:
            pass
        return "Unknown"
    
    def get_device_manufacturer(self):
        system = platform.system()
        try:
            if system == "Windows":
                output = subprocess.check_output(
                    "wmic computersystem get manufacturer", shell=True
                ).decode(errors="ignore").strip().split("\n")
                return output[1].strip() if len(output) > 1 else "Unknown"
            elif system == "Linux":
                path = "/sys/devices/virtual/dmi/id/sys_vendor"
                if os.path.exists(path):
                    return open(path).read().strip()
            elif system == "Darwin":
                return "Apple"
        except:
            pass
        return "Unknown"

    # --- System Page Size ---
    def get_page_size(self):
        try:
            if platform.system() == "Windows":
                sys_info = ctypes.create_string_buffer(36)
                ctypes.windll.kernel32.GetSystemInfo(ctypes.byref(sys_info))
                # Not straightforward in ctypes, fallback:
                return os.sysconf("SC_PAGE_SIZE") // 1024
            else:
                return os.sysconf("SC_PAGE_SIZE") // 1024
        except:
            return 0

    # --- Battery Extra ---
    def get_battery_life(self):
        try:
            battery = psutil.sensors_battery()
            if battery and battery.secsleft > 0:
                h, m = divmod(battery.secsleft // 60, 60)
                return f"{h}h {m}m"
        except:
            pass
        return "N/A"

    # --- Network ---
    def get_connected_profile(self):
        if platform.system() == "Windows":
            try:
                out = subprocess.check_output("netsh wlan show interfaces", shell=True).decode()
                for line in out.splitlines():
                    if "Profile" in line:
                        return line.split(":")[1].strip()
            except:
                pass
        return "N/A"

    def get_address_type(self,ip):
        return "IPv6" if ":" in ip else "IPv4"

    def get_battery_saver_status(self):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\BatterySaver"
            )
            value, _ = winreg.QueryValueEx(key, "BatterySaverOn")
            return "On" if value == 1 else "Off"
        except Exception:
            return "Off"  # Fallback if key doesn't exist


    def update_system_info(self):
        # --- Device Info ---
        self.labelDeviceModel.setText(self.get_device_model())
        self.labelDeviceFamily.setText(platform.system())
        self.labelDeviceManufacturer.setText(self.get_device_manufacturer())
        # --- Unique Machine ID ---
        if hasattr(self, 'labelMachineID'):
            self.labelMachineID.setText(self.get_machine_id())

        # --- App Info ---
        self.labelAppName.setText("Battery Alarm Analytics, v1.0")

        # --- OS Info ---
        self.labelOSArch.setText(platform.architecture()[0])
        self.labelOSVersion.setText(platform.version())
        self.labelSystemLanguage.setText(locale.getdefaultlocale()[0])

        # --- Machine Info ---
        self.labelMachineName.setText(socket.gethostname())
        self.labelModel.setText(self.get_device_model())
        self.labelDeviceForm.setText(platform.system())
        self.labelLogicalProcessor.setText(str(psutil.cpu_count(logical=True)))
        self.labelProcessor.setText(platform.processor())
        self.labelPageSize.setText(f"{self.get_page_size()} KB")
        # --- Memory ---
        mem = psutil.virtual_memory()
        self.labelMemoryPhysical.setText(f"{mem.total // (1024**3)} GB")
        self.labelMemoryPagefile.setText(f"{mem.used // (1024**3)} GB")
        self.labelMemoryVirtual.setText(f"{mem.available // (1024**3)} GB")
        self.labelPagefileDisk.setText(f"{mem.total // (1024**3)} GB")
        self.labelMemoryLoad.setText(f"{mem.percent} %")

        # --- Battery ---
        try:
            battery = psutil.sensors_battery()
            if battery:
                self.labelACLineStatus.setText("Online" if battery.power_plugged else "Offline")
                self.labelBatteryChargeStatus.setText(f"{battery.percent} %")
                self.labelBatterySaver.setText(self.get_battery_saver_status())
                self.labelBatteryLife.setText(self.get_battery_life())
            else:
                self.labelACLineStatus.setText("N/A")
                self.labelBatteryChargeStatus.setText("N/A")
                self.labelBatterySaver.setText("N/A")
                self.labelBatteryLife.setText("N/A")
                self.labelBatterySaver.setText("N/A")
        except:
            pass

        # --- Disk ---
        disk = psutil.disk_usage('/')
        self.labelDiskTotal.setText(f"{disk.total // (1024**3)} GB")
        self.labelDiskFree.setText(f"{disk.free // (1024**3)} GB")

        # --- Network ---
        hostname = socket.gethostname()
        self.labelDomainName.setText(hostname)
        try:
            ip = socket.gethostbyname(hostname)
            self.labelHostAddress.setText(ip)
            self.labelAddressType.setText(self.get_address_type(ip))
        except:
            self.labelHostAddress.setText("N/A")
            self.labelAddressType.setText("N/A")

        # Set node type according to platform type
        system = platform.system().lower()
        node_type = None
        if system == 'windows':
            try:
                import wmi
                c = wmi.WMI()
                for cs in c.Win32_ComputerSystem():
                    pc_type = getattr(cs, 'PCSystemType', None)
                    # 1: Desktop, 2: Mobile, 3: Workstation, 4: Enterprise Server, 5: SOHO Server, 6: Appliance PC, 7: Performance Server, 8: Slate, 9: Maximum
                    if pc_type == 1:
                        node_type = 'Desktop'
                    elif pc_type == 2:
                        node_type = 'Laptop'
                    elif pc_type == 8:
                        node_type = 'Hybrid'
                    else:
                        node_type = platform.node()
            except Exception:
                node_type = platform.node()
        elif system == 'linux':
            # Simple heuristic: if 'laptop' or 'notebook' in model, call it Laptop
            model = self.get_device_model().lower()
            if 'laptop' in model or 'notebook' in model:
                node_type = 'Laptop'
            else:
                node_type = 'Desktop'
        elif system == 'darwin':
            # MacBook is laptop, iMac is desktop
            model = self.get_device_model().lower()
            if 'macbook' in model:
                node_type = 'Laptop'
            elif 'imac' in model:
                node_type = 'Desktop'
            else:
                node_type = platform.node()
        else:
            node_type = platform.node()
        self.labelNodeType.setText(node_type)
        self.labelConnectedProfile.setText(self.get_connected_profile())
        self.labelIANAType.setText(", ".join(psutil.net_if_addrs().keys()))

        net = psutil.net_io_counters()
        self.labelInboundSpeed.setText(f"{net.bytes_recv // 1024} KB")
        self.labelOutboundSpeed.setText(f"{net.bytes_sent // 1024} KB")

    