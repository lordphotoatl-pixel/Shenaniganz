# Shenaniganz website

A simple, static site to show off and hand out your apps. No build step, no framework.

## Put it online (free, with GitHub Pages)

1. Make a free account at github.com.
2. Make a new **public** repository named `shenaniganz-site`.
3. Upload everything in this folder (`index.html`, `apps.js`, the `assets` folder).
4. In the repo, go to **Settings > Pages**. Under **Branch**, pick `main` and `/ (root)`, then **Save**.
5. Wait a minute. Your site is live at `https://YOURNAME.github.io/shenaniganz-site/`.

Want a custom domain like `shenaniganz.com`? Buy one, then add it under Settings > Pages > Custom domain.

## Add a new app, or change one

Open `apps.js` and copy one of the blocks. Change the name, description, channel and download link. Save and re-upload the file. That's it — the page builds the cards from that list.

- `status`: `"live"`, `"beta"`, or `"soon"`
- `channel`: must match one of the names in `CHANNELS` for the tab filter to catch it
- `download`: the link to your `.exe` (see below)

## Add a new channel (tab)

In `apps.js`, add a word to the `CHANNELS` list. Any app whose `channel` matches shows up under it.

## Your Discord and GitHub links

At the bottom of `apps.js`, paste your real Discord invite over the `#` in `LINKS.discord`.

## Where to host the actual app downloads

The site is tiny on purpose — don't put big `.exe` files in it. Instead:

1. In your app's GitHub repo, click **Releases > Draft a new release**.
2. Upload `ToneKeeps.exe` (and the others) as release assets.
3. Copy the download link GitHub gives each file.
4. Paste that link into the matching app's `download` field in `apps.js`.
