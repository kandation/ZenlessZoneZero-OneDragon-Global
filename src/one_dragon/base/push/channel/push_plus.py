import json
import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class PushPlus(PushChannel):

    def __init__(self):
        config_schema = [
            PushChannelConfigField(
                var_suffix="TOKEN",
                title=gt(Lng.UI_USER_TOKEN),
                icon="VPN",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter user token'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="USER",
                title=gt(Lng.UI_K_424D74F919),
                icon="PEOPLE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter group code')
            ),
            PushChannelConfigField(
                var_suffix="TEMPLATE",
                title=gt(Lng.UI_K_BF880E8E5C),
                icon="CLOUD",
                field_type=FieldTypeEnum.COMBO,
                options=["", "html", "txt", "json", "markdown", "cloudMonitor", "jenkins", "route"],
                default="html"
            ),
            PushChannelConfigField(
                var_suffix="CHANNEL",
                title=gt(Lng.UI_K_38C5E8D01C),
                icon="CLOUD",
                field_type=FieldTypeEnum.COMBO,
                options=["", "wechat", "webhook", "cp", "mail", "sms"],
                default="wechat"
            ),
            PushChannelConfigField(
                var_suffix="TO",
                title=gt(Lng.UI_FRIEND_TOKEN_OR_USER_ID),
                icon="CLOUD",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('WeChat Official Account: Friend Token; WeCom: User ID')
            ),
            PushChannelConfigField(
                var_suffix="WEBHOOK",
                title=gt(Lng.UI_K_ECE709E7C8),
                icon="CLOUD",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Can extend configuration on official account for more channels')
            ),
            PushChannelConfigField(
                var_suffix="CALLBACKURL",
                title=gt(Lng.UI_K_0FBBA52E4C),
                icon="SEND",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Final results will be pushed to this address')
            )
        ]

        PushChannel.__init__(
            self,
            channel_id='PUSH_PLUS',
            channel_name='PushPlus',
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
        Push message to PushPlus

        Args:
            config: Configuration dict, containing various PushPlus configuration items
            title: Message title
            content: Message content
            image: Image data (PushPlus does not support image push yet)
            proxy_url: Proxy URL

        Returns:
            tuple[bool, str]: Whether success, error message
        """
        try:
            token = config.get('TOKEN', '')

            if len(token) == 0:
                return False, "TOKEN 不能为空"

            url = "https://www.pushplus.plus/send"

            # See code.
            data = {
                "token": token,
                "title": title,
                "content": content,
                "topic": config.get('USER'),
                "template": config.get('TEMPLATE'),
                "channel": config.get('CHANNEL'),
                "webhook": config.get('WEBHOOK'),
                "callbackUrl": config.get('CALLBACKURL'),
                "to": config.get('TO'),
            }

            # See code.
            headers = {"Content-Type": "application/json"}
            response = requests.post(url=url, json=data, headers=headers, timeout=15).json()

            code = response.get("code")
            if code == 200:
                return True, f"推送请求成功，流水号: {response.get('data', '')}"
            elif code in [900, 903, 905, 999]:
                return True, response.get("msg", "推送成功")
            else:
                # See code.
                url_old = "http://pushplus.hxtrip.com/send"
                headers["Accept"] = "application/json"
                response_old = requests.post(url=url_old, json=data, headers=headers, timeout=15).json()

                if response_old.get("code") == 200:
                    return True, "PushPlus(hxtrip) 推送成功！"
                else:
                    return False, f"PushPlus推送失败: {response_old.get('msg', '未知错误')}"

        except Exception as e:
            return False, f"PushPlus推送异常: {str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate PushPlus configuration

        Args:
            config: Configuration dict

        Returns:
            tuple[bool, str]: Whether validation passed, error message
        """
        token = config.get('TOKEN', '')

        if len(token) == 0:
            return False, "TOKEN 不能为空"

        return True, "配置验证通过"
