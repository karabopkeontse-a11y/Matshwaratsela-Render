"""Static source checks for the Blender render blockout.

These tests do not require Blender and do not claim that a render has been run.
They guard Python syntax and the presence of key scene/performance components.
"""
import ast
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "build_blockout.py"


class BlockoutSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SCRIPT.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source, filename=str(SCRIPT))

    def test_python_syntax_parses(self):
        compile(self.tree, str(SCRIPT), "exec")

    def test_scene_builder_functions_exist(self):
        names = {
            node.name
            for node in ast.walk(self.tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        expected = {
            "reset_scene",
            "make_hare",
            "make_lion",
            "build_environment",
            "setup_camera_and_lighting",
            "build_scene",
            "main",
        }
        self.assertTrue(expected.issubset(names), expected - names)

    def test_required_layout_objects_are_declared(self):
        for marker in (
            "Mmutla_PROXY_Body",
            "Tau_PROXY_Body",
            "Roof_Ridge_Beam",
            "Roof_Thatch_Slope_Near",
            "Roof_Thatch_Slope_Far",
            "Ladder_Rail_L",
            "Cooking_Pot_PROXY",
            "Tail_Anchor_Timber_PROXY",
            'f"{name}_Segment_{index+1:02d}"',
            'f"{name}_Paw"',
            'f"Tau_Foreleg_{side}"',
            'f"Tau_Hindleg_{side}"',
            'f"Mmutla_Arm_{side}"',
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.source)

    def test_smile_and_swallow_performance_are_declared(self):
        for marker in (
            "Mmutla_Mouth_Neutral",
            "Mmutla_Mouth_Smile",
            "Mmutla_Nervous_Swallow_Control",
            "One-beat smile hold",
            "acting_note",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.source)
        self.assertIn("(91,", self.source)
        self.assertIn("(94,", self.source)

    def test_uv_sphere_calls_use_the_declared_argument_shape(self):
        calls = [
            node
            for node in ast.walk(self.tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "uv_sphere"
        ]
        self.assertGreater(len(calls), 0)
        for call in calls:
            with self.subTest(line=call.lineno):
                self.assertGreaterEqual(len(call.args), 4)
                self.assertLessEqual(len(call.args), 5)
                self.assertFalse(call.keywords)


    def test_preview_render_is_opt_in(self):
        self.assertIn('parser.add_argument("--render", action="store_true")', self.source)
        self.assertIn("if args.render:", self.source)
        self.assertIn('scene.render.ffmpeg.codec = "H264"', self.source)


if __name__ == "__main__":
    unittest.main()
