"""
iGot Push Channel

Provides functions to send messages via iGot service.
"""

import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class IGot(PushChannel):
    """iGot push channel implementation class"""

    def __init__(self) -> None:
        """Initialize iGot push channel configuration"""
        config_schema = [
            PushChannelConfigField(
                var_suffix="PUSH_KEY",
                title=gt(Lng.UI_K_FCA9203C3A),
                icon="VPN",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter iGot push key'),
                required=True
            )
        ]

        PushChannel.__init__(
            self,
            channel_id='IGOT',
            channel_name='iGot',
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
        Push message to iGot

        Args:
            config: Configuration dictionary, contains PUSH_KEY
            title: Message title
            content: Message content
            image: Image data (not supported yet)
            proxy_url: Proxy URL

        Returns:
            tuple[bool, str]: Success status and error message
        """
        try:
            push_key = config.get('PUSH_KEY', '')

            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            # URL
            url = f'https://push.hellyw.com/{push_key}'
            data = {"title": title, "content": content}
            headers = {"Content-Type": "application/x-www-form-urlencoded"}

            # See code.
            response = requests.post(url, data=data, headers=headers, timeout=15)
            response.raise_for_status()
            response_json = response.json()

            # See code.
            if response_json.get("ret") == 0:
                return True, "推送成功"
            else:
                error_msg = response_json.get("errMsg", "未知错误")
                return False, f"推送失败：{error_msg}"

        except Exception as e:
            log.error(*log_nt('iGot push exception'), exc_info=True)
            return False, f"iGot 推送异常: {str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate iGot configuration

        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Validation status and error message
        """
        push_key = config.get('PUSH_KEY', '')

        if len(push_key) == 0:
            return False, "推送 Key 不能为空"

        return True, "配置验证通过"
