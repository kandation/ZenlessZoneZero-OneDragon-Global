from __future__ import annotations

import atexit
import contextlib
import ctypes
import datetime
import os
import signal
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path
from typing import TYPE_CHECKING

from colorama import Fore, Style, init
from one_dragon.utils.i18_utils import gt

if TYPE_CHECKING:
    from one_dragon.base.operation.one_dragon_env_context import OneDragonEnvContext

# colorama
init(autoreset=True)

def print_message(message, level="INFO"):
    # ，
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S,%f")[:-3]
    colors = {"INFO": Fore.CYAN, "ERROR": Fore.YELLOW + Style.BRIGHT, "PASS": Fore.GREEN}
    color = colors.get(level, Fore.WHITE)
    print(f"{timestamp} | {color}{level}{Style.RESET_ALL} | {message}")

def verify_working_directory():
    # See code.
    if getattr(sys, 'frozen', False):
        cwd = os.path.dirname(sys.executable)

    # ，
    if not cwd:
        cwd = os.getcwd()

    os.chdir(cwd)
    print_message(f"当前工作目录：{cwd}", "INFO")

    # See code.
    if any('\u4e00' <= char <= '\u9fff' for char in cwd):
        print_message(gt('Path contains Chinese characters'), "ERROR")
        sys.exit(1)
    if ' ' in cwd:
        print_message(gt('Spaces present in path'), "ERROR")
        sys.exit(1)
    print_message(gt('Directory Verification Passed'), "PASS")

    return cwd

def configure_environment(ctx: OneDragonEnvContext, cwd):
    uv_path = ctx.env_config.uv_path
    if not uv_path or not os.path.exists(uv_path):
        print_message(gt('Failed to get UV path, please run the installer.'), "ERROR")
        sys.exit(1)

    # See code.
    print_message(gt('Start configuring environment variables...'), "INFO")
    os.environ.update({
        'PYTHONPATH': os.path.join(cwd, "src"),
        'UV_DEFAULT_INDEX': ctx.env_config.pip_source,
    })

    for var in ['PYTHONPATH', 'UV_DEFAULT_INDEX']:
        if not os.environ.get(var):
            print_message(f"{var} 未设置", "ERROR")
            sys.exit(1)

    print_message(f"PYTHONPATH：{os.environ['PYTHONPATH']}", "PASS")
    print_message(f"UV_DEFAULT_INDEX：{os.environ['UV_DEFAULT_INDEX']}", "PASS")

