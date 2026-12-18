# Shenaniganz — start here

The lineup (one-word names, one mascot family):

| App    | What it does                         | Status |
|--------|--------------------------------------|--------|
| Peek   | View any capture card, no lag        | ready  |
| Holler | Stream everywhere + record           | ready  |
| Stash  | Background clipper (F9 to clip)      | ready  |
| Splice | Lightweight video editor             | planned|
| Banter | Multitrack podcast recorder          | planned|
| Mimic  | Dub subtitles aloud (OCR + voices)  | exists separately |

Folders ready to become GitHub repos: `peek`, `holler`, `stash`, `shenaniganz-site`.

## Website
See `shenaniganz-site/README.md`. You also have a live preview link from Claude.

## Publish the apps
1. GitHub Desktop → add each app folder → create repo → Publish.
2. Build the Windows .exe (and, on a Mac, the .app) using that folder's README.
3. On github.com: repo → Releases → Draft a new release → upload the .exe and Mac .zip.
4. Paste each link into `shenaniganz-site/apps.js` under that app's `downloads`.

## Grow it
- Add an app: copy a block in `apps.js` (set a `logo` from assets/).
- Clothing shop: fill in `MERCH` in `apps.js` with Etsy links → Store tab.
- New tab: add a word to `CHANNELS`.

Note: the older `tone-keeps`, `tone-sees`, `tone-eyes` folders are replaced by
`stash`, `holler`, `peek`. You can delete the old three.
