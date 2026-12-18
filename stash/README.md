# Stash

A featherweight background clipper. Keeps a rolling buffer of your screen; press F9 to save the last moment, F10 to start/stop.

Part of **Shenaniganz** — lightweight tools for creators. Runs on **Windows and macOS**.

## Run it (needs Python 3)
```
pip install PySide6 imageio-ffmpeg
python Stash.pyw
```
On Windows you can use `py` instead of `python`.

## Build a standalone app
**Windows (.exe):**
```
pip install pyinstaller PySide6 imageio-ffmpeg
pyinstaller --onefile --noconsole --icon stash.ico --collect-all imageio_ffmpeg --name Stash Stash.pyw
```
**macOS (.app):** run on a Mac.
```
pip3 install pyinstaller PySide6 imageio-ffmpeg
pyinstaller --onefile --windowed --collect-all imageio_ffmpeg --name Stash Stash.pyw
```
Share the Mac app by right-clicking the .app → Compress, and handing out the .zip.

macOS: screen recording needs permission on first use (System Settings -> Privacy & Security -> Screen Recording). Global F9/F10 hotkeys are Windows-only for now; on Mac use the on-screen buttons.

## License
MIT
