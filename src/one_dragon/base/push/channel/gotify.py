import json
from typing import Any

import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class Gotify(PushChannel):

    def __init__(self):
        config_schema = [
            PushChannelConfigField(
                var_suffix="URL",
                title=gt(Lng.UI_K_4E291E8326),
                icon="SEND",
                field_type=FieldTypeEnum.TEXT,
                placeholder="https://push.example.de:8080",
                required=True
            ),
            PushChannelConfigField(
                var_suffix="TOKEN",
                title="App Token",
                icon="VPN",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Gotify App Token'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="PRIORITY",
                title=gt(Lng.UI_K_A4C8147EDE),
                icon="CLOUD",
                field_type=FieldTypeEnum.COMBO,
                options=["", "0", "1", "2", "3", "4", "5"],
                default="5"
            )
        ]

        PushChannel.__init__(
            self,
            channel_id='GOTIFY',
            channel_name='GOTIFY',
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
        Push message to Gotify

        Args:
            config: Configuration dictionary, containing URL, TOKEN, PRIORITY
            title: Message title
            content: Message content
            image: Image data (Gotify does not support image push)
            proxy_url: Proxy URL

        Returns:
            tuple[bool, str]: Whether successful, error message
        """
        try:
            url = config.get('URL', '')
            token = config.get('TOKEN', '')
            priority = config.get('PRIORITY', '5')

            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            # Gotify ，
            if image is not None:
                log.info(*log_nt('Gotify does not support image push yet, only sending text message'))

            # See code.
            data = {
                "title": title,
                "message": content,
                "priority": int(priority) if priority.isdigit() else 5
            }

            # URL
            full_url = f"{url}/message?token={token}"

            try:
                response = requests.post(full_url, data=data, timeout=15)
                response.raise_for_status()
                result = response.json()

                if result.get("id"):
                    log.info(*log_nt('Gotify push succeeded!'))
                    return True, "推送成功"
                else:
                    error_msg = f"gotify 推送失败！"
                    log.error(error_msg)
                    return False, error_msg

            except requests.RequestException as e:
                error_msg = f"gotify 请求异常: {str(e)}"
                log.error(error_msg)
                return False, error_msg
            except Exception as e:
                error_msg = f"gotify 推送异常: {str(e)}"
                log.error(error_msg)
                return False, error_msg

        except Exception as e:
            return False, f"gotify 推送系统异常: {str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate Gotify configuration

        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Whether validation passed, error message
        """
        url = config.get('URL', '')
        token = config.get('TOKEN', '')

        if len(url) == 0:
            return False, "Gotify 地址不能为空"

        if len(token) == 0:
            return False, "App Token 不能为空"

        return True, "配置验证通过"
