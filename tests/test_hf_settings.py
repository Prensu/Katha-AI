import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.config import Settings


class HuggingFaceSettingsTests(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    def test_local_and_hosted(self):
        with TemporaryDirectory() as folder:
            env = Path(folder) / ".env"
            env.write_text("HF_API_TOKEN=local-test\n", encoding="utf-8")
            local = Settings(_env_file=env)
            self.assertEqual(local.hf_api_token, "local-test")
            self.assertEqual(local.hf_model_repo_id, "openai/gpt-oss-120b")
            os.environ.update(HF_API_TOKEN=" hosted-test ", HF_MODEL_REPO_ID="org/model")
            hosted = Settings(_env_file=env)
            self.assertEqual(hosted.hf_api_token, "hosted-test")
            self.assertEqual(hosted.hf_model_repo_id, "org/model")
            self.assertNotIn("hosted-test", repr(hosted))
            self.assertNotIn("hf_api_token", hosted.model_dump())

    def test_empty_and_example_tokens(self):
        for value in ("", "   ", "your_hugging_face_token_here"):
            self.assertFalse(Settings(_env_file=None, hf_api_token=value).hf_api_token)
