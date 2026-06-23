import re
import subprocess
import sys
from pathlib import Path

from one_dragon.utils import os_utils

ANSI_ESCAPE_PATTERN = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')


def start_one_dragon(restart: bool) -> None:
    """
    :param restart: 
    :return:
    """
    if getattr(sys, 'frozen', False):
        launcher_path = Path(sys.executable)
    else:
        launcher_path = Path(os_utils.get_work_dir()) / 'OneDragon-Launcher.exe'
    subprocess.Popen(f'cmd /c "start "" "{launcher_path}""', shell=True)
    if restart:
        sys.exit(0)


def get_exe_version(exe_path: str) -> str:
    """
    Get version number of specified exe (via --version argument)
    Args:
        exe_path: exe file path
    Returns:
        str: version number, empty string on failure
    """
    try:
        result = subprocess.run(
            f'"{exe_path}" --version',
            capture_output=True, text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        version_output = ANSI_ESCAPE_PATTERN.sub('', result.stdout).strip()
        return version_output.rsplit(maxsplit=1)[-1] if version_output else ""
    except Exception:
        return ""


def get_launcher_version() -> str:
    """
    Returns:
        str:
    """
    if getattr(sys, 'frozen', False):
        launcher_path = Path(sys.executable)
    else:
        launcher_path = Path(os_utils.get_work_dir()) / 'OneDragon-Launcher.exe'
    return get_exe_version(str(launcher_path))


if __name__ == '__main__':
    print(get_launcher_version())
