import base64
import hashlib
import hmac
import time

import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.utils.i18_utils import gt


class DingDingBot(PushChannel):

    def __init__(self):
        config_schema = [
            PushChannelConfigField(
                var_suffix="SECRET",
                title="Secret",
                icon="CERTIFICATE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter DingTalk robot secret'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="TOKEN",
                title="Token",
                icon="VPN",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter DingTalk robot token'),
                required=True
            )
        ]

        super().__init__(
            channel_id='DD_BOT',
            channel_name='钉钉机器人',
            config_schema=config_schema
        )

    def _generate_sign(self, secret: str, timestamp: str) -> str:
        """
        Args:
            secret: 
            timestamp: 

        Returns:
        """
        secret_enc = secret.encode('utf-8')
        string_to_sign = '{}\n{}'.format(timestamp, secret)
        string_to_sign_enc = string_to_sign.encode('utf-8')
        hmac_code = hmac.new(secret_enc, string_to_sign_enc, digestmod=hashlib.sha256).digest()
        sign = base64.b64encode(hmac_code).decode('utf-8')
        return sign

    def push(
        self,
        config: dict[str, str],
        title: str,
        content: str,
        image: MatLike | None = None,
        proxy_url: str | None = None,
    ) -> tuple[bool, str]:
        """
        Push message to DingTalk robot

        Args:
            config: Configuration dictionary containing SECRET and TOKEN
            title: Message title
            content: Message content
            image: Image data (DingTalk robot does not support image push yet)
            proxy_url: Proxy address

        Returns:
            tuple[bool, str]: Success status and error message
        """
        try:
            secret = config.get('SECRET', '')
            token = config.get('TOKEN', '')

            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            # See code.
            timestamp = str(round(time.time() * 1000))
            sign = self._generate_sign(secret, timestamp)
            # See code.
            message_data = {
                "msgtype": "markdown",
                "markdown": {
                    "title": f"{title}\n{content}",
                    # "title"{content},{title}
                    "text": f"## {title}\n\n{content}"
                }
            }

            # See code.
            headers = {'Content-Type': 'application/json'}

            # URL（ requests  URL ）
            webhook_base = "https://oapi.dingtalk.com/robot/send"
            params = {
                "access_token": token,
                "timestamp": timestamp,
                "sign": sign,
            }
            response = requests.post(
                webhook_base,
                params=params,
                json=message_data,
                headers=headers,
                timeout=10
            )

            if response.status_code == 200:
                result = response.json()
                if result.get('errcode') == 0:
                    return True, "推送成功"
                else:
                    return False, f"钉钉机器人推送失败: {result.get('errmsg', '未知错误')}"
            else:
                return False, f"HTTP请求失败，状态码: {response.status_code}"

        except Exception as e:
            return False, f"钉钉机器人推送异常: {str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate DingTalk bot configuration

        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Whether validation passed, error message
        """
        secret = config.get('SECRET', '')
        token = config.get('TOKEN', '')

        if len(secret) == 0:
            return False, "Secret不能为空"

        if len(token) == 0:
            return False, "Token不能为空"

        return True, "配置验证通过"
