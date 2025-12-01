import sys
import os

def resource_path(relative_path):
    """
    Get absolute path to a resource (UI, icon, sound, etc.),
    works for dev and PyInstaller exe.
    """
    if getattr(sys, "frozen", False):
        # Running as PyInstaller exe
        base_path = sys._MEIPASS
    else:
        # Running in normal Python
        # Go to project root (parent of core/)
        base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    return os.path.join(base_path, relative_path)
