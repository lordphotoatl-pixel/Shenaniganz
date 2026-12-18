# Splice

Lightweight clip editor. Add clips, trim in/out, reorder, join, burn a caption, drop in music, and export a clean MP4.

Part of **Shenaniganz** — lightweight tools for creators. Runs on **Windows and macOS**.

## Run it (needs Python 3)
```
pip install PySide6 imageio-ffmpeg
python Splice.pyw
```
On Windows you can use `py` instead of `python`.

## Build a standalone app
**Windows (.exe):**
```
pip install pyinstaller PySide6 imageio-ffmpeg
pyinstaller --onefile --noconsole --icon splice.ico --collect-all imageio_ffmpeg --name Splice Splice.pyw
```
**macOS (.app):** run on a Mac.
```
pip3 install pyinstaller PySide6 imageio-ffmpeg
pyinstaller --onefile --windowed --collect-all imageio_ffmpeg --name Splice Splice.pyw
```
Clips of different sizes are normalized to 1080p/30 so they always join cleanly.

## License
MIT
