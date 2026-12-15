"""The browser host's settings are data, even when supplied by an agent."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.build import ToolError
from tools.web import controls, make_page, web


class WebTests(unittest.TestCase):
    def test_html_escapes_scene_and_button_names(self):
        settings = {"move": None, "look": None, "buttons": [{"label": "</script>@@TITLE@@", "key": "Space"}]}
        page = make_page("Test", '<img src="a">@@CONTROLS@@', settings)
        self.assertNotIn("<img", page)
        self.assertIn("@@CONTROLS@@</title>", page)
        payload = page.split('id="controls">')[1].split("</script>")[0]
        self.assertEqual(json.loads(payload), {"id": "Test", **settings})

    def test_bindings_fail_early(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "controls.json"
            valid = {"move": ["A", "D", "W", "S"], "look": None, "buttons": []}
            for change in ({"move": ["A"]}, {"look": [1, 2, 3, 4]}, {"buttons": [{}]},
                           {"buttons": [{"key": "A", "label": ""}]}, {"unknown": True}):
                path.write_text(json.dumps({**valid, **change}))
                with self.assertRaises(ToolError):
                    controls(path)

    def test_contradictory_flags_and_invalid_ports(self):
        for no_build, configure, port in ((True, True, 8080), (False, False, -1)):
            with self.assertRaises(ToolError):
                web("Test", 2, no_build, configure, False, False, port)
