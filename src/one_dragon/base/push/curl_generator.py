import json
import re
from typing import Optional, Any


class CurlGenerator:
    """cURL"""

    # See code.
    DEFAULT_METHOD = "POST"
    DEFAULT_CONTENT_TYPE = "application/json"

    # See code.
    TEMPLATE_PATTERN = re.compile(r'\$(\w+)')

    def generate_curl_command(self, config: dict[str, str], style: str = 'pwsh') -> Optional[str]:
        """
        Generate cURL command

        Args:
            config: config dictionary
            style: command style, 'pwsh' or 'unix'

        Returns:
            Generated cURL command string, returns None if config is invalid
        """
        # See code.
        if not config or not config.get('url'):
            return None

        # See code.
        replacements = self._create_template_replacements()

        # cURL
        curl_parts = self._build_curl_parts(config, replacements, style)

        # See code.
        line_continuation = self._get_line_continuation_by_style(style)

        # cURL
        return line_continuation.join(curl_parts)

    def generate_pwsh_curl(self, config: dict[str, str]) -> Optional[str]:
        """
        Generate PowerShell style cURL command

        Args:
            config: config dictionary

        Returns:
            Generated PowerShell cURL command string, returns None if config is invalid
        """
        return self.generate_curl_command(config, 'pwsh')

    def generate_unix_curl(self, config: dict[str, str]) -> Optional[str]:
        """
        Generate Unix/Linux style cURL command

        Args:
            config: config dictionary

        Returns:
            Generated Unix cURL command string, returns None if config is invalid
        """
        return self.generate_curl_command(config, 'unix')

    def _create_template_replacements(self) -> dict[str, str]:
        """
        Create template variable replacement mapping

        Returns:
            Template variable mapping dictionary
        """

        return {
            "title": "一条龙运行通知",
            "content": "这是一条测试消息内容"
        }

    def _build_curl_parts(self, config: dict[str, str], replacements: dict[str, str], style: str = 'pwsh') -> list[str]:
        """
        cURL 

        Args:
            config: 
            replacements: 

        Returns:
            cURL
        """
        method = config.get("method", self.DEFAULT_METHOD)
        curl_parts = [f'curl -X {method}']

        # Content-Type
        content_type = config.get('content_type')
        if content_type:
            curl_parts.append(f'-H "Content-Type: {content_type}"')

        # headers
        self._add_custom_headers(curl_parts, config.get('headers', ''), replacements, style)

        # See code.
        self._add_request_body(curl_parts, config.get('body', ''), replacements, style)

        # URL
        url = self._replace_template_variables(config.get('url', ''), replacements)
        curl_parts.append(f'"{url}"')

        return curl_parts

    def _add_custom_headers(self, curl_parts: list[str], headers_str: str, replacements: dict[str, str], style: str) -> None:
        """
        headers  cURL 

        Args:
            curl_parts: cURL 
            headers_str: headers JSON 
            replacements:
        """
        if not headers_str.strip():
            return

        try:
            headers_data = json.loads(headers_str)

            if isinstance(headers_data, dict):
                self._add_headers_from_dict(curl_parts, headers_data, replacements, style)
            elif isinstance(headers_data, list):
                self._add_headers_from_list(curl_parts, headers_data, replacements, style)

        except (json.JSONDecodeError, TypeError) as e:
            # headers，
            # TODO:
            pass

    def _add_headers_from_dict(self, curl_parts: list[str], headers: dict[str, Any], replacements: dict[str, str], style: str) -> None:
        """
        headers

        Args:
            curl_parts: cURL 
            headers: headers 
            replacements:
        """
        for key, value in headers.items():
            if key and value is not None:
                header_value = self._replace_template_variables(str(value), replacements)
                # See code.
                escaped_key = self._escape_header_value(str(key), style)
                escaped_value = self._escape_header_value(header_value, style)
                curl_parts.append(f'-H "{escaped_key}: {escaped_value}"')

    def _add_headers_from_list(self, curl_parts: list[str], headers: list[dict[str, Any]], replacements: dict[str, str], style: str) -> None:
        """
        Add headers from list format (compatible with old format)

        Args:
            curl_parts: cURL command part list
            headers: headers list
            replacements: template variable replacement mapping
        """
        for item in headers:
            if isinstance(item, dict):
                key = item.get("key", "")
                value = item.get("value", "")
                if key and value:
                    header_value = self._replace_template_variables(str(value), replacements)
                    escaped_key = self._escape_header_value(str(key), style)
                    escaped_value = self._escape_header_value(header_value, style)
                    curl_parts.append(f'-H "{escaped_key}: {escaped_value}"')

    def _add_request_body(self, curl_parts: list[str], body: str, replacements: dict[str, str], style: str) -> None:
        """
        cURL 

        Args:
            curl_parts: cURL 
            body: 
            replacements:
        """
        if not body.strip():
            return

        # See code.
        processed_body = self._replace_template_variables(body, replacements)

        # JSON ，
        try:
            # JSON，
            json_obj = json.loads(processed_body)
            processed_body = json.dumps(json_obj, separators=(',', ':'), ensure_ascii=False)
        except (json.JSONDecodeError, TypeError):
            # JSON，
            pass

        # shell
        if style == 'pwsh':
            # PowerShell: ，
            escaped_body = processed_body.replace("'", "''")
            curl_parts.append(f"-d '{escaped_body}'")
        else:
            # Unix/Linux:
            escaped_body = self._escape_json_string(processed_body, style)
            curl_parts.append(f'-d "{escaped_body}"')

    def _replace_template_variables(self, text: str, replacements: dict[str, str]) -> str:
        """
        Replace template variables in text

        Use regex to improve performance, supports $variable format

        Args:
            text: text to process
            replacements: variable replacement mapping

        Returns:
            processed text
        """
        def replace_func(match):
            var_name = match.group(1)
            return replacements.get(var_name, match.group(0))

        return self.TEMPLATE_PATTERN.sub(replace_func, text)

    def _get_line_continuation_by_style(self, style: str) -> str:
        """
        Get appropriate command line continuation character based on style

        Args:
            style: command style, 'pwsh' or 'unix'

        Returns:
            continuation character string
        """
        if style == 'pwsh':
            return ' `\r\n  '  # PowerShell
        else:  # unix
            return ' \\\n  '  # Unix/Linux

    def _escape_header_value(self, value: str, style: str) -> str:
        """
        Escape special characters in HTTP header value

        Args:
            value: original value
            style: command style, 'pwsh' or 'unix'

        Returns:
            escaped value
        """
        # ：
        escaped = value.replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r')

        # PowerShell
        if style == 'pwsh':
            escaped = escaped.replace('`', '``')

        return escaped

    def _escape_json_string(self, json_str: str, style: str) -> str:
        """
        Escape special characters in JSON string (only for Unix/Linux)

        Args:
            json_str: original JSON string
            style: command style (this method only handles unix style)

        Returns:
            escaped string
        """
        # Unix/Linux: 、
        return json_str.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r')
