import tempfile
import time
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path

from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng


def download_file(download_url: str, save_file_path: str,
                  proxy: str | None = None, progress_signal: dict[str, str | None] | None = None,
                  progress_callback: Callable[[float, str], None] | None = None) -> bool:
    """
    Download a file
    :param download_url: Download URL
    :param save_file_path: Save file path, including filename
    :param proxy: Proxy address to use
    :param progress_signal: Progress signal dict, cancels download when dict key 'signal' is 'cancel'
    :param progress_callback: Download progress callback, notifies caller when progress changes.
    :return: Whether download was successful
    """
    proxy_handler = (
        urllib.request.ProxyHandler({'http': proxy, 'https': proxy})
        if proxy is not None else urllib.request.ProxyHandler({})
    )
    opener = urllib.request.build_opener(proxy_handler)

    last_log_time = time.time()
    save_path = Path(save_file_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None

    def log_download_progress(downloaded_bytes: int, total_size: int) -> None:
        nonlocal last_log_time
        now = time.time()
        if now - last_log_time < 1:
            return
        last_log_time = now

        downloaded_mb = downloaded_bytes / 1024.0 / 1024.0
        if total_size > 0:
            total_size_mb = total_size / 1024.0 / 1024.0
            progress = downloaded_bytes / total_size
            msg = f"{gt(Lng.UI_K_E4090EB70C)} {downloaded_mb:.2f}/{total_size_mb:.2f} MB ({progress * 100:.2f}%)"
        else:
            progress = 0
            msg = f"{gt(Lng.UI_K_E4090EB70C)} {downloaded_mb:.2f} MB"

        log.info(msg)
        if progress_callback is not None:
            progress_callback(progress, msg)

    try:
        msg = f"{gt(Lng.UI_K_D7F0D336E0)} {download_url}"
        log.info(msg)
        if progress_callback is not None:
            progress_callback(0, msg)

        url = urllib.parse.urlparse(download_url)
        if url.scheme not in ('http', 'https'):
            raise ValueError(f"不支持的下载协议：{download_url}")

        request = urllib.request.Request(download_url)
        with opener.open(request, timeout=60) as response:
            total_size = int(response.headers.get('Content-Length', '0') or 0)
            downloaded_bytes = 0
            chunk_size = 1024 * 64

            with tempfile.NamedTemporaryFile('wb', dir=save_path.parent, delete=False) as file:
                temp_path = Path(file.name)
                while True:
                    if progress_signal is not None and progress_signal.get('signal') == 'cancel':
                        raise DownloadCancelledError("下载已取消")

                    chunk = response.read(chunk_size)
                    if not chunk:
                        break

                    file.write(chunk)
                    downloaded_bytes += len(chunk)
                    log_download_progress(downloaded_bytes, total_size)

            if total_size > 0 and downloaded_bytes != total_size:
                raise DownloadIncompleteError(
                    f"下载不完整：{downloaded_bytes}/{total_size} bytes"
                )

            temp_path.replace(save_path)
            temp_path = None

        msg = f"{gt(Lng.UI_K_FC227D289B)} {save_file_path}"
        log.info(msg)
        if progress_callback is not None:
            progress_callback(1, msg)
        return True
    except DownloadCancelledError:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
        msg = f"{gt(Lng.UI_K_4F9C16B32D)}"
        log.info(msg)
        if progress_callback is not None:
            progress_callback(0, msg)
        return False
    except Exception as e:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
        msg = f"{gt(Lng.UI_DOWNLOAD_FAILED)} {e}"
        if progress_callback is not None:
            progress_callback(0, msg)
        log.error(msg, exc_info=True)
        return False


class DownloadCancelledError(Exception):
    pass


class DownloadIncompleteError(Exception):
    pass
