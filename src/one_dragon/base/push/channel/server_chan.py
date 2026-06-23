import re

import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import (
    FieldTypeEnum,
    PushChannelConfigField,
)
from one_dragon.utils.i18_utils import gt


class ServerChan(PushChannel):

    def __init__(self):
        config_schema = [
            PushChannelConfigField(
                var_suffix="PUSH_KEY",
                title="PUSH_KEY",
                icon="MESSAGE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter ServerChan push key'),
                required=True
            )
        ]

        PushChannel.__init__(
            self,
            channel_id='SERVERCHAN',
            channel_name='Server酱',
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
        Push message to ServerChan

        Args:
            config: Configuration dict, containing PUSH_KEY
            title: Message title
            content: Message content
            image: Image data (ServerChan does not support image push yet)
            proxy_url: Proxy URL

        Returns:
            tuple[bool, str]: Whether success, error message
        """
        try:
            sendkey = config.get('PUSH_KEY', '')

            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            # sendkey  'sctp' ， URL
            if sendkey.startswith('sctp'):
                match = re.match(r'sctp(\d+)t', sendkey)
                if match:
                    num = match.group(1)
                    url = f'https://{num}.push.ft07.com/send/{sendkey}.send'
                else:
                    raise ValueError('无效的 sendkey 格式')
            else:
                url = f'https://sctapi.ftqq.com/{sendkey}.send'

            # See code.
            message_data = {
                "title": title,
                "desp": content
            }

            # See code.
            headers = {'Content-Type': 'application/json;charset=utf-8'}
            response = requests.post(url, json=message_data, headers=headers, timeout=10)

            if response.status_code == 200:
                result = response.json()
                if result.get('code') == 0:
                    return True, "推送成功"
                else:
                    return False, f"Server酱推送失败: {result.get('msg', '未知错误')}"
            else:
                return False, f"HTTP请求失败，状态码: {response.status_code}"

        except Exception as e:
            return False, f"Server酱推送异常: {str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate ServerChan configuration

        Args:
            config: Configuration dict

        Returns:
            tuple[bool, str]: Whether validation passed, error message
        """
        push_key = config.get('PUSH_KEY', '')

        if len(push_key) == 0:
            return False, "PUSH_KEY 不能为空"

        return True, "配置验证通过"
