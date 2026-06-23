"""
PushDeer push channel

Provides functionality to send messages via PushDeer service, supports custom service URL.
"""

import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class PushDeer(PushChannel):
    """PushDeer"""

    def __init__(self) -> None:
        """PushDeer"""
        config_schema = [
            PushChannelConfigField(
                var_suffix="KEY",
                title=gt(Lng.UI_K_FCA9203C3A),
                icon="MESSAGE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter PushDeer key'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="URL",
                title=gt(Lng.UI_K_F31CD83842),
                icon="SEND",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter PushDeer push URL'),
                required=False
            )
        ]

        PushChannel.__init__(
            self,
            channel_id='DEER',
            channel_name='PushDeer',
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
        Push message to PushDeer

        Args:
            config: Configuration dictionary, contains KEY, URL
            title: Message title
            content: Message content
            image: Image data (not supported yet)
            proxy_url: Proxy URL

        Returns:
            tuple[bool, str]: Success status and error message
        """
        try:
            push_key = config.get('KEY', '')
            custom_url = config.get('URL', '')

            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            # See code.
            data = {
                "text": title,
                "desp": content,
                "type": "markdown",
                "pushkey": push_key,
            }

            # URL
            url = custom_url if custom_url else "https://api2.pushdeer.com/message/push"

            # See code.
            response = requests.post(url, data=data, timeout=15)
            response.raise_for_status()
            response_json = response.json()

            # See code.
            content_result = response_json.get("content", {}).get("result", [])
            if len(content_result) > 0:
                return True, "推送成功"
            else:
                return False, f"推送失败：{response_json}"

        except Exception as e:
            log.error(*log_nt('PushDeer push error'), exc_info=True)
            return False, f"PushDeer 推送异常: {str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate PushDeer configuration

        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Validation status and error message
        """
        push_key = config.get('KEY', '')

        if len(push_key) == 0:
            return False, "推送 Key 不能为空"

        return True, "配置验证通过"
