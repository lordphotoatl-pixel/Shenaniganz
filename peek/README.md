# Peek

The simplest way to view any capture card with little to no lag. Pick a device, press Start, go full screen. Up to 120 FPS with audio passthrough.

Part of **Shenaniganz** — lightweight tools for creators. Runs on **Windows and macOS**.

## Run it (needs Python 3)
```
pip install PySide6
python Peek.pyw
```
On Windows you can use `py` instead of `python`.

## Build a standalone app
**Windows (.exe):**
```
pip install pyinstaller PySide6
pyinstaller --onefile --noconsole --icon peek.ico --name Peek Peek.pyw
```
**macOS (.app):** run on a Mac.
```
pip3 install pyinstaller PySide6
pyinstaller --onefile --windowed --name Peek Peek.pyw
```
Share the Mac app by right-clicking the .app → Compress, and handing out the .zip.

Fully cross-platform — uses your system camera/capture devices directly.

## License
MIT
