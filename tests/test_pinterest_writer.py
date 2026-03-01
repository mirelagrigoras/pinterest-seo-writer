import json
import os
import tempfile
import unittest
from unittest.mock import patch, MagicMock

import pandas as pd
import pinterest_writer


class TestPinterestWriter(unittest.TestCase):
    def _mock_resp(self, content: str):
        resp = MagicMock()
        msg = MagicMock()
        msg.content = content
        choice = MagicMock(message=msg)
        resp.choices = [choice]
        return resp

    @patch("pinterest_writer.OpenAI")
    def test_parse_code_fence_json(self, openai_mock):
        client = MagicMock()
        openai_mock.return_value = client

        payload = {
            "pin_title": "Minimal Desk Setup Ideas",
            "pin_description": "Discover minimalist workspace inspiration with simple desk setup tips and decor ideas.",
            "keywords": ["minimal desk setup", "home office", "workspace ideas"],
            "hashtags": ["#homeoffice", "#desksetup", "#minimalism"],
            "board_name": None,
            "board_description": None,
            "needs_review": False,
            "error_reason": None,
        }
        fenced = "```json\n" + json.dumps(payload) + "\n```"

        client.chat.completions.create.return_value = self._mock_resp(fenced)

        cfg = pinterest_writer.RunConfig(retries=0)
        out = pinterest_writer.generate_seo("desk setup", mode="pin", cfg=cfg)

        self.assertEqual(out.pin_title, "Minimal Desk Setup Ideas")
        self.assertFalse(out.needs_review)

    @patch("pinterest_writer.OpenAI")
    def test_retry_transient_error(self, openai_mock):
        client = MagicMock()
        openai_mock.return_value = client

        payload = {
            "pin_title": "Valid Title",
            "pin_description": "A" * 50,
            "keywords": ["k1", "k2", "k3"],
            "hashtags": ["#a", "#b", "#c"],
            "board_name": None,
            "board_description": None,
            "needs_review": False,
            "error_reason": None,
        }

        client.chat.completions.create.side_effect = [
            RuntimeError("Rate limit 429"),
            self._mock_resp(json.dumps(payload)),
        ]

        cfg = pinterest_writer.RunConfig(retries=2)

        with patch("pinterest_writer._sleep_backoff") as sleep_mock:
            out = pinterest_writer.generate_seo("topic", mode="pin", cfg=cfg)

        self.assertFalse(out.needs_review)
        self.assertGreaterEqual(sleep_mock.call_count, 1)

    @patch("pinterest_writer.OpenAI")
    def test_invalid_json_fallback(self, openai_mock):
        client = MagicMock()
        openai_mock.return_value = client
        client.chat.completions.create.return_value = self._mock_resp("NOT JSON")

        cfg = pinterest_writer.RunConfig(retries=0)
        out = pinterest_writer.generate_seo("topic", mode="pin", cfg=cfg)

        self.assertTrue(out.needs_review)
        self.assertEqual(out.error_reason, "invalid_model_output")

    @patch("pinterest_writer.OpenAI")
    def test_board_mode_requires_board_fields(self, openai_mock):
        client = MagicMock()
        openai_mock.return_value = client

        # Missing board fields => fallback
        payload = {
            "pin_title": "Valid Title",
            "pin_description": "A" * 50,
            "keywords": ["k1", "k2", "k3"],
            "hashtags": ["#a", "#b", "#c"],
            "board_name": None,
            "board_description": None,
            "needs_review": False,
            "error_reason": None,
        }
        client.chat.completions.create.return_value = self._mock_resp(json.dumps(payload))

        cfg = pinterest_writer.RunConfig(retries=0)
        out = pinterest_writer.generate_seo("topic", mode="board", cfg=cfg)

        self.assertTrue(out.needs_review)
        self.assertEqual(out.error_reason, "missing_board_fields")

    @patch("pinterest_writer.generate_seo")
    def test_bulk_csv(self, gen_mock):
        gen_mock.side_effect = [
            pinterest_writer.PinterestSEO(
                pin_title="Title 1",
                pin_description="D" * 50,
                keywords=["k1", "k2", "k3"],
                hashtags=["#a", "#b", "#c"],
                board_name=None,
                board_description=None,
                needs_review=False,
                error_reason=None,
            ),
            pinterest_writer.PinterestSEO(
                pin_title="Title 2",
                pin_description="D" * 50,
                keywords=["k1", "k2", "k3"],
                hashtags=["#a", "#b", "#c"],
                board_name=None,
                board_description=None,
                needs_review=True,
                error_reason="invalid_model_output",
            ),
        ]

        with tempfile.TemporaryDirectory() as td:
            infile = os.path.join(td, "in.csv")
            outfile = os.path.join(td, "out.csv")

            pd.DataFrame({"topic": ["a", "b"]}).to_csv(infile, index=False)

            cfg = pinterest_writer.RunConfig(retries=0)
            pinterest_writer.run_bulk_csv(infile, outfile, mode="pin", cfg=cfg)

            out_df = pd.read_csv(outfile)
            self.assertIn("pin_title", out_df.columns)
            self.assertEqual(out_df.loc[0, "pin_title"], "Title 1")
            self.assertEqual(out_df.loc[1, "needs_review"], True)


if __name__ == "__main__":
    unittest.main()