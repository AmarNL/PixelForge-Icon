# PixelForge-Icon

> **Guide & Preview:** [amarnl.github.io/guides/pixelforge-icon.html](https://amarnl.github.io/guides/pixelforge-icon.html) · **Hub:** [amarnl.github.io](https://amarnl.github.io/)

> **Status:** Working CLI (`v0.1.0`) — Pure Python 3 standard library

Zero-dependency multi-size PNG & Windows `.ico` app icon generator. Accepts an 8-bit RGB/RGBA PNG source or generates a crisp geometric icon procedurally.

## Usage

```bash
# Generate multi-size PNGs + app.ico procedurally
python src/main.py --out ./icons_out --sizes 16,32,64,128,256 --accent "#f2b33d"

# Resize an existing PNG into multi-size PNGs + app.ico
python src/main.py --input logo.png --out ./icons_out
```

## Tests

```bash
python -m unittest discover -s tests
```
