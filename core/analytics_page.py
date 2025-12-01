# base widget classes to build the GUI
from PyQt5 import uic,QtWidgets
from PyQt5.QtWidgets import QWidget,QVBoxLayout
# timers for periodic updates
from PyQt5.QtCore import QTimer 
# embed Matplotlib plots inside PyQt widgets
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas #FigureCanvas acts like a “bridge” between PyQt and Matplotlib.
from matplotlib.figure import Figure #Figure is the actual Matplotlib figure (a blank canvas for graphs).
import pandas as pd
import matplotlib.dates as mdates #matplotlib.dates → For formatting time axis (%H:%M).
from pathlib import Path #Path → To handle file paths in a clean cross-platform way.
import psutil,os,sqlite3,datetime,subprocess
# used to keep a small recent-history buffer (runtime_history)
from collections import deque
# parse the HTML battery report produced by Windows to extract capacities/wear
from bs4 import BeautifulSoup
from PyQt5.QtChart import QChart, QChartView, QPieSeries
from PyQt5.QtGui import QPainter, QColor
from core.utils import resource_path
import sys

runtime_history = deque(maxlen=10)

# Creates a directory for storing the SQLite DB and logs
def get_app_dir():
    """Always use a fixed folder inside user's AppData"""
    base = Path(os.getenv("LOCALAPPDATA", Path.home()))
    app_dir = base / "Battery_Analytics"
    app_dir.mkdir(parents=True, exist_ok=True)
    return app_dir

APP_DIR = get_app_dir()
DB_PATH = APP_DIR / "battery_logs.sqlite"
LOG_PATH = APP_DIR / "log.txt"

def ensure_db_initialized():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS battery_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            percent INTEGER NOT NULL,
            is_plugged INTEGER NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def generate_battery_report():
    report_path = Path.home() / "battery_report.html"
    cmd = f"powercfg /batteryreport /output \"{report_path}\""
    try:
        subprocess.run(["powershell", "-Command", cmd], check=True)
        return report_path
    except Exception as e:
        print("Failed to generate battery report:", e)
        return None

# Give the depletion percentage since purchase
def get_battery_wear(report_path):
    try:
        with open(report_path, "r", encoding="utf-8") as f:
            soup = BeautifulSoup(f, "html.parser")

        design = full = None

        tables = soup.find_all("table")
        for table in tables:
            for row in table.find_all("tr"):
                cols = row.find_all("td")
                if len(cols) >= 2:
                    # Make the check case-insensitive and strip spaces
                    header = cols[0].text.strip().lower()
                    value = cols[1].text.strip().replace(" mWh","").replace(",","")
                    if "design capacity" in header:
                        try:
                            design = int(value)
                        except:
                            pass
                    elif "full charge capacity" in header:
                        try:
                            full = int(value)
                        except:
                            pass

        if design is None or full is None:
            print("Could not find Design or Full Charge Capacity in report")
            return None  # fail gracefully

        wear_percent = round((1 - full / design) * 100, 2)
        return wear_percent

    except Exception as e:
        print("Failed to parse battery report:", e)
        return None

def format_hours_to_hm(hours):
    try:
        hours = float(hours)
        total_minutes = int(hours * 60)
        h, m = divmod(total_minutes, 60)

        return f"{h} Hour{'s' if h != 1 else ''} {m} Minute{'s' if m != 1 else ''}"
    except (ValueError, TypeError):
        return str(hours)

# Gives both mWh and % capacities  
def get_battery_capacities_split(report_path):
    """
    Extracts Design Capacity and Current Full Charge Capacity
    in both mWh and % (separately).
    """
    from bs4 import BeautifulSoup

    try:
        with open(report_path, "r", encoding="utf-8") as f:
            soup = BeautifulSoup(f, "html.parser")

        design = full = None
        tables = soup.find_all("table")

        for table in tables:
            for row in table.find_all("tr"):
                cols = row.find_all("td")
                if len(cols) >= 2:
                    header = cols[0].text.strip().lower()
                    value = cols[1].text.strip().replace(" mWh", "").replace(",", "")
                    if "design capacity" in header:
                        try:
                            design = int(value)
                        except:
                            pass
                    elif "full charge capacity" in header:
                        try:
                            full = int(value)
                        except:
                            pass

        # Percent calculations
        design_percent = 100 if design else None
        current_percent = round((full / design) * 100, 2) if design and full else None

        return {
            "design_mWh": design,
            "current_mWh": full,
            "design_percent": design_percent,
            "current_percent": current_percent
        }

    except Exception as e:
        print("Failed to parse battery report:", e)
        return {
            "design_mWh": None,
            "current_mWh": None,
            "design_percent": None,
            "current_percent": None
        }
    
