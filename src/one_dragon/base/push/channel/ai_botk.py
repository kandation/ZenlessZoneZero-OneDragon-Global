import json

import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class AiBotK(PushChannel):
    """AiBotK push channel"""

    def __init__(self):
        """Initialize AiBotK push channel"""
        config_schema = [
            PushChannelConfigField(
                var_suffix="KEY",
                title="APIKEY",
                icon="MESSAGE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter personal center API key'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="TYPE",
                title=gt(Lng.UI_K_B02B8BFBDC),
                icon="PEOPLE",
                field_type=FieldTypeEnum.COMBO,
                options=["room", "contact"],
                default="contact",
                required=True
            ),
            PushChannelConfigField(
                var_suffix="NAME",
                title=gt(Lng.UI_K_0AE830FCEF),
                icon="CLOUD",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Send group name or friend nickname, must match type'),
                required=True
            )
        ]

        PushChannel.__init__(
            self,
            channel_id='AIBOTK',
            channel_name='智能微秘书',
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
        Push message to Smart WeChat Secretary

        Args:
            config: Configuration dictionary containing KEY, TYPE, and NAME
            title: Message title
            content: Message content
            image: Image data (Smart WeChat Secretary does not support image push yet)
            proxy_url: Proxy address

        Returns:
            tuple[bool, str]: Success status and error message
        """
        try:
            # See code.
            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            api_key = config.get('KEY', '')
            target_type = config.get('TYPE', 'contact')
            target_name = config.get('NAME', '')

            # API
            if target_type == "room":
                url = "https://api-bot.aibotk.com/openapi/v1/chat/room"
                data = {
                    "apiKey": api_key,
                    "roomName": target_name,
                    "message": {"type": 1, "content": f"{title}\n{content}"},
                }
            else:  # contact
                url = "https://api-bot.aibotk.com/openapi/v1/chat/contact"
                data = {
                    "apiKey": api_key,
                    "name": target_name,
                    "message": {"type": 1, "content": f"{title}\n{content}"},
                }

            # See code.
            headers = {"Content-Type": "application/json"}
            response = requests.post(url, data=json.dumps(data).encode("utf-8"), headers=headers, timeout=15)

            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 0:
                    return True, "推送成功"
                else:
                    return False, f"智能微秘书推送失败: {result.get('error', '未知错误')}"
            else:
                return False, f"HTTP请求失败，状态码: {response.status_code}"

        except requests.RequestException as e:
            return False, f"网络请求异常: {str(e)}"
        except Exception as e:
            return False, f"智能微秘书推送异常: {str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate Smart WeChat Secretary configuration

        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Validation result and error message
        """
        api_key = config.get('KEY', '')
        target_type = config.get('TYPE', '')
        target_name = config.get('NAME', '')

        if not api_key.strip():
            return False, "APIKEY不能为空"

        if not target_type.strip():
            return False, "目标类型不能为空"

        if target_type not in ["room", "contact"]:
            return False, "目标类型必须是 room 或 contact"

        if not target_name.strip():
            return False, "目标名称不能为空"

        return True, "配置验证通过"
