# Tone Sees

Stream to Twitch, YouTube, Kick, Instagram and TikTok at once, or record for later. Slim chat column, overlays, watermarks, multiple sources.

Part of **Shenaniganz** — lightweight tools for creators. Runs on **Windows and macOS**.

## Run it (needs Python 3)

```
pip install PySide6 imageio-ffmpeg TikTokLive
python ToneSees.pyw
```
On Windows you can use `py` instead of `python`.

## Build a standalone app

**Windows (.exe):**
```
pip install pyinstaller PySide6 imageio-ffmpeg TikTokLive
pyinstaller --onefile --noconsole --icon ToneSees.ico --collect-all imageio_ffmpeg --collect-all TikTokLive --name tone-sees ToneSees.pyw
```
The app lands in `dist\\tone-sees.exe`.

**macOS (.app):** run this on a Mac.
```
pip3 install pyinstaller PySide6 imageio-ffmpeg TikTokLive
pyinstaller --onefile --windowed --collect-all imageio_ffmpeg --collect-all TikTokLive --name tone-sees ToneSees.pyw
```
The app lands in `dist/tone-sees.app`. To share it, right-click the .app → Compress, and hand out the .zip.

Note: on macOS, pick your microphone in Setup; audio devices are selected by order (first mic = 0). Screen Recording and Microphone permissions are requested on first use.

## License

MIT
