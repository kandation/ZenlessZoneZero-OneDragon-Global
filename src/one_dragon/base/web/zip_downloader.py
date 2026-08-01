import os
from collections.abc import Callable

from one_dragon.base.web.common_downloader import (
    CommonDownloader,
    CommonDownloaderParam,
)
from one_dragon.utils import file_utils
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log


class ZipDownloader(CommonDownloader):

    def __init__(
            self,
            param: CommonDownloaderParam,
            ) -> None:
        """
        Zip 3   

        Args:
            param (CommonDownloaderParam):
        """
        CommonDownloader.__init__(
            self,
            param=param,
        )

    def download(
            self,
            download_by_github: bool = True,
            download_by_gitee: bool = False,
            download_by_mirror_chan: bool = False,
            proxy_url: str | None = None,
            ghproxy_url: str | None = None,
            skip_if_existed: bool = True,
            progress_signal: dict[str, str | None] | None = None,
            progress_callback: Callable[[float, str], None] | None = None
            ) -> bool:
        for i in range(2):
            download_result = CommonDownloader.download(
                self,
                download_by_github=download_by_github,
                download_by_gitee=download_by_gitee,
                download_by_mirror_chan=download_by_mirror_chan,
                proxy_url=proxy_url,
                ghproxy_url=ghproxy_url,
                skip_if_existed=skip_if_existed if i == 0 else False,  # 2
                progress_signal=progress_signal,
                progress_callback=progress_callback,
            )

            if not download_result:
                return download_result

            unzip_result = self.unzip()
            if unzip_result:
                break
            else:  # See code.
                log.warning(*log_nt('Suspected archive corruption, re-downloading'))
                continue

        # See code.
        return self.is_file_existed()

    def unzip(self) -> bool:
        """
        Unzip the target archive.
        """
        # See code.
        exists = CommonDownloader.is_file_existed(self)
        if exists:
            return True

        zip_file_path = os.path.join(self.param.save_file_path, self.param.save_file_name)
        if not os.path.exists(zip_file_path):
            return False

        # ，save_file_path
        unzip_dir = self.param.unzip_dir_path or self.param.save_file_path
        os.makedirs(unzip_dir, exist_ok=True)
        file_utils.unzip_file(zip_file_path=zip_file_path, unzip_dir_path=unzip_dir)
        log.info(*log_pt('Extracted %(p0)s to %(p1)s', zip_file_path, unzip_dir))

        # See code.
        return CommonDownloader.is_file_existed(self)

    def is_file_existed(self) -> bool:
        """
        Check if the file exists.
        Additionally, check if the archive already exists.
        """
        exists = CommonDownloader.is_file_existed(self)
        if exists:
            return True

        zip_file_path = os.path.join(self.param.save_file_path, self.param.save_file_name)
        return os.path.exists(zip_file_path)
