import runpy
import unittest
from pathlib import Path
from unittest.mock import patch


class TestInferenceIntervalConfig(unittest.TestCase):
    def load_config(self, interval: str | None = None) -> dict:
        environment = {
            "LM_STUDIO_BASE_URL": "http://localhost:1234/v1",
            "LM_STUDIO_API_KEY": "test-placeholder",
            "LM_STUDIO_MODEL_ID": "test-model",
        }
        if interval is not None:
            environment["MIN_INFERENCE_INTERVAL"] = interval

        config_path = Path(__file__).resolve().parents[1] / "config.py"
        with patch.dict("os.environ", environment, clear=True), patch("dotenv.load_dotenv"):
            return runpy.run_path(str(config_path))

    def test_default_interval_is_zero(self) -> None:
        self.assertEqual(self.load_config()["MIN_INFERENCE_INTERVAL"], 0.0)

    def test_valid_interval(self) -> None:
        for interval, expected in (("0", 0.0), ("0.5", 0.5), ("5", 5.0)):
            with self.subTest(interval=interval):
                self.assertEqual(self.load_config(interval)["MIN_INFERENCE_INTERVAL"], expected)

    def test_invalid_interval(self) -> None:
        for interval in ("-1", "nan", "inf", "1e309", "invalid"):
            with self.subTest(interval=interval), self.assertRaises(ValueError):
                self.load_config(interval)
