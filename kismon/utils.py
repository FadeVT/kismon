import time
import os
import platform
import tempfile
import subprocess
import requests


def format_timestamp(timestamp):
    time_format = "%Y/%m/%d %H:%M:%S"
    return time.strftime(time_format, time.localtime(timestamp))


def get_version():
    return '1.0.3'


def check_for_updates():
    """Check GitHub for newer version.

    Returns:
        tuple: (has_update: bool, latest_version: str, release_url: str,
                installer_url: str or None, error: str or None)
    """
    try:
        response = requests.get(
            "https://api.github.com/repos/FadeVT/kismon/releases/latest",
            timeout=10
        )
        response.raise_for_status()
        data = response.json()

        latest = data['tag_name'].lstrip('vV')
        current = get_version()

        # Compare versions properly (handles 1.0.3 vs 1.0.10, etc.)
        def parse_version(v):
            return tuple(int(x) for x in v.split('.') if x.isdigit())

        has_update = parse_version(latest) > parse_version(current)
        release_url = data['html_url']

        # Find Windows installer asset (.exe file)
        installer_url = None
        for asset in data.get('assets', []):
            if asset['name'].endswith('.exe'):
                installer_url = asset['browser_download_url']
                break

        return (has_update, latest, release_url, installer_url, None)
    except requests.exceptions.RequestException as e:
        return (False, None, None, None, str(e))
    except (KeyError, ValueError) as e:
        return (False, None, None, None, f"Invalid response from GitHub: {e}")


def download_and_install_update(installer_url, progress_callback=None):
    """Download and run the installer.

    Args:
        installer_url: URL to the installer .exe file
        progress_callback: Optional callback(downloaded_bytes, total_bytes)

    Returns:
        tuple: (success: bool, error: str or None)
    """
    try:
        # Download to temp directory
        response = requests.get(installer_url, stream=True, timeout=60)
        response.raise_for_status()

        total_size = int(response.headers.get('content-length', 0))

        # Create temp file for installer
        temp_dir = tempfile.gettempdir()
        installer_path = os.path.join(temp_dir, 'kismon_update.exe')

        downloaded = 0
        with open(installer_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if progress_callback and total_size:
                        progress_callback(downloaded, total_size)

        # Launch installer and exit
        subprocess.Popen([installer_path], shell=True)
        return (True, None)

    except requests.exceptions.RequestException as e:
        return (False, f"Download failed: {e}")
    except OSError as e:
        return (False, f"Failed to save or run installer: {e}")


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
