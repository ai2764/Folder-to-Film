import unittest
from unittest.mock import Mock, patch

import connect


def response(data):
    result = Mock()
    result.json.return_value = data
    return result


class Discovery(unittest.TestCase):
    def test_local_vision(self):
        models = [
            {
                "key": "text",
                "capabilities": {"vision": False},
                "loaded_instances": [{"id": "text"}],
            },
            {
                "key": "vision",
                "capabilities": {"vision": True, "trained_for_tool_use": True},
                "loaded_instances": [{"id": "loaded-id"}],
            },
            {"key": "off", "capabilities": {"vision": True}, "loaded_instances": []},
            {"key": "embedding", "capabilities": None},
        ]
        with patch(
            "connect.requests.get",
            side_effect=[
                response({"data": [{"id": "text"}]}),
                response({"models": models}),
            ],
        ) as get:
            self.assertEqual(
                connect.discover("http://127.0.0.1:1234/v1", ""), ["loaded-id"]
            )
            self.assertEqual(
                get.call_args.args[0], "http://127.0.0.1:1234/api/v1/models"
            )

    def test_other_api(self):
        with patch(
            "connect.requests.get",
            return_value=response(
                {"data": [{"id": "test-vision"}, {"id": "test-embedding"}]}
            ),
        ) as get:
            self.assertEqual(
                connect.discover("https://example.org/v1", ""), ["test-vision"]
            )
            get.assert_called_once()
            self.assertEqual(get.call_args.args[0], "https://example.org/v1/models")

    def test_no_credential(self):
        with patch("connect.requests.get") as get, self.assertRaises(ValueError):
            connect.discover("https://example.org/v1", "FTF_TEST_UNUSED")
        get.assert_not_called()

    def test_save_after_preflight_only(self):
        import tempfile
        from pathlib import Path

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(connect, "ROOT", Path(tmp)),
            patch("builtins.input", return_value=""),
            patch.object(connect, "discover", return_value=["demo"]),
            patch.object(connect, "preflight", side_effect=ValueError("missing")),
        ):
            with self.assertRaises(ValueError):
                connect.main()
            self.assertFalse((Path(tmp) / "settings.local.json").exists())
