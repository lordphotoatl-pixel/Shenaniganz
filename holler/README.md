# Holler

Stream to Twitch, YouTube, Kick, Instagram and TikTok at once, or record for later. Slim chat column, overlays, watermarks, multiple sources.

Part of **Shenaniganz** — lightweight tools for creators. Runs on **Windows and macOS**.

## Run it (needs Python 3)
```
pip install PySide6 imageio-ffmpeg TikTokLive
python Holler.pyw
```
On Windows you can use `py` instead of `python`.

## Build a standalone app
**Windows (.exe):**
```
pip install pyinstaller PySide6 imageio-ffmpeg TikTokLive
pyinstaller --onefile --noconsole --icon holler.ico --collect-all imageio_ffmpeg --collect-all TikTokLive --name Holler Holler.pyw
```
**macOS (.app):** run on a Mac.
```
pip3 install pyinstaller PySide6 imageio-ffmpeg TikTokLive
pyinstaller --onefile --windowed --collect-all imageio_ffmpeg --collect-all TikTokLive --name Holler Holler.pyw
```
Share the Mac app by right-clicking the .app → Compress, and handing out the .zip.

macOS: pick your mic in Setup (devices are selected by order). Screen Recording and Microphone permissions are requested on first use.

## License
MIT
