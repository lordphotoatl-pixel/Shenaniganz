# Tone Eyes

The simplest way to view any capture card with little to no lag. Pick a device, press Start, go full screen. Up to 120 FPS with audio passthrough.

Part of **Shenaniganz** — lightweight tools for creators. Runs on **Windows and macOS**.

## Run it (needs Python 3)

```
pip install PySide6
python ToneEyes.pyw
```
On Windows you can use `py` instead of `python`.

## Build a standalone app

**Windows (.exe):**
```
pip install pyinstaller PySide6
pyinstaller --onefile --noconsole --name tone-eyes ToneEyes.pyw
```
The app lands in `dist\\tone-eyes.exe`.

**macOS (.app):** run this on a Mac.
```
pip3 install pyinstaller PySide6
pyinstaller --onefile --windowed --name tone-eyes ToneEyes.pyw
```
The app lands in `dist/tone-eyes.app`. To share it, right-click the .app → Compress, and hand out the .zip.

Note: fully cross-platform — it uses your system camera/capture devices directly.

## License

MIT