def get_latest_remaining(report_path):
    """
    Extracts the most recent remaining charge (percentage + mWh)
    from the 'Recent usage' section of battery-report.html.
    """
    try:
        with open(report_path, "r", encoding="utf-8") as f:
            soup = BeautifulSoup(f, "html.parser")

        # Find all tables
        tables = soup.find_all("table")
        latest_remaining = None

        for table in tables:
            headers = [th.text.strip().lower() for th in table.find_all("th")]
            if "capacity remaining" in headers:  # Found the "Recent usage" table
                rows = table.find_all("tr")
                if rows:
                    last_row = rows[-1].find_all("td")  # last <tr> -> latest entry
                    if len(last_row) >= 5:  # columns: time, state, source, %, mWh
                        percent = last_row[3].text.strip().replace("%", "")
                        mwh = last_row[4].text.strip().replace(" mWh", "").replace(",", "")
                        latest_remaining = {
                            "remaining_percent": int(percent),
                            "remaining_mWh": int(mwh)
                        }
                break

        return latest_remaining

    except Exception as e:
        print("Failed to extract remaining capacity:", e)
        return None

class AnalyticsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        ui_file = resource_path("frontend/pages/AnalyticsPage.ui")
        # Load the UI
        uic.loadUi(ui_file, self)
        
        ensure_db_initialized()

