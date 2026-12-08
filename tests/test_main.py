import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import main as pixelforge  # noqa: E402


class TestPixelForge(unittest.TestCase):
    def test_png_roundtrip_and_ico_generation(self) -> None:
        rgba = pixelforge.generate_procedural_icon(64)
        png = pixelforge.encode_png_rgba(64, 64, rgba)
        w, h, decoded = pixelforge.decode_png_rgba(png)
        self.assertEqual((w, h), (64, 64))
        self.assertEqual(len(decoded), 64 * 64 * 4)

        ico = pixelforge.build_ico([(16, pixelforge.encode_png_rgba(16, 16, pixelforge.resize_bilinear(64, 64, rgba, 16, 16))), (64, png)])
        self.assertTrue(ico.startswith(b"\x00\x00\x01\x00\x02\x00"))

    def test_cli_generates_pngs_and_ico(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rc = pixelforge.main(["--out", tmp, "--sizes", "16,32,64"])
            self.assertEqual(rc, 0)
            self.assertTrue((Path(tmp) / "icon_16x16.png").exists())
            self.assertTrue((Path(tmp) / "icon_32x32.png").exists())
            self.assertTrue((Path(tmp) / "icon_64x64.png").exists())
            self.assertTrue((Path(tmp) / "app.ico").exists())


if __name__ == "__main__":
    unittest.main()
