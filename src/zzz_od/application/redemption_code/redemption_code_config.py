from one_dragon.base.config.yaml_config import YamlConfig


class RedemptionCodeConfig:
    """
    Redemption code configuration class that manages the storage and operation of global redemption code data.

    Contains two YamlConfig instances:
    - user_config: user configuration (read-write)
    - sample_config: sample configuration (read-only sample file)

    When reading, merge the two configurations, with user configuration taking precedence.
    When saving, only write to the user configuration file.

    Data format:
    codes:
      redemption_code: expiration_date(YYYYMMDD)
    """

    def __init__(self) -> None:
        # See code.
        self.user_config = YamlConfig('redemption_codes')
        # -  read_sample_only  sample
        self.sample_config = YamlConfig('redemption_codes', read_sample_only=True)

    def _get_codes_from_config(self, config: YamlConfig) -> dict[str, int]:
        """Get the redemption code dictionary {code: end_dt} from the configuration, return a copy."""
        codes = config.get('codes', {})
        if isinstance(codes, dict):
            # ，
            return dict(codes)
        return {}

    @property
    def sample_codes_dict(self) -> dict[str, int]:
        """Get the redemption code dictionary from the sample configuration (read-only)."""
        return self._get_codes_from_config(self.sample_config)

    @property
    def user_codes_dict(self) -> dict[str, int]:
        """Get the redemption code dictionary configured by the user"""
        return self._get_codes_from_config(self.user_config)

    @property
    def codes_dict(self) -> dict[str, int]:
        """Get the merged redemption code dictionary (user configuration takes precedence)."""
        merged: dict[str, int] = {}

        # sample
        merged.update(self._get_codes_from_config(self.sample_config))

        # （）
        merged.update(self._get_codes_from_config(self.user_config))

        return merged

    @property
    def codes_list(self) -> list[str]:
        """Get the merged list of redemption codes"""
        return list(self.codes_dict.keys())

    def add_code(self, code: str, end_dt: int = 20990101) -> None:
        """
        Args:
            code: 
            end_dt:  (YYYYMMDD )
        """
        code = code.strip()
        if not code:
            return

        # See code.
        user_codes = self._get_codes_from_config(self.user_config)
        user_codes[code] = end_dt
        self.user_config.update('codes', user_codes)

    def update_code(self, old_code: str, new_code: str, end_dt: int) -> None:
        """
        Update a redemption code (can modify the code and expiration date).

        Args:
            old_code: original redemption code
            new_code: new redemption code
            end_dt: expiration date
        """
        user_codes = self._get_codes_from_config(self.user_config)

        # ，
        if old_code != new_code and old_code in user_codes:
            del user_codes[old_code]

        # /
        new_code = new_code.strip()
        if new_code:
            user_codes[new_code] = end_dt

        self.user_config.update('codes', user_codes)

    def delete_code(self, code: str) -> None:
        """
        Args:
            code:
        """
        user_codes = self._get_codes_from_config(self.user_config)
        if code in user_codes:
            del user_codes[code]
            self.user_config.update('codes', user_codes)

    def add_sample_code(self, code: str, end_dt: int = 20990101) -> None:
        """
        Add a redemption code to the sample configuration (for CI scripts).

        Args:
            code: redemption code
            end_dt: expiration date (YYYYMMDD format)
        """
        code = code.strip()
        if not code:
            return

        sample_codes = self._get_codes_from_config(self.sample_config)
        sample_codes[code] = end_dt
        self.sample_config.update('codes', sample_codes)

    def delete_sample_code(self, code: str) -> None:
        """
        Delete a redemption code from the sample configuration (for CI scripts).

        Args:
            code: the redemption code to delete
        """
        sample_codes = self._get_codes_from_config(self.sample_config)
        if code in sample_codes:
            del sample_codes[code]
            self.sample_config.update('codes', sample_codes)

    def clean_expired_sample_codes(self, today: int) -> int:
        """
        Clean expired redemption codes from the sample configuration (for CI scripts).

        Args:
            today: today's date (YYYYMMDD format)

        Returns:
            number of deleted redemption codes
        """
        sample_codes = self._get_codes_from_config(self.sample_config)
        original_count = len(sample_codes)
        sample_codes = {code: dt for code, dt in sample_codes.items() if dt >= today}
        expired_count = original_count - len(sample_codes)

        if expired_count > 0:
            self.sample_config.update('codes', sample_codes)

        return expired_count