# Generate battery report only ONCE
        self.report_path = generate_battery_report()

        # Call once at startup
        # Immediate data at launch.
        self.update_battery_runtime()

        # Refresh every 30s
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_battery_runtime)
        self.timer.start(30000)

        # Setup matplotlib canvas
        self.canvas = FigureCanvas(Figure(figsize=(12,10)))
        layout = self.plotWidget.layout()
        if not layout:
            layout = QVBoxLayout(self.plotWidget)
        layout.addWidget(self.canvas)
        self.ax = self.canvas.figure.add_subplot(111) 
        #Add a subplot (the graphing area) inside the figure.
        #111 → 1 row, 1 column, 1 plot.

        # Connect ComboBox / Refresh button
        self.comboBoxHours.currentIndexChanged.connect(self.update_plot)
        self.btnRefresh.clicked.connect(self.update_plot)
        self.comboBoxChartType.currentIndexChanged.connect(self.update_plot)

        #To see which apps consume more battery
        self.btnApp.clicked.connect(self.open_app_usage)  
        # Initial plot
        self.plot_battery(int(self.comboBoxHours.currentText()))

         # Example: read from log or compute dynamically
        time_on_battery, time_plugged_in = self.get_battery_usage_data()

        self.add_donut_chart(time_on_battery, time_plugged_in)

    def plot_battery(self, hours):
        query = """
        SELECT timestamp, percent, is_plugged
        FROM battery_log
        WHERE timestamp >= datetime('now', ?)
        ORDER BY timestamp;
        """
        with sqlite3.connect(DB_PATH) as conn:
            df = pd.read_sql_query(query, conn, params=(f'-{hours} hours',))

        self.ax.clear()
        if df.empty:
            self.ax.text(0.5, 0.5, f"No data for last {hours} hours.",
                        ha="center", va="center", transform=self.ax.transAxes)
        else:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            chart_type = self.comboBoxChartType.currentText().strip().lower()

            if chart_type == "line":
                self.ax.plot(df['timestamp'], df['percent'], marker='o', label="Battery %")
                # Plug/unplug markers
                self.ax.scatter(df['timestamp'], df['percent'],
                                c=df['is_plugged'].map({1: 'green', 0: 'red'}),
                                label="Plugged / Unplugged", s=50)
                # Axes formatting for line
                self.ax.set_xlabel("Time")
                self.ax.set_ylabel("Battery %")
                self.ax.set_ylim(0, 100)
                self.ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
                self.canvas.figure.autofmt_xdate()

            elif chart_type == "column":
            # each bar has width of 3 minutes
                bar_width = pd.Timedelta(minutes=3)

                colors = df['is_plugged'].map({1: 'green', 0: 'red'})

                self.ax.bar(df['timestamp'], df['percent'], 
                            width=bar_width, color=colors, alpha=0.7, label="Battery %")
                # # Plug/unplug markers
                # self.ax.scatter(df['timestamp'], df['percent'],
                #                 c=df['is_plugged'].map({1: 'green', 0: 'red'}),
                #                 label="Plugged / Unplugged", s=50)
                # Axes formatting for column
                self.ax.set_xlabel("Time")
                self.ax.set_ylabel("Battery %")
                self.ax.set_ylim(0, 100)
                self.ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
                self.canvas.figure.autofmt_xdate()

            elif chart_type == "bar":  # horizontal bar chart
                # use index for bar positions
                y_pos = range(len(df))

                # color by plug/unplug
                colors = df['is_plugged'].map({1: 'green', 0: 'red'})

                self.ax.barh(y_pos, df['percent'], color=colors, alpha=0.8, label="Battery %")

                # set y-ticks as formatted timestamps
                self.ax.set_yticks(y_pos)
                self.ax.set_yticklabels(df['timestamp'].dt.strftime("%I:%M %p"))

                # latest time on top
                self.ax.invert_yaxis()

                # axes formatting
                self.ax.set_xlabel("Battery %")
                self.ax.set_xlim(0, 100)
                self.ax.set_ylabel("Time")


            elif chart_type == "bubble":
                self.ax.scatter(df['timestamp'], df['percent'],
                            s=df['percent']*2, alpha=0.5, label="Battery % (Bubble)")
                # Plug/unplug markers
                self.ax.scatter(df['timestamp'], df['percent'],
                                c=df['is_plugged'].map({1: 'green', 0: 'red'}),
                                label="Plugged / Unplugged", s=50)
                # Axes formatting for bubble
                self.ax.set_xlabel("Time")
                self.ax.set_ylabel("Battery %")
                self.ax.set_ylim(0, 100)
                self.ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
                self.canvas.figure.autofmt_xdate()

            # Common: title, legend, grid
            self.ax.set_title(f"Battery Percentage (Last {hours} Hours)")
            self.ax.legend()
            self.ax.grid(True)

        self.canvas.draw()


    def update_plot(self):
        # self.plot_battery(int(self.comboBoxHours.currentText()))
        hours = int(self.comboBoxHours.currentText())
        # chart_type = self.comboBoxChartType.currentText()
        # print(f"DEBUG: Update called → Hours={hours}, Chart={chart_type}")  # 👈
        self.plot_battery(hours)

    def open_app_usage(self):
        try:
            import subprocess
            subprocess.run("start ms-settings:batterysaver-settings", shell=True)
        except Exception as e:
            from PyQt5 import QtWidgets
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to open App Usage settings:\n{e}")

    def calculate_battery_times(self):
        """
        Returns a dictionary with:
        - 'ideal_runtime': discharge time from logs or psutil
        - 'adjusted_runtime': adjusted discharge time
        - 'charge_cpu': full charge time under CPU-intensive load (hours)
        - 'charge_mod': full charge time under moderate usage (hours)
        - 'charge_off': full charge time when device is off (hours)
        """
        result = {}

        # -------------------- Discharge runtime --------------------
        try:
            with sqlite3.connect(DB_PATH) as conn:
                df = pd.read_sql_query("""
                    SELECT timestamp, percent 
                    FROM battery_log 
                    WHERE is_plugged = 0
                    ORDER BY timestamp DESC LIMIT 20
                """, conn)
        except Exception:
            df = pd.DataFrame()

        if df.empty or len(df) < 2:
            battery = psutil.sensors_battery()
            if not battery:
                result['ideal_runtime'] = "Battery data unavailable"
                result['adjusted_runtime'] = "Battery data unavailable"
            else:
                secs_left = battery.secsleft
                if secs_left in (psutil.POWER_TIME_UNKNOWN, -2):
                    runtime_str = "Calculating..."
                elif secs_left == psutil.POWER_TIME_UNLIMITED:
                    runtime_str = "Unlimited (Plugged in)"
                else:
                    runtime_str = str(datetime.timedelta(seconds=secs_left))
                result['ideal_runtime'] = runtime_str
                result['adjusted_runtime'] = runtime_str
        else:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.sort_values("timestamp")
            df = df[df['percent'].diff().fillna(0) < 0]  # only discharges
            if len(df) < 2:
                result['ideal_runtime'] = "Calculating..."
                result['adjusted_runtime'] = "Calculating..."
            else:
                time_diff = (df['timestamp'].iloc[-1] - df['timestamp'].iloc[0]).total_seconds()
                percent_diff = df['percent'].iloc[0] - df['percent'].iloc[-1]
                secs_per_percent = time_diff / percent_diff if percent_diff > 0 else 0
                total_runtime_secs = secs_per_percent * 100
                runtime_str = str(datetime.timedelta(seconds=int(total_runtime_secs)))
                result['ideal_runtime'] = runtime_str
                result['adjusted_runtime'] = runtime_str

        # -------------------- Full charge estimates --------------------
         # --- Full charge estimates ---
        battery = psutil.sensors_battery()
        result['charge_cpu'] = result['charge_mod'] = result['charge_off'] = "Calculating..."
        if battery:
            avg_secs_per_percent = self.calculate_charge_rates()
            if avg_secs_per_percent:
                percent_left = 100 - battery.percent
                factors = {"cpu": 1.5, "mod": 1.0, "off": 0.8}
                result['charge_cpu'] = round(avg_secs_per_percent * percent_left * factors["cpu"] / 3600, 2)
                result['charge_mod'] = round(avg_secs_per_percent * percent_left * factors["mod"] / 3600, 2)
                result['charge_off'] = round(avg_secs_per_percent * percent_left * factors["off"] / 3600, 2)

        return result

    def update_battery_runtime(self):
        times = self.calculate_battery_times()

        # Runtime values (leave unchanged)
        self.labelIdealRuntime.setText(f"Ideally lasts for {times['ideal_runtime']} [100% to 0%]")
        self.labelAdjustedRuntime.setText(f"Adjusted full run time {times['adjusted_runtime']}")

        # ✅ Charge times (formatted into H:M)
        self.labelChargeCPU.setText(
            f"Charges in {format_hours_to_hm(times['charge_cpu'])} (CPU intensive)"
        )
        self.labelChargeMod.setText(
            f"With moderate usage {format_hours_to_hm(times['charge_mod'])}"
        )
        self.labelChargeOff.setText(
            f"When the device is turned off charges in {format_hours_to_hm(times['charge_off'])}"
        )

        # Charge/discharge rates
        rates = self.calculate_charge_discharge_rate()
        self.labelChargeRate.setText(f"~{rates['charge_rate']} % per hour")
        self.labelDischargeRate.setText(f"~{rates['discharge_rate']} % per hour")

        # ✅ Battery wear (use existing report path)
        if self.report_path:
            wear = get_battery_wear(self.report_path)
            if wear is not None:
                self.labelTotalDepleted.setText(f"{wear}%")
            else:
                self.labelTotalDepleted.setText("Battery wear unavailable")

        # ✅ Capacities (use existing report path)
        if self.report_path:
            caps = get_battery_capacities_split(self.report_path)
            latest = get_latest_remaining(self.report_path)

            if caps["design_mWh"] and caps["current_mWh"]:
                # mWh labels
                self.labelDesignCapacity_mWh.setText(
                    f"Design Capacity: {caps['design_mWh']} mWh"
                )
                self.labelCurrentCapacity_mWh.setText(
                    f"Current Capacity: {caps['current_mWh']} mWh"
                )

                # ✅ Only use latest remaining if it exists
                if latest and "remaining_mWh" in latest:
                    self.labelRemainingCapacity_mWh.setText(
                        f"Remaining: {latest['remaining_mWh']} mWh"
                    )
                else:
                    self.labelRemainingCapacity_mWh.setText("Remaining: N/A")

                # % labels
                self.labelDesignCapacity_percent.setText(f"{caps['design_percent']}%")
                self.labelCurrentCapacity_percent.setText(f"{caps['current_percent']}%")
            else:
                # Fallback texts if capacities couldn't be read
                self.labelDesignCapacity_mWh.setText("Design Capacity: N/A")
                self.labelCurrentCapacity_mWh.setText("Current Capacity: N/A")
                self.labelRemainingCapacity_mWh.setText("Remaining: N/A")
                self.labelDesignCapacity_percent.setText("N/A")
                self.labelCurrentCapacity_percent.setText("N/A")

            # Charge/discharge rates in % and mWh
            rates_percent = self.calculate_charge_discharge_rate()
            rates_mWh = self.calculate_charge_discharge_rate_mWh()
            self.labelChargeRate.setText(
                f"~{rates_percent['charge_rate']} % per hour (~{rates_mWh['charge_rate_mWh']} mWh/h)"
            )
            self.labelDischargeRate.setText(
                f"~{rates_percent['discharge_rate']} % per hour (~{rates_mWh['discharge_rate_mWh']} mWh/h)"
            )

    def calculate_charge_rates(self):
        """Return average seconds per 1% while charging from logs."""
        try:
            with sqlite3.connect(DB_PATH) as conn:
                df = pd.read_sql_query("""
                    SELECT timestamp, percent FROM battery_log
                    WHERE is_plugged = 1
                    ORDER BY timestamp DESC LIMIT 50
                """, conn)
        except Exception:
            return None

        if df.empty or len(df) < 2:
            return None

        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values("timestamp")
        df['time_diff'] = df['timestamp'].diff().dt.total_seconds()
        df['percent_diff'] = df['percent'].diff()
        df = df[df['percent_diff'] > 0]  # only positive changes
        if df.empty:
            return None

        return (df['time_diff'] / df['percent_diff']).mean()


    def calculate_charge_discharge_rate(self):
        """
        Returns a dict:
          {"charge_rate": <percent_per_hour float>, "discharge_rate": <percent_per_hour float>}
        Always returns numeric values (with reasonable fallbacks) to avoid None * float errors.
        """
        try:
            with sqlite3.connect(DB_PATH) as conn:
                df = pd.read_sql_query("""
                    SELECT timestamp, percent, is_plugged
                    FROM battery_log
                    ORDER BY timestamp DESC LIMIT 200
                """, conn)
        except Exception:
            # If DB read fails, fallback to psutil-based heuristics
            df = pd.DataFrame()

        # If not enough log data, return safe defaults
        if df.empty or len(df) < 2:
            # Try using psutil as a fallback (coarse estimate)
            try:
                battery = psutil.sensors_battery()
                if battery and battery.secsleft not in (psutil.POWER_TIME_UNKNOWN, psutil.POWER_TIME_UNLIMITED, -2):
                    # secsleft -> translate to percent/hour estimate if possible (very approximate)
                    # if secsleft very large or unknown, fall back to defaults
                    # We'll still return defaults since secsleft doesn't give rate directly
                    pass
            except Exception:
                pass
            # sensible defaults (non-zero to avoid divide errors)
            return {"charge_rate": 20.0, "discharge_rate": 10.0}

        # Compute rates from logs
        try:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.sort_values("timestamp")
            # time in hours between consecutive samples
            df['time_diff_hours'] = df['timestamp'].diff().dt.total_seconds() / 3600.0
            df['percent_diff'] = df['percent'].diff()

            # charge rate: positive percent changes while plugged
            charge_df = df[(df['percent_diff'] > 0) & (df['is_plugged'] == 1) & (df['time_diff_hours'] > 0)]
            if not charge_df.empty:
                # percent per hour = percent_diff / time_hours
                charge_rates = (charge_df['percent_diff'] / charge_df['time_diff_hours']).replace([pd.NA, pd.NaT], 0).dropna()
                charge_rate = float(charge_rates.mean()) if not charge_rates.empty else None
            else:
                charge_rate = None

            # discharge rate: negative percent changes while unplugged (make positive value)
            discharge_df = df[(df['percent_diff'] < 0) & (df['is_plugged'] == 0) & (df['time_diff_hours'] > 0)]
            if not discharge_df.empty:
                discharge_rates = ((-discharge_df['percent_diff']) / discharge_df['time_diff_hours']).replace([pd.NA, pd.NaT], 0).dropna()
                discharge_rate = float(discharge_rates.mean()) if not discharge_rates.empty else None
            else:
                discharge_rate = None

        except Exception:
            charge_rate = None
            discharge_rate = None

        # Fallbacks (if None or NaN)
        if charge_rate is None or not (isinstance(charge_rate, (int, float))):
            charge_rate = 20.0
        if discharge_rate is None or not (isinstance(discharge_rate, (int, float))):
            discharge_rate = 10.0

        # Make them reasonable and rounded
        try:
            return {"charge_rate": round(float(charge_rate), 2), "discharge_rate": round(float(discharge_rate), 2)}
        except Exception:
            return {"charge_rate": 20.0, "discharge_rate": 10.0}


    def calculate_charge_discharge_rate_mWh(self):
        """
        Returns:
        - charge_rate_mWh: mWh per hour while charging
        - discharge_rate_mWh: mWh per hour while discharging
        """
        rates_percent = self.calculate_charge_discharge_rate()
        caps = get_battery_capacities_split(self.report_path)

        current_mWh = caps.get("current_mWh")

        # If missing capacity → cannot calculate mWh rates
        if not current_mWh or not isinstance(current_mWh, (int, float)):
            return {
                "charge_rate_mWh": 0.0,
                "discharge_rate_mWh": 0.0
            }

        # Safe defaults: convert None → 0
        charge_pct = rates_percent.get("charge_rate") or 0
        discharge_pct = rates_percent.get("discharge_rate") or 0

        charge_rate_mWh = charge_pct * (current_mWh / 100)
        discharge_rate_mWh = discharge_pct * (current_mWh / 100)

        return {
            "charge_rate_mWh": round(charge_rate_mWh, 2),
            "discharge_rate_mWh": round(discharge_rate_mWh, 2)
        }
        
    def calculate_total_depletion(self):
        """
        Returns total % battery depleted since full charge.
        """
        battery = psutil.sensors_battery()
        if not battery:
            return "N/A"
        
        total_depleted = 100 - battery.percent
        return total_depleted

    def get_battery_usage_data(self):
        """
        Replace this with your actual log-reader function.
        For now, just an example:
        """
        time_on_battery = 520   # minutes
        time_plugged_in = 180   # minutes
        return time_on_battery, time_plugged_in

    def add_donut_chart(self, time_on_battery, time_plugged_in):
        total_time = time_on_battery + time_plugged_in
        if total_time == 0:
            battery_pct = plugged_pct = 0
        else:
            battery_pct = (time_on_battery / total_time) * 100
            plugged_pct = (time_plugged_in / total_time) * 100

        # Create series
        series = QPieSeries()
        series.append("Plugged in", plugged_pct)
        series.append("On Battery", battery_pct)

        # ✅ Enable percentage labels for each slice
        for slice in series.slices():
            slice.setLabelVisible(True)
            slice.setLabel(f"{slice.label()} {slice.percentage() * 100:.1f}%")

        # Donut effect
        series.setHoleSize(0.5)
        series.setPieSize(0.9)

        # Style slices
        slice1 = series.slices()[0]
        slice1.setBrush(QColor("#2196F3"))  # blue
        slice1.setLabelVisible(True)

        slice2 = series.slices()[1]
        slice2.setBrush(QColor("#FFC107"))  # yellow
        slice2.setLabelVisible(True)

        # Chart
        chart = QChart()
        chart.addSeries(series)
        chart.legend().setVisible(True)
        chart.legend().markers(series)[0].setLabel("Plugged in")
        chart.legend().markers(series)[1].setLabel("On Battery")

        # Chart view
        chartview = QChartView(chart)
        chartview.setRenderHint(QPainter.Antialiasing)

        # Put chart into frame
        layout = QtWidgets.QVBoxLayout(self.donut_chart_frame)
        layout.addWidget(chartview)
        self.donut_chart_frame.setLayout(layout)

    def calculate_charge_discharge_rate_mWh(self):
        """
        Returns:
        - charge_rate_mWh: mWh per hour while charging
        - discharge_rate_mWh: mWh per hour while discharging
        """
        rates_percent = self.calculate_charge_discharge_rate()
        caps = get_battery_capacities_split(self.report_path)
        
        design_mWh = caps.get("design_mWh")
        current_mWh = caps.get("current_mWh")
        
        if not design_mWh or not current_mWh:
            return {"charge_rate_mWh": None, "discharge_rate_mWh": None}

        # Convert % per hour → mWh per hour (based on full charge capacity)
        charge_rate_mWh = rates_percent["charge_rate"] * (current_mWh / 100)
        discharge_rate_mWh = rates_percent["discharge_rate"] * (current_mWh / 100)
        
        return {
            "charge_rate_mWh": round(charge_rate_mWh, 2),
            "discharge_rate_mWh": round(discharge_rate_mWh, 2)
        }

    




            
    