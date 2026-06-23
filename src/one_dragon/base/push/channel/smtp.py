import smtplib
import html
from email.header import Header
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from email.utils import formataddr

from cv2.typing import MatLike

from one_dragon.base.operation.notify_pool import NotifyPoolItem
from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class Smtp(PushChannel):
    """SMTP"""

    def __init__(self):
        """Initialize SMTP email push channel"""
        config_schema = [
            PushChannelConfigField(
                var_suffix="SERVER",
                title=gt(Lng.UI_K_04D3E8ABBD),
                icon="MESSAGE",
                field_type=FieldTypeEnum.TEXT,
                placeholder="smtp.exmail.qq.com:465",
                required=True
            ),
            PushChannelConfigField(
                var_suffix="SSL",
                title=gt(Lng.UI_K_0DA7725706),
                icon="PEOPLE",
                field_type=FieldTypeEnum.COMBO,
                options=["true", "false"],
                default="true",
                required=True
            ),
            PushChannelConfigField(
                var_suffix="STARTTLS",
                title=gt(Lng.UI_K_7CA265CC8F),
                icon="PEOPLE",
                field_type=FieldTypeEnum.COMBO,
                options=["true", "false"],
                default="false",
                required=True
            ),
            PushChannelConfigField(
                var_suffix="EMAIL",
                title=gt(Lng.UI_K_260BE23099),
                icon="CLOUD",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Will send from self to self'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="PASSWORD",
                title=gt(Lng.UI_K_2646B813E8),
                icon="CLOUD",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('SMTP login password, may be special token'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="NAME",
                title=gt(Lng.UI_K_D48C905ABE),
                icon="CLOUD",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Can fill arbitrarily'),
                required=False
            )
        ]

        PushChannel.__init__(
            self,
            channel_id='SMTP',
            channel_name='SMTP邮件',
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
        Push message via SMTP email

        Args:
            config: Configuration dictionary containing SERVER, SSL, STARTTLS, EMAIL, PASSWORD and NAME
            title: Message title
            content: Message content
            image: Image data
            proxy_url: Proxy address

        Returns:
            tuple[bool, str]: Success status, error message
        """
        try:
            # See code.
            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            server = config.get('SERVER', '')
            use_ssl = config.get('SSL', 'true').lower() == 'true'
            use_starttls = config.get('STARTTLS', 'false').lower() == 'true'
            email = config.get('EMAIL', '')
            password = config.get('PASSWORD', '')
            name = config.get('NAME', 'OneDragon')

            # See code.
            if image is not None:
                message = MIMEMultipart('related')
                # HTML
                html_content = '<p>{}</p>'.format(html.escape(content).replace("\n", "<br>\n"))

                # See code.
                img_data = self.image_to_bytes(image)
                if img_data is not None:
                    img_part = MIMEImage(img_data.getvalue())
                    img_part.add_header('Content-ID', '<screenshot>')
                    img_part.add_header('Content-Disposition', 'inline', filename='screenshot.jpg')
                    message.attach(img_part)
                    html_content += '<br><img src="cid:screenshot">'

                # HTML
                text_part = MIMEText(html_content, "html", "utf-8")
                message.attach(text_part)
            else:
                message = MIMEText(content, "plain", "utf-8")

            message["From"] = formataddr(
                (Header(name, "utf-8").encode(),
                 email)
            )
            message["To"] = formataddr(
                (Header(name, "utf-8").encode(),
                 email)
            )
            message["Subject"] = Header(title, "utf-8")

            # See code.
            host, port = server.split(":")
            port_int = int(port) if port else None
            # SMTP
            smtp_server = (
                smtplib.SMTP_SSL(host, port_int) if use_ssl
                else smtplib.SMTP(host, port_int)
            )

            try:
                # STARTTLS（）
                if use_starttls and not use_ssl:
                    smtp_server.starttls()

                # See code.
                smtp_server.login(email, password)

                # See code.
                smtp_server.sendmail(
                    email,
                    email,
                    message.as_bytes()
                )

                return True, "SMTP邮件推送成功"

            except Exception as e:
                log.error(*log_nt('SMTP email push error'), exc_info=True)
                return False, f"SMTP邮件推送异常: {str(e)}"

            finally:
                smtp_server.close()

        except Exception as e:
            log.error(*log_nt('SMTP email push error'), exc_info=True)
            return False, f"SMTP邮件推送异常: {str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate SMTP configuration

        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Validation passed, error message
        """
        server = config.get('SERVER', '')
        use_ssl = config.get('SSL', 'true').lower()
        use_starttls = config.get('STARTTLS', 'false').lower()
        email = config.get('EMAIL', '')
        password = config.get('PASSWORD', '')

        if not server.strip():
            return False, "邮件服务器不能为空"

        if use_ssl not in ["true", "false"]:
            return False, "SSL配置必须为 true 或 false"

        if use_starttls not in ["true", "false"]:
            return False, "STARTTLS配置必须为 true 或 false"

        if not email.strip():
            return False, "收发件邮箱不能为空"

        # See code.
        if "@" not in email or "." not in email.split("@")[-1]:
            return False, "邮箱格式不正确"

        if not password.strip():
            return False, "登录密码不能为空"

        # See code.
        if ":" not in server:
            return False, "邮件服务器格式不正确，应包含端口号（如：smtp.exmail.qq.com:465）"

        try:
            host, port = server.split(":")
            port_int = int(port)
            if port_int < 1 or port_int > 65535:
                return False, "端口号必须在1-65535之间"
        except ValueError:
            return False, "端口号必须为数字"

        return True, "配置验证通过"

    def push_merged(
        self,
        config: dict[str, str],
        title: str,
        items: list[NotifyPoolItem],
        proxy_url: str | None = None,
    ) -> tuple[bool, str]:
        """
        Push merged message to SMTP email, each message separated by <hr>

        Args:
            config: Configuration dictionary
            title: Email subject
            items: Message list
            proxy_url: Proxy address

        Returns:
            tuple[bool, str]: Success status, error message
        """
        try:
            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            server = config.get('SERVER', '')
            use_ssl = config.get('SSL', 'true').lower() == 'true'
            use_starttls = config.get('STARTTLS', 'false').lower() == 'true'
            email_addr = config.get('EMAIL', '')
            password = config.get('PASSWORD', '')
            name = config.get('NAME', 'OneDragon')

            message = MIMEMultipart('related')

            html_parts: list[str] = []
            img_attachments: list[MIMEImage] = []
            img_idx = 0

            for item in items:
                part_html = '<p>{}</p>'.format(html.escape(item.content).replace('\n', '<br>\n'))
                if item.image is not None:
                    cid = f'screenshot_{img_idx}'
                    img_data = self.image_to_bytes(item.image)
                    if img_data is not None:
                        img_part = MIMEImage(img_data.getvalue())
                        img_part.add_header('Content-ID', f'<{cid}>')
                        img_part.add_header('Content-Disposition', 'inline', filename=f'{cid}.jpg')
                        img_attachments.append(img_part)
                        part_html += f'<br><img src="cid:{cid}">'
                        img_idx += 1
                html_parts.append(part_html)

            full_html = '<hr>\n'.join(html_parts)
            text_part = MIMEText(full_html, 'html', 'utf-8')
            message.attach(text_part)
            for img in img_attachments:
                message.attach(img)

            message['From'] = formataddr(
                (Header(name, 'utf-8').encode(), email_addr)
            )
            message['To'] = formataddr(
                (Header(name, 'utf-8').encode(), email_addr)
            )
            message['Subject'] = Header(title, 'utf-8')

            host, port = server.split(':')
            port_int = int(port) if port else None
            smtp_server = (
                smtplib.SMTP_SSL(host, port_int) if use_ssl
                else smtplib.SMTP(host, port_int)
            )

            try:
                if use_starttls and not use_ssl:
                    smtp_server.starttls()
                smtp_server.login(email_addr, password)
                smtp_server.sendmail(email_addr, email_addr, message.as_bytes())
                return True, 'SMTP邮件合并推送成功'
            except Exception as e:
                log.error(*log_nt('SMTP email merge push error'), exc_info=True)
                return False, f'SMTP邮件合并推送异常: {str(e)}'
            finally:
                smtp_server.close()

        except Exception as e:
            log.error(*log_nt('SMTP email merge push error'), exc_info=True)
            return False, f'SMTP邮件合并推送异常: {str(e)}'
