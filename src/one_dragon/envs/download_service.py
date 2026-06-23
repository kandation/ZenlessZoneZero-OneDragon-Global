import shutil
from pathlib import Path
from typing import Optional, Callable

from one_dragon.envs.env_config import EnvConfig
from one_dragon.envs.project_config import ProjectConfig
from one_dragon.utils import http_utils, file_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng


class DownloadService:
    """Download service, unified handling of various file downloads"""

    def __init__(self, project_config: ProjectConfig, env_config: EnvConfig):
        self.project_config: ProjectConfig = project_config
        self.env_config: EnvConfig = env_config

    def download_env_file(self, file_name: str, save_file_path: str,
                          progress_callback: Optional[Callable[[float, str], None]] = None) -> bool:
        """
        Download environment file
        :param file_name: file name to download
        :param save_file_path: save path including file name
        :param progress_callback: callback for download progress, notifies caller when progress changes
        :return: whether download was successful
        """
        download_url = f'{self.env_config.env_source}/{self.project_config.project_name}/{file_name}'
        return self.download_file_from_url(download_url, save_file_path, progress_callback)

    def download_file_from_url(self, download_url: str, save_file_path: str,
                               progress_callback: Optional[Callable[[float, str], None]] = None) -> bool:
        """
        Download file from specified URL
        :param download_url: download URL
        :param save_file_path: save path including file name
        :param progress_callback: callback for download progress, notifies caller when progress changes
        :return: whether download was successful
        """
        proxy = None
        if 'github.com' in download_url:
            if self.env_config.is_gh_proxy:
                download_url = f'{self.env_config.gh_proxy_url}/{download_url}'
            elif self.env_config.is_personal_proxy:
                proxy = self.env_config.personal_proxy

        return http_utils.download_file(download_url, save_file_path, proxy, None, progress_callback)

    def download_and_extract_env_file(self, file_name: str, temp_dir: str, extract_dir: str,
                                      progress_callback: Optional[Callable[[float, str], None]] = None,
                                      clean_temp: bool = True, retry_count: int = 2) -> bool:
        """
        Common method to download and extract environment file
        :param file_name: file name to download
        :param temp_dir: temporary download directory
        :param extract_dir: extraction target directory
        :param progress_callback: progress callback
        :param clean_temp: whether to clean temporary files, default True
        :param retry_count: number of retries, default 2
        :return: whether successful
        """
        # See code.
        temp_path = Path(temp_dir)
        temp_path.mkdir(parents=True, exist_ok=True)

        for attempt in range(retry_count):
            zip_file_path = temp_path / file_name

            # ，
            if not zip_file_path.exists():
                msg = f"{gt(Lng.UI_K_E4090EB70C)} {file_name}..."
                if progress_callback is not None:
                    progress_callback(-1, msg)
                log.info(msg)

                success = self.download_env_file(file_name, str(zip_file_path), progress_callback)
                if not success:
                    msg = gt(Lng.UI_K_790D108F2A)
                    log.error(msg)
                    return False

            msg = f"{gt(Lng.UI_K_B8894F6910)} {file_name}..."
            log.info(msg)
            if progress_callback is not None:
                progress_callback(-1, msg)

            # ，
            extract_path = Path(extract_dir)
            if extract_path.exists():
                shutil.rmtree(extract_path)

            # See code.
            success = file_utils.unzip_file(str(zip_file_path), str(extract_path))

            if success:
                msg = gt(Lng.UI_K_156A0DE022)
                log.info(msg)
                if progress_callback is not None:
                    progress_callback(1, msg)

                # See code.
                if clean_temp and zip_file_path.exists():
                    zip_file_path.unlink()
                return True
            else:
                # ，zip
                msg = gt(Lng.UI_K_FF9B680F56) if attempt < retry_count - 1 else gt(Lng.UI_K_04A80FCB04)
                log.warning(msg)
                if progress_callback is not None:
                    progress_callback(0, msg)

                # ，
                if zip_file_path.exists():
                    zip_file_path.unlink()

        # See code.
        return False
