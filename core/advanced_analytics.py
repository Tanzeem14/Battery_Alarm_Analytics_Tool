from PyQt5 import uic
from PyQt5.QtWidgets import QWidget, QVBoxLayout
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import pandas as pd
import sqlite3
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.colors as mcolors
from pathlib import Path
from core.utils import resource_path

APP_DIR = Path.home() / "AppData" / "Local" / "Battery_Analytics"
DB_PATH = APP_DIR / "battery_logs.sqlite"

class Advance_analytic(QWidget):
    def __init__(self):
        super().__init__()
        ui_file = resource_path('frontend/pages/advanced.ui')
        uic.loadUi(ui_file, self)

        # ---------------- Heat-map canvas ----------------
        self.canvas = FigureCanvas(Figure(figsize=(12, 8)))
        placeholder = self.findChild(QWidget, "widget_2")
        if placeholder is not None:
            layout = placeholder.layout() or QVBoxLayout(placeholder)
            placeholder.setLayout(layout)
            layout.addWidget(self.canvas)
        else:
            layout = self.findChild(QVBoxLayout, "verticalLayout") or QVBoxLayout(self)
            layout.addWidget(self.canvas)
        self.ax = self.canvas.figure.add_subplot(111)

        # ---------------- Range-distribution bar chart ----------------
        self.bar_canvas = FigureCanvas(Figure(figsize=(12, 8)))
        bar_placeholder = self.findChild(QWidget, "widget_5")
        if bar_placeholder is not None:
            bar_layout = bar_placeholder.layout() or QVBoxLayout(bar_placeholder)
            bar_placeholder.setLayout(bar_layout)
            bar_layout.addWidget(self.bar_canvas)
        else:
            bar_layout = self.findChild(QVBoxLayout, "verticalLayout") or QVBoxLayout(self)
            bar_layout.addWidget(self.bar_canvas)
        self.bar_ax = self.bar_canvas.figure.add_subplot(111)

        # ---------------- Drop/charge graph ----------------
        self.drop_canvas = FigureCanvas(Figure(figsize=(12, 4)))
        drop_placeholder = self.findChild(QWidget, "widget_4")
        if drop_placeholder is not None:
            drop_layout = drop_placeholder.layout() or QVBoxLayout(drop_placeholder)
            drop_placeholder.setLayout(drop_layout)
            drop_layout.addWidget(self.drop_canvas)
        else:
            drop_layout = self.findChild(QVBoxLayout, "verticalLayout") or QVBoxLayout(self)
            drop_layout.addWidget(self.drop_canvas)
        self.drop_ax = self.drop_canvas.figure.add_subplot(111)

        # ---------------- Combo box updates ----------------
        self.comboBox.currentIndexChanged.connect(self.on_days_changed)

        # ---------------- Heat-map hover annotation ----------------
        self.annot = self.ax.annotate(
            "", xy=(0, 0), xytext=(20, 20), textcoords="offset points",
            bbox=dict(boxstyle="round", fc="w"),
            arrowprops=dict(arrowstyle="->"))
        self.annot.set_visible(False)
        self.annot.set_zorder(10)  # ensures annotation is above heatmap
        self.heatmap_cid = None

        # Initial x/y labels
        self.x_labels = ['1a','2a','3a','4a','5a','6a','7a','8a','9a','10a','11a','12p',
                         '1p','2p','3p','4p','5p','6p','7p','8p','9p','10p','11p','12a']
        self.y_labels = ["Mo","Tu","We","Th","Fr","Sa","Su"]

        self.plot_heatmap()  # show placeholder text until selection

    # ---------------- Combo-box handler ----------------
    def on_days_changed(self):
        text = self.comboBox.currentText()
        days = 7 if "7" in text else 14 if "14" in text else None
        self.plot_heatmap(days)
        self.plot_bar_chart(days)
        self.plot_drop_chart(days)

    # ---------------- Fig-1 style chart ----------------
    def fetch_battery_drops(self, days=None):
        query = ("SELECT timestamp, percent FROM battery_log "
                 "WHERE timestamp >= datetime('now', ?) ORDER BY timestamp;"
                 if days else
                 "SELECT timestamp, percent FROM battery_log ORDER BY timestamp;")
        params = (f'-{days} days',) if days else ()
        try:
            with sqlite3.connect(DB_PATH) as conn:
                df = pd.read_sql_query(query, conn, params=params)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df['percent_change'] = df['percent'].diff().fillna(0).abs()
            return df
        except Exception as e:
            print(f"Drop graph fetch failed: {e}")
            return pd.DataFrame()

    def plot_drop_chart(self, days=None):
        df = self.fetch_battery_drops(days)
        self.drop_ax.clear()

        if df.empty:
            self.drop_ax.text(0.5, 0.5, "No data available", ha="center", va="center")
            self.drop_canvas.draw()
            return

        bars = self.drop_ax.bar(df['timestamp'], df['percent_change'],
                                width=0.02, color="#1f77b4")
        self.drop_ax.set_ylabel("% change")
        self.drop_ax.set_title(
            f"Battery % change per reading (Last {days} days)" if days else
            "Battery % change per reading (All Data)")
        self.drop_ax.set_ylim(0, 100)
        self.drop_ax.grid(axis='y', linestyle='--', alpha=0.7)
        self.drop_ax.tick_params(axis='x', rotation=45)

        annot = self.drop_ax.annotate(
            "", xy=(0, 0), xytext=(0, 20), textcoords="offset points",
            ha="center", va="bottom",
            bbox=dict(boxstyle="round", fc="w"),
            arrowprops=dict(arrowstyle="->"))
        annot.set_visible(False)

        def update_annot(event):
            vis = annot.get_visible()
            if event.inaxes == self.drop_ax:
                for bar, (_, row) in zip(bars, df.iterrows()):
                    cont, _ = bar.contains(event)
                    if cont:
                        annot.xy = (bar.get_x() + bar.get_width() / 2, bar.get_height())
                        annot.set_text(
                            f"{row['timestamp']:%Y-%m-%d %H:%M}\n"
                            f"Battery: {row['percent']}%\n"
                            f"Δ {row['percent_change']:.1f}%")
                        annot.set_visible(True)
                        self.drop_canvas.draw_idle()
                        return
            if vis:
                annot.set_visible(False)
                self.drop_canvas.draw_idle()

        self.drop_canvas.mpl_connect("motion_notify_event", update_annot)
        self.drop_canvas.figure.tight_layout()
        self.drop_canvas.draw()

    # ---------------- Range-distribution bar chart ----------------
    def fetch_data_for_bar_chart(self, days=None):
        query = ("SELECT timestamp, percent FROM battery_log "
                 "WHERE timestamp >= datetime('now', ?) ORDER BY timestamp;"
                 if days else
                 "SELECT timestamp, percent FROM battery_log ORDER BY timestamp;")
        params = (f'-{days} days',) if days else ()
        try:
            with sqlite3.connect(DB_PATH) as conn:
                df = pd.read_sql_query(query, conn, params=params)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            return df
        except Exception as e:
            print(f"Failed to fetch data for bar chart: {e}")
            return pd.DataFrame()

    def process_data_for_bar_chart(self, df):
        if df.empty or len(df) < 2:
            return [0, 0, 0, 0]
        df = df.sort_values('timestamp')
        df['percent_change'] = df['percent'].diff().abs()
        counts = [0, 0, 0, 0]
        for val in df['percent_change'].dropna():
            if 5 < val <= 10:
                counts[0] += 1
            elif 20 < val <= 50:
                counts[1] += 1
            elif 70 < val <= 80:
                counts[2] += 1
            elif 90 < val <= 100:
                counts[3] += 1
        return counts

    def plot_bar_chart(self, days=None):
        df = self.fetch_data_for_bar_chart(days)
        counts = self.process_data_for_bar_chart(df)
        total = sum(counts) if sum(counts) else 1

        self.bar_ax.clear()
        labels = [
            '> 5% and <= 10%',
            '> 20% and <= 50%',
            '> 70% and <= 80%',
            '> 90% and <= 100%',
        ]
        colors = ['#c7e9c0', '#41ab5d', '#006d2c', '#e3004c']

        bars = self.bar_ax.bar(labels, counts, color=colors)
        self.bar_ax.set_ylabel('Count')
        self.bar_ax.set_title(
            f'Battery maintained - Range Distribution (Last {days} days)'
            if days else 'Battery maintained - Range Distribution'
        )
        self.bar_ax.grid(axis='y', linestyle='--', alpha=0.7)

        annot = self.bar_ax.annotate(
            "", xy=(0, 0), xytext=(0, 20), textcoords="offset points",
            ha="center", va="bottom",
            bbox=dict(boxstyle="round", fc="w"),
            arrowprops=dict(arrowstyle="->"),
        )
        annot.set_visible(False)

        def update_annot(event):
            vis = annot.get_visible()
            if event.inaxes == self.bar_ax:
                for bar, label, count in zip(bars, labels, counts):
                    contains, _ = bar.contains(event)
                    if contains:
                        percent = (count / total) * 100
                        annot.xy = (bar.get_x() + bar.get_width() / 2, bar.get_height())
                        annot.set_text(f"{percent:.2f}% of the times, your battery is {label}")
                        annot.set_visible(True)
                        self.bar_canvas.draw_idle()
                        return
            if vis:
                annot.set_visible(False)
                self.bar_canvas.draw_idle()

        self.bar_canvas.mpl_connect("motion_notify_event", update_annot)
        self.bar_canvas.draw()

    # ---------------- Heat-map with persistent hover ----------------
    def fetch_battery_usage(self, days=None):
        query = ("SELECT timestamp, percent FROM battery_log "
                 "WHERE timestamp >= datetime('now', ?) ORDER BY timestamp;"
                 if days else
                 "SELECT timestamp, percent FROM battery_log ORDER BY timestamp;")
        params = (f'-{days} days',) if days else ()
        try:
            with sqlite3.connect(DB_PATH) as conn:
                df = pd.read_sql_query(query, conn, params=params)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            return df
        except Exception as e:
            print(f"Failed to fetch battery usage data: {e}")
            return pd.DataFrame()

    def process_data_for_heatmap(self, df):
        if df.empty:
            return np.full((7, 24), np.nan)
        df['dayofweek'] = df['timestamp'].dt.dayofweek
        df['hour'] = df['timestamp'].dt.hour
        heatmap_data = df.groupby(['dayofweek', 'hour'])['percent'].mean().unstack()
        heatmap_data = heatmap_data.reindex(index=range(7), columns=range(24))
        return heatmap_data.values

    def plot_heatmap(self, days=None):
        if days is None:
            self.ax.clear()
            self.ax.text(0.5, 0.5, "Please select a time period from the dropdown.",
                        ha='center', va='center', fontsize=12)
            self.canvas.draw()
            return

        df = self.fetch_battery_usage(days)
        heatmap_matrix = self.process_data_for_heatmap(df)

        self.ax.clear()
        cmap = plt.cm.Blues
        bounds = [0, 2, 4, 5, 7, 18, 38, 58, 78, 100]
        norm = mcolors.BoundaryNorm(boundaries=bounds, ncolors=cmap.N, clip=True)

        # Display heatmap
        im = self.ax.imshow(heatmap_matrix, cmap=cmap, norm=norm, origin='upper', aspect='auto')

        # Axis labels
        self.ax.set_xticks(np.arange(24))
        self.ax.set_xticklabels(self.x_labels, fontsize=8)
        self.ax.set_yticks(np.arange(7))
        self.ax.set_yticklabels(self.y_labels, fontsize=9)
        self.ax.set_title(f"Average battery maintained per hour (Last {days} days)", fontsize=12, fontweight="bold")

        # Colorbar
        if hasattr(self, 'cbar') and self.cbar:
            try: self.cbar.remove()
            except: pass
        self.cbar = self.canvas.figure.colorbar(im, ax=self.ax, boundaries=bounds, ticks=bounds)
        self.cbar.set_label("Average %", fontsize=10)

        # Hover annotation function
        def update_annot(event):
            if event.inaxes == self.ax and event.xdata is not None and event.ydata is not None:
                x = int(event.xdata)
                y = int(event.ydata)
                if 0 <= x < heatmap_matrix.shape[1] and 0 <= y < heatmap_matrix.shape[0]:
                    val = heatmap_matrix[y, x]
                    if not np.isnan(val):
                        self.annot.xy = (x, y)
                        self.annot.set_text(f"{self.y_labels[y]}, {self.x_labels[x]}: {val:.2f}%")
                        self.annot.set_visible(True)
                        self.canvas.draw_idle()
                        return
            if self.annot.get_visible():
                self.annot.set_visible(False)
                self.canvas.draw_idle()

        # Disconnect previous hover to avoid multiple triggers
        if self.heatmap_cid:
            self.canvas.mpl_disconnect(self.heatmap_cid)
        self.heatmap_cid = self.canvas.mpl_connect("motion_notify_event", update_annot)

        self.canvas.draw()

