# Banter

Multitrack podcast recorder. Each voice records to its own track with live meters, markers, and an auto mixdown MP3 for sharing.

Part of **Shenaniganz** — lightweight tools for creators. Runs on **Windows and macOS**.

## Run it (needs Python 3)
```
pip install PySide6 sounddevice numpy imageio-ffmpeg
python Banter.pyw
```
On Windows you can use `py` instead of `python`.

## Build a standalone app
**Windows (.exe):**
```
pip install pyinstaller PySide6 sounddevice numpy imageio-ffmpeg
pyinstaller --onefile --noconsole --icon banter.ico --collect-all imageio_ffmpeg --name Banter Banter.pyw
```
**macOS (.app):** run on a Mac.
```
pip3 install pyinstaller PySide6 sounddevice numpy imageio-ffmpeg
pyinstaller --onefile --windowed --collect-all imageio_ffmpeg --name Banter Banter.pyw
```
macOS asks for Microphone permission on first use. Desktop/system-audio capture is coming; v1 records microphone and line inputs.

## License
MIT
