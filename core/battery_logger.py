import psutil,sqlite3,os,logging,sys
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

def get_app_dir():
    """Always use a fixed folder inside user's AppData"""
    base = Path(os.getenv("LOCALAPPDATA", Path.home()))
    app_dir = base / "Battery_Analytics"
    app_dir.mkdir(parents=True, exist_ok=True)
    return app_dir


APP_DIR = get_app_dir()
DB_PATH = APP_DIR / "battery_logs.sqlite"
LOG_PATH = APP_DIR / "log.txt"

# DB_PATH = r"D:\Battery_Alarm_Analytics\core\battery_logs.sqlite"
# LOG_PATH = r"D:\Battery_Alarm_Analytics\core\log.txt"

# --- Setup Rotating Logs ---
logger = logging.getLogger("battery_logger")
logger.setLevel(logging.INFO)
handler = TimedRotatingFileHandler(
    LOG_PATH, when="midnight", interval=1, backupCount=14, encoding="utf-8"
)
# handler = TimedRotatingFileHandler(
#     LOG_PATH, when="S", interval=10, backupCount=3, encoding="utf-8"
# )

handler.setFormatter(logging.Formatter("%(asctime)s - %(message)s"))
logger.addHandler(handler)

def log_message(msg: str):
    logger.info(msg)

def init_db():
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
        CREATE TABLE IF NOT EXISTS battery_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            percent INTEGER NOT NULL,
            is_plugged INTEGER NOT NULL
        )
        """)
        conn.commit()
        conn.close()
        log_message("DB initialized successfully")
    except Exception as e:
        log_message(f"DB init error: {e}")

def log_battery():
    try:
        battery = psutil.sensors_battery()
        if battery is None:
            log_message("No battery detected on this system")
            return

        percent = battery.percent
        is_plugged = int(battery.power_plugged)

        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            INSERT INTO battery_log (timestamp, percent, is_plugged)
            VALUES (datetime('now','localtime'), ?, ?)
        """, (percent,is_plugged))
        conn.commit()
        conn.close()

        log_message(f"Battery logged: {percent}% | Plugged: {is_plugged}")
    except Exception as e:
        log_message(f"Log error: {e}")

def purge_old_records(days: int = 14):
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("DELETE FROM battery_log WHERE timestamp < datetime('now', ?)", (f'-{days} days',))
        conn.commit()
        conn.close()
        log_message(f"Purged records older than {days} days")
    except Exception as e:
        log_message(f"Purge error: {e}")

if __name__ == "__main__":
    init_db()
    log_battery()
    purge_old_records(14)  # Keep only 14 days in DB
