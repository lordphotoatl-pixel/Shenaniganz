# Shenaniganz Launcher

One window to open every Shenaniganz app, with a local login.

Part of **Shenaniganz** — lightweight tools for creators. Runs on **Windows and macOS**.

## Login
First run makes a profile (username + password, no email). Passwords are salted
and PBKDF2-hashed on this PC (`~/.shenaniganz/auth.json`) — a local gate, not a
cloud account, so there's no password recovery. Each person can make a profile.

## Run it (needs Python 3)
```
pip install PySide6
python Launcher.pyw
```
On Windows you can use `py` instead of `python`.

## Where it goes
This `launcher` folder sits in your Shenaniganz root (next to `peek`, `holler`,
`gloss`, ...). It launches each app's built `.exe` if present, otherwise its
`.pyw`. Wrong spot? Use the **Apps folder…** button to point it at your apps.

## Build a standalone app
**Windows (.exe):**
```
pip install pyinstaller PySide6
pyinstaller --onefile --noconsole --icon launcher.ico --name Shenaniganz --add-data "assets;assets" Launcher.pyw
```
**macOS (.app):** run on a Mac.
```
pip3 install pyinstaller PySide6
pyinstaller --onefile --windowed --name Shenaniganz --add-data "assets:assets" Launcher.pyw
```

## License
MIT
