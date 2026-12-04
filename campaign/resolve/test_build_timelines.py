"""Tests for build_timelines.py's Text+ styling. Run from the repo root:  python -m unittest discover -s campaign/resolve -v"""

import tomllib
import unittest
from pathlib import Path

from build_timelines import style_title

with (Path(__file__).resolve().parent / "text-styles.toml").open("rb") as f:
    STYLES = tomllib.load(f)


class FakeTool:
    """A Text+ "Template" tool that remembers its inputs."""
    def __init__(self):
        self.inputs = {}

    def SetInput(self, key, value):
        self.inputs[key] = value
        return True

    def GetInput(self, key):
        return self.inputs.get(key)


class FakeComp:
    def __init__(self, tool):
        self.tool = tool

    def FindTool(self, name):
        return self.tool if name == "Template" else None


class FakeTitle:
    """A Text+ title on a timeline: one Fusion comp holding a Template tool, and its fades."""
    def __init__(self):
        self.tool, self.fades = FakeTool(), None

    def GetFusionCompByIndex(self, index):
        return FakeComp(self.tool) if index == 1 else None

    def SetFades(self, fades):
        self.fades = fades
        return True


class StyleTitle(unittest.TestCase):
    def test_style_title_sets_style_f_and_the_position(self):
        title = FakeTitle()
        style_title(title, "hootinmusic.com", STYLES["line"], y=0.7)
        inputs = title.tool.inputs
        self.assertEqual(inputs["StyledText"], "hootinmusic.com")
        self.assertEqual((inputs["Font"], inputs["Style"], inputs["Size"]), ("Bahnschrift", "SemiBold", 0.068))
        self.assertEqual(inputs["Center"], {1: 0.5, 2: 0.7, 3: 0.0})
        self.assertEqual((inputs["Enabled2"], inputs["Thickness2"], inputs["Alpha3"]), (1.0, 0.07, 0.8))
        self.assertEqual(title.fades, {"FadeIn": 3, "FadeOut": 3})

    def test_style_title_defaults_to_the_style_position(self):
        title = FakeTitle()
        style_title(title, "Muffin Music", STYLES["headline"])
        self.assertEqual(title.tool.inputs["Center"], {1: 0.5, 2: 0.80, 3: 0.0})


if __name__ == "__main__":
    unittest.main()
