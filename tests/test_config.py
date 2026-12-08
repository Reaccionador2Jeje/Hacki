import os
import unittest
from unittest.mock import patch

from hacki.core.config import Settings


class SettingsTests(unittest.TestCase):
    def test_defaults(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings.from_env()
        self.assertEqual(settings.app_name, "Hacki")
        self.assertEqual(settings.github_api_url, "https://api.github.com")

    def test_rejects_invalid_timeout(self):
        with patch.dict(os.environ, {"HACKI_REQUEST_TIMEOUT": "0"}):
            with self.assertRaises(ValueError):
                Settings.from_env()


if __name__ == "__main__":
    unittest.main()
