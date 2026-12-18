// ============================================================
//  Shenaniganz — edit this file to add apps, merch, and channels.
//  No build step. Save, commit, done.
// ============================================================

// ---- APPS ----------------------------------------------------
// Copy a block to add an app. downloads: direct links to each file.
//   Leave a link "" and its button shows "soon".  status: "live" | "beta" | "soon"
//   logo: a file in assets/ (optional).
const APPS = [
  {
    name: "Peek",
    tag: "See your capture card with no lag",
    desc: "The simplest way to view any capture card. Pick your device, press start, full screen. Up to 120 FPS, audio passthrough, and a UI that gets out of the way.",
    status: "live",
    channel: "Capture",
    accent: "#4c8dff",
    logo: "peek.png",
    downloads: { windows: "", mac: "" }
  },
  {
    name: "Holler",
    tag: "Stream everywhere at once",
    desc: "Go live to Twitch, YouTube, Kick, Instagram and TikTok at the same time, or just record for later. Slim chat column, overlays, watermarks, and multiple sources — lighter than OBS.",
    status: "live",
    channel: "Streaming",
    accent: "#c6ff3d",
    logo: "holler.png",
    downloads: { windows: "", mac: "" }
  },
  {
    name: "Stash",
    tag: "Clip the last moment, instantly",
    desc: "A featherweight clipper that sits in the background and keeps a rolling buffer of your screen. Hit F9 and the last 60 seconds are saved. No project, no timeline, no fuss.",
    status: "live",
    channel: "Capture",
    accent: "#ff3d8b",
    logo: "stash.png",
    downloads: { windows: "", mac: "" }
  },
  {
    name: "Splice",
    tag: "Finish your clips, fast",
    desc: "A lightweight editor to trim, join, caption and score your clips, then export clean for YouTube, TikTok and Shorts. In the works.",
    status: "beta",
    channel: "Create",
    accent: "#ffb03a",
    logo: "splice.png",
    downloads: { windows: "", mac: "" }
  },
  {
    name: "Banter",
    tag: "Record a podcast, cleanly",
    desc: "Multitrack recording that keeps every voice on its own track — your mic, your desktop, your guests. Trim, level, and export, with local transcription for show notes. In the works.",
    status: "beta",
    channel: "Create",
    accent: "#a855f7",
    logo: "banter.png",
    downloads: { windows: "", mac: "" }
  },
  {
    name: "Mimic",
    tag: "Dub subtitles out loud",
    desc: "Reads on-screen subtitles with OCR and speaks them aloud in different voices, even picking a voice to match who's talking. Watch subbed shows as if they were dubbed. In the works.",
    status: "soon",
    channel: "Create",
    accent: "#22d3ee",
    logo: "mimic.png",
    downloads: { windows: "", mac: "" }
  }
];

// ---- MERCH (the Store tab) ----------------------------------
// When your Etsy shop is ready, add items here. They show up under "Store".
// Example (remove the // lines to switch it on, and change the fields):
//
// const MERCH = [
//   {
//     name: "Shenaniganz Tee",
//     tag: "Wear the mischief",
//     desc: "Soft black tee with the mascot on the chest.",
//     price: "$28",
//     link: "https://www.etsy.com/shop/YOURSHOP/listing/123"
//   }
// ];
const MERCH = [];

// ---- CHANNELS (the tabs) ------------------------------------
// "All" is added automatically. Add or reorder freely.
const CHANNELS = ["Capture", "Streaming", "Create", "Store", "Community"];

// ---- YOUR LINKS ---------------------------------------------
const LINKS = {
  discord: "https://discord.gg/hqwed4yHhb",
  etsy: "#",
  github: "https://github.com/"
};
