from one_dragon.utils.i18_utils import gt
"""
Synology Chat 推送渠道

提供通过 Synology Chat 服务发送消息的功能。
"""

import json

import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log


class SynologyChat(PushChannel):
    """Synology Chat"""

    def __init__(self) -> None:
        """Synology Chat"""
        config_schema = [
            PushChannelConfigField(
                var_suffix="URL",
                title="URL",
                icon="SEND",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter Synology Chat URL'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="TOKEN",
                title="Token",
                icon="VPN",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter Synology Chat token'),
                required=True
            )
        ]

        PushChannel.__init__(
            self,
            channel_id='SYNOLOGY_CHAT',
            channel_name='Synology Chat',
            config_schema=config_schema
        )

    def push(
        self,
        config: dict[str, str],
        title: str,
        content: str,
        image: MatLike | None = None,
        proxy_url: str | None = None,
    ) -> tuple[bool, str]:
        """
        Push message to Synology Chat

        Args:
            config: Configuration dictionary containing URL, TOKEN
            title: Message title
            content: Message content
            image: Image data (not supported yet)
            proxy_url: Proxy address

        Returns:
            tuple[bool, str]: Success status, error message
        """
        try:
            url = config.get('URL', '')
            token = config.get('TOKEN', '')

            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            # URL
            full_url = url + token

            # See code.
            message_text = f"{title}\n{content}"
            payload_data = {"text": message_text}
            data = "payload=" + json.dumps(payload_data)

            # See code.
            response = requests.post(full_url, data=data, timeout=15)

            # See code.
            if response.status_code == 200:
                return True, "推送成功"
            else:
                return False, f"推送失败，状态码：{response.status_code}"

        except Exception as e:
            log.error(*log_nt('Synology Chat push error'), exc_info=True)
            return False, f"Synology Chat 推送异常: {str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate Synology Chat configuration

        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Validation passed, error message
        """
        url = config.get('URL', '')
        token = config.get('TOKEN', '')

        if len(url) == 0:
            return False, "URL 不能为空"

        if len(token) == 0:
            return False, "Token 不能为空"

        return True, "配置验证通过"
