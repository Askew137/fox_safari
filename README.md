# fox_safari

A Safari-like look for **Firefox on macOS**, done with plain `userChrome.css` / `userContent.css`. No extension needed, nothing runs in the background unless you ask for it.

- toolbars in one calm layer: URL bar (pill, centered) → bookmarks → tabs (a pill each, same height as the URL bar)
- the interface follows the page's darkness (light grey → black) and the new tab page gets a softly blurred version of your wallpaper, **pre-rendered once**, so there is no live blur and no extra RAM/CPU
- bookmarks toolbar shows icons only, centered; folders keep a one-letter label
- optional **graphite mode**: monochrome icons as dark tiles with light symbols (like the Dock)
- optional **favorites**: the new tab shows your bookmarks toolbar as a grid of icon tiles
- optional **bookmarks bar at the bottom** of the window
- optional high-resolution icons for your bookmarks (downloaded from the sites themselves)

![Colour mode with favorites on the new tab page](docs/favorites-colour.jpg)
*Favorites on the new tab page, colour mode.*

![Graphite mode with favorites](docs/favorites-graphite.jpg)
*The same page in graphite mode: monochrome icons on dark tiles.*

![Simple mode with the bookmarks bar at the bottom](docs/simple-bottom-bar.jpg)
*Without favorites: centered logo and the bookmarks bar at the bottom of the window.*

Tested with Firefox 162 on macOS. Firefox's internal CSS changes between versions, so a future release may need small selector fixes.

## Install

```sh
git clone https://github.com/Askew137/fox_safari.git
cd fox_safari
./install.sh                      # the basics
./install.sh --graphite on --favorites on --icons --agents      # everything
```

Then **quit Firefox completely (Cmd+Q) and open it again**: the CSS and `user.js` are only read at startup.

Options (see `./install.sh --help`):

| Option | What it does |
|---|---|
| `--graphite on\|off` | monochrome icons on dark tiles |
| `--favorites on\|off` | new tab shows your toolbar bookmarks as icon tiles |
| `--bookmarks-bottom on\|off` | bookmarks toolbar at the bottom of the window |
| `--hide-newtab-search` | remove the search box from the new tab |
| `--icons` | download high-resolution icons for your toolbar bookmarks (needs network) |
| `--agents` | background agents that rebuild the blurred wallpaper and the favorites when they change (see below) |
| `--profile PATH` | other profile than the default one |
| `--newtab-label TEXT` | extra tab title meaning "new tab" (the installer reads your Firefox language itself) |
| `--uninstall` | remove everything again (your old `userChrome.css`, if any, is restored) |

The toggles are saved in `user.js`, so they apply at every start. You can also flip them live in `about:config` (they are plain booleans `userchrome.graphite`, `userchrome.favorites`, `userchrome.bookmarks-bottom`; add them with "+" if missing) until the next restart. Re-run the installer to change the defaults.

The installer touches only `user.js` (its own marked blocks), `chrome/` in your profile and, with `--agents`, `~/Library/LaunchAgents` and `~/.local/share/fox_safari`. Existing `userChrome.css`/`userContent.css` are backed up as `*.bak-<time>`. It also sets the bookmarks toolbar to "always show" (the layout depends on it).

### Optional extra

Install [Adaptive Tab Bar Colour](https://addons.mozilla.org/firefox/addon/adaptive-tab-bar-colour/) so the toolbars follow the colour (here: the darkness) of the page. Without it the toolbars stay a neutral grey.

### The blurred wallpaper

On the new tab page, choose *Customize → Wallpaper → upload your own*. `install.py` (and, with `--agents`, a background agent whenever you change the wallpaper) turns it into `chrome/window-blur.jpg`. Needs the Xcode Command Line Tools (`xcode-select --install`) for `swiftc`. Without a custom wallpaper the toolbars are simply a flat colour.

### Favorites

With `--favorites on` the new tab shows your **bookmarks toolbar** (web links) as tiles; folders stay in the toolbar. The tile list is written to `user.js`, which Firefox reads only at startup, so after you change toolbar bookmarks you need: restart (changes are saved) → `python3 tools/foxsync.py --pinned` (or let the agent do it) → restart again. Folders are best named in full (e.g. `Games`): the toolbar shows only their first letter, the new tab shows the whole name.

### Background agents (`--agents`)

Two launchd agents (`local.foxsafari.blur`, `local.foxsafari.sync`) run only when the wallpaper or your bookmarks change. macOS protects the Firefox profile folder from background jobs, so they start through a tiny launcher you must allow **once**: *System Settings → Privacy & Security → Full Disk Access → + → press Cmd+Shift+G → `~/.local/share/fox_safari/ff-run`*. Without this the logs (`~/Library/Logs/local.foxsafari.*.log`) show `Operation not permitted`. You can also skip the agents and run `tools/foxsync.py` / `tools/make-window-blur.sh` by hand.

### Notes

- Hi-res icons come from each site's `apple-touch-icon` / SVG; sites that block scripts or have none keep Firefox's normal favicon. The tool contacts only your bookmarked sites (nothing is sent anywhere else). Drop your own icon in `chrome/icons/` and add it to `icons/icons.json` (`{"host": {"file": "x.png", "title": "...", "dark": false}}`), then run `tools/foxsync.py`.
- In full screen, macOS shows its own title bar strip when the pointer reaches the top; that is the system, not Firefox, and no CSS can change it. *System Settings → Control Center → Automatically hide and show the menu bar → Never* helps.
- The new tab is recognised by its localized tab title. If your language is not detected, pass `--newtab-label "Your title"`.

### Layout of the repository

```
install.py / install.sh     installer (and --uninstall)
chrome/userChrome.css       browser UI theme
chrome/userContent.css      new tab page theme
tools/foxsync.py            favorites + icon sync (reads a copy of places.sqlite, never writes to it)
tools/make-window-blur.sh   builds window-blur.jpg from your wallpaper  (+ blur.swift)
tools/ff-run.swift          launcher for the background agents
docs/                       screenshots
AGENTS.md                   instructions for an AI coding assistant
```

## Česky (stručně)

Vzhled Firefoxu pro macOS podobný Safari. Instalace: `git clone`, `cd fox_safari`, `./install.sh` (nebo s `--graphite on --favorites on --icons --agents`), pak Firefox úplně ukončit (⌘Q) a spustit znovu. Odinstalace `./install.sh --uninstall`. Podrobnosti výše.

## License

MIT, see `LICENSE`.
