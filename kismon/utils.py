import time
import os
import platform


def format_timestamp(timestamp):
    time_format = "%Y/%m/%d %H:%M:%S"
    return time.strftime(time_format, time.localtime(timestamp))


def get_version():
    return '1.0.3'


def get_config_dir():
    """
    Get platform-appropriate configuration directory.

    Returns:
        str: Path to config directory with trailing separator
    """
    system = platform.system()

    if system == 'Windows':
        # Use AppData/Local on Windows
        appdata = os.environ.get('LOCALAPPDATA')
        if appdata:
            base_dir = os.path.join(appdata, 'Kismon')
        else:
            # Fallback to home directory
            base_dir = os.path.join(os.path.expanduser("~"), '.kismon')
    elif system == 'Darwin':
        # Use Application Support on macOS
        base_dir = os.path.join(os.path.expanduser("~"), 'Library', 'Application Support', 'Kismon')
    else:
        # Linux, BSD, and others use ~/.kismon
        base_dir = os.path.join(os.path.expanduser("~"), '.kismon')

    return base_dir + os.sep