def execute_python_script(
        ctx: OneDragonEnvContext,
        app_path: list[str],
        no_windows: bool,
        args: list[str] | None = None,
        piped: bool = False,
) -> None:
    uv_path = ctx.env_config.uv_path
    app_module_parts = app_path.copy()
    module_name = app_module_parts[-1]
    if module_name.endswith('.py'):
        module_name = module_name[:-3]
    app_module_parts[-1] = module_name
    app_module = '.'.join(app_module_parts)

    app_module_path = Path(os.environ.get('PYTHONPATH', '')).joinpath(*app_module_parts)
    app_file_path = app_module_path.with_suffix('.py')
    if not app_file_path.is_file():
        print_message(f"PYTHONPATH 设置错误，无法找到 {app_file_path}", "ERROR")
        sys.exit(1)

    # uv run
    run_args = ['run', '--frozen', '-m', app_module]
    if args:
        run_args.extend(args)
        print_message(f"传递参数：{' '.join(args)}", "INFO")

    # PowerShell
    def escape_powershell_arg(arg):
        # PowerShell
        return arg.replace("'", "''").replace('"', '""')

    escaped_args = [escape_powershell_arg(arg) for arg in run_args]
    arg_list = ', '.join(f"'{arg}'" for arg in escaped_args)

    if piped and os.name == 'nt':

        # Job
        # ， `taskkill /f /im OneDragon-Launcher.exe` Python.exe
        # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE， OneDragon-Launcher.exe killJob
        # （jobobject， JOB_OBJECT_LIMIT_BREAKAWAY_OK， creationflags=subprocess.CREATE_BREAKAWAY_FROM_JOB）
        # https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects
        # https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_limit_information
        kernel32 = ctypes.windll.kernel32
        JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
        JOB_OBJECT_LIMIT_BREAKAWAY_OK = 0x00000800
        JobObjectExtendedLimitInformation = 9

        class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_longlong),
                ("PerJobUserTimeLimit", ctypes.c_longlong),
                ("LimitFlags", wintypes.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", wintypes.DWORD),
                ("SchedulingClass", wintypes.DWORD),
            ]

        class IO_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("ReadOperationCount", ctypes.c_ulonglong),
                ("WriteOperationCount", ctypes.c_ulonglong),
                ("OtherOperationCount", ctypes.c_ulonglong),
                ("ReadTransferCount", ctypes.c_ulonglong),
                ("WriteTransferCount", ctypes.c_ulonglong),
                ("OtherTransferCount", ctypes.c_ulonglong),
            ]

        class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
                ("IoInfo", IO_COUNTERS),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        job_handle = kernel32.CreateJobObjectW(None, None)
        if not job_handle:
            raise OSError("CreateJobObjectW failed")
        job_info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        job_info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | JOB_OBJECT_LIMIT_BREAKAWAY_OK
        if not kernel32.SetInformationJobObject(
            job_handle,
            JobObjectExtendedLimitInformation,
            ctypes.byref(job_info),
            ctypes.sizeof(job_info),
        ):
            kernel32.CloseHandle(job_handle)
            raise OSError("SetInformationJobObject failed")
        # See code.
        # stdout, stderr  None

        process = subprocess.Popen(
            [uv_path] + run_args,
            stdout=None,
            stderr=None,
            stdin=None,
            creationflags=subprocess.CREATE_NO_WINDOW if no_windows else 0,
            text=True,
            encoding='utf-8'
        )

        # Job
        if not kernel32.AssignProcessToJobObject(job_handle, process._handle):
            try:
                process.terminate()
            finally:
                kernel32.CloseHandle(job_handle)
            raise OSError("AssignProcessToJobObject failed")

        # ，，Job
        def _cleanup():
            with contextlib.suppress(Exception):
                kernel32.CloseHandle(job_handle)
        atexit.register(_cleanup)

        # ，CTRL+C，python， `process.wait()` ,
        # See code.
        def _on_signal(signum, frame):
            try:
                process.send_signal(signal.CTRL_BREAK_EVENT)
            except Exception:
                process.terminate()
        signal.signal(signal.SIGINT, _on_signal)
        with contextlib.suppress(Exception):
            signal.signal(signal.SIGTERM, _on_signal)

        # See code.
        exit_code = 0
        try:
            exit_code = process.wait()
        finally:
            ctypes.windll.kernel32.CloseHandle(job_handle)
        # 0，
        if exit_code != 0:
            sys.exit(exit_code)
    else:
        # PowerShell
        powershell_command = [
            "Start-Process",
            f"'{escape_powershell_arg(uv_path)}'",
            "-ArgumentList",
            f"@({arg_list})",
            "-NoNewWindow",
            "-PassThru"
        ]
        full_command = " ".join(powershell_command)
        # subprocess.Popen  PowerShell
        subprocess.Popen(
            ["powershell", "-Command", full_command],
            creationflags=subprocess.CREATE_NO_WINDOW if no_windows else 0
        )
        print_message(gt('One-click task is starting, about 3+ seconds...'), "INFO")

def fetch_latest_code(ctx: OneDragonEnvContext) -> None:
    """
    Fetch the latest code.
    """
    if not ctx.env_config.auto_update_code:
        print_message(gt('Auto code update not enabled, skipping'), "INFO")
        return
    print_message(gt('Start fetching latest code...'), "INFO")
    success, msg = ctx.git_service.fetch_latest_code()
    if success:
        print_message(gt('Latest code fetched successfully'), "PASS")
    else:
        print_message(f'代码更新失败 {msg}', "ERROR")

def run_python(app_path, no_windows: bool = True, args: list | None = None, piped: bool = False):
    # See code.
    try:
        cwd = verify_working_directory()
        from one_dragon.base.operation.one_dragon_env_context import OneDragonEnvContext
        ctx = OneDragonEnvContext()
        configure_environment(ctx, cwd)
        fetch_latest_code(ctx)
        execute_python_script(ctx, app_path, no_windows, args, piped)
    except SystemExit as e:
        print_message(f"程序已退出，状态码：{e.code}", "ERROR")
    except Exception as e:
        print_message(f"出现未处理的异常：{e}", "ERROR")
    finally:
        time.sleep(3)
