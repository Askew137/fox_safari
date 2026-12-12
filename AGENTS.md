# Instructions for an AI assistant (Claude Code, Codex, …)

Goal: install or modify the *fox_safari* Firefox theme on this Mac. The user normally only wants step 1.

## Install

1. Run `./install.sh` from the repository root. Choices that need no questions: add `--icons` (downloads icons, needs network). Ask the user before adding `--agents` (background launchd jobs) or `--favorites on` / `--graphite on` / `--bookmarks-bottom on` (they change how Firefox looks).
2. Tell the user to quit Firefox completely (Cmd+Q) and open it again. Do **not** quit or kill their Firefox yourself, and do not edit `prefs.js`, `places.sqlite` or anything else in the profile while Firefox is running: Firefox rewrites those files.
3. If `--agents` was used, the user must add `~/.local/share/fox_safari/ff-run` under System Settings → Privacy & Security → Full Disk Access. You cannot do this for them.

`./install.sh --uninstall` reverts everything. The installer is idempotent and keeps previously chosen toggles.

## Rules for changes

- The profile is found automatically (`tools/foxsync.py: find_profile`, `[Install…]` section of `profiles.ini`); override with `--profile` or `FF_PROFILE`.
- Edit `chrome/*.css` in the repository, not the copies in the profile, then re-run `./install.sh` (the installer renders the files, e.g. it expands the new-tab title to the user's language, and `tools/foxsync.py` regenerates the marked `BEGIN/END` blocks: never edit those by hand).
- CSS and `user.js` are read only at Firefox startup. `@media -moz-pref("…")` blocks react live.
- Test CSS changes on a **copy** of the profile with a separate headless Firefox (e.g. `firefox --headless --profile <copy> --marionette`), never by changing the user's live profile. Stop only instances you started.
- Do not commit personal data: wallpapers, `window-blur.jpg`, bookmark lists, `chrome/icons/`, backups. `.gitignore` covers these.
