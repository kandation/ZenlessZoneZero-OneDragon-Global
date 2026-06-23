import base64
from abc import ABC, abstractmethod
from io import BytesIO

import cv2
from cv2.typing import MatLike

from one_dragon.base.operation.notify_pool import NotifyPoolItem
from one_dragon.base.push.push_channel_config import PushChannelConfigField


class PushChannel(ABC):

    def __init__(
        self,
        channel_id: str,
        channel_name: str,
        config_schema: list[PushChannelConfigField]
    ):
        self.channel_id: str = channel_id
        self._channel_name_msgid: str = channel_name
        self.config_schema: list[PushChannelConfigField] = config_schema

    @property
    def channel_name(self) -> str:
        """Localized display name for the push channel."""
        from one_dragon.utils.i18_utils import gt

        return gt(self._channel_name_msgid)

    @abstractmethod
    def push(
        self,
        config: dict[str, str],
        title: str,
        content: str,
        image: MatLike | None = None,
        proxy_url: str | None = None,
    ) -> tuple[bool, str]:
        """
        Push message

Args:
    config: configuration
    title: title
    content: content
    image: image
    proxy_url: proxy address (authentication not supported yet)

Returns:
    tuple[bool, str]: success status, error message
        """
        pass

    def push_merged(
        self,
        config: dict[str, str],
        title: str,
        items: list[NotifyPoolItem],
        proxy_url: str | None = None,
    ) -> tuple[bool, str]:
        """
        Push merged message. Default implementation: concatenates all texts using separator, uses the last image. Subclasses can override this method to implement specific merged message formats (e.g., OneBot merged forwarding).

Args:
    config: configuration
    title: title
    items: message list
    proxy_url: proxy address

Returns:
    tuple[bool, str]: success status, error message
        """
        texts = []
        last_image = None
        for item in items:
            texts.append(item.content)
            if item.image is not None:
                last_image = item.image
        combined = '\n---\n'.join(texts)
        return self.push(config, title, combined, last_image, proxy_url)

    @abstractmethod
    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate config

Args:
    config: configuration

Returns:
    tuple[bool, str]: validation success, error message
        """
        pass

    def image_to_bytes(self, image: MatLike, max_bytes: int | None = None) -> BytesIO | None:
        """
        Args:
            image:  RGB
            max_bytes:  

        Returns:
            BytesIO:  jpeg
        """
        bgr_image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
        retval, buffer = cv2.imencode('.jpg', bgr_image)

        if retval:
            image_bytes = BytesIO(buffer.tobytes())
            if max_bytes is not None:
                img_bytes = image_bytes.getvalue()
                orig_size = len(img_bytes)
                if orig_size > max_bytes:
                    return self._compress_image_bytes(bgr_image, max_bytes)

            return image_bytes
        else:
            return None

    def _compress_image_bytes(self, bgr_image: MatLike, max_bytes: int) -> BytesIO | None:
        """
        JPG,, 2MB 

        Args:
            bgr_image: 
            max_bytes: 

        Returns:
            BytesIO:  jpeg
        """

        import cv2
        best: BytesIO | None = None

        # ， 2MB
        lo, hi = 30, 90
        while lo <= hi:
            q = (lo + hi) // 2
            params = [
                int(cv2.IMWRITE_JPEG_QUALITY), int(q),
                int(cv2.IMWRITE_JPEG_OPTIMIZE), 1,
                int(cv2.IMWRITE_JPEG_PROGRESSIVE), 1,
            ]
            ok, enc = cv2.imencode('.jpg', bgr_image, params)
            if not ok:
                break
            size = enc.nbytes
            if size <= max_bytes:
                best = BytesIO(enc.tobytes())
                lo = q + 1  # See code.
            else:
                hi = q - 1  # See code.

        return best

    def image_to_base64(self, image: MatLike, max_bytes: int | None = None) -> str | None:
        """
        base64 

        Args:
            image: 
            max_bytes:  

        Returns:
            str:  base64
        """
        image_bytes = self.image_to_bytes(image, max_bytes=max_bytes)
        if image_bytes is None:
            return None
        image_bytes.seek(0)
        return base64.b64encode(image_bytes.getvalue()).decode('utf-8')

    def get_proxy(self, proxy_url: str) -> dict | None:
        """
        Args:
            proxy_url: 

        Returns:
            dict | None:
        """
        if proxy_url is not None and proxy_url != "":
            return {"http": proxy_url, "https": proxy_url}
        else:
            return None
