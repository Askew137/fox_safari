#!/bin/zsh
# Makes one softly blurred image from your custom new-tab wallpaper (chrome/window-blur.jpg in the Firefox profile).
# The toolbars at the top and the sidebar only reveal it, so nothing is blurred live (no backdrop-filter).
#
# Usage: make-window-blur.sh [--force] [radius=6] [saturation=0.9] [image width=1280]
#   --force  rebuild even when neither the wallpaper nor the parameters changed
# Profile: $FF_PROFILE, else the default profile from profiles.ini ([Install...] section).
# Wallpaper: newest file in <profile>/wallpaper (where Firefox stores an uploaded custom wallpaper).
# Darkness is set by the CSS (--sf-tint in userChrome.css); this script only blurs. Restart Firefox afterwards.
set -e
HERE="${0:A:h}"
FORCE=0; [ "$1" = "--force" ] && { FORCE=1; shift; }
RADIUS="${1:-6}"; SAT="${2:-0.9}"; WIDTH="${3:-1280}"

ROOT="$HOME/Library/Application Support/Firefox"
PROFILE="${FF_PROFILE:-}"
if [ -z "$PROFILE" ]; then
  REL="$(awk '/^\[Install/{i=1;next} /^\[/{i=0} i&&/^Default=/{sub(/^Default=/,"");print;exit}' "$ROOT/profiles.ini" 2>/dev/null)"
  [ -n "$REL" ] || { echo "Default profile not found in $ROOT/profiles.ini (set FF_PROFILE)"; exit 1; }
  PROFILE="$ROOT/$REL"
fi
[ -d "$PROFILE" ] || { echo "Profile does not exist: $PROFILE"; exit 1; }

WALLPAPER="$(find "$PROFILE/wallpaper" -type f ! -name '.*' -print0 2>/dev/null | xargs -0 ls -t 2>/dev/null | head -1)"
[ -n "$WALLPAPER" ] || { echo "No custom wallpaper in $PROFILE/wallpaper (Firefox's built-in wallpapers are not stored there); keeping the current image."; exit 0; }

OUT="$PROFILE/chrome/window-blur.jpg"; STAMP="$PROFILE/chrome/.window-blur.stamp"
NOW="$WALLPAPER|$(stat -f %m "$WALLPAPER")|$(stat -f %z "$WALLPAPER")|$RADIUS|$SAT|$WIDTH"
if [ $FORCE -eq 0 ] && [ -f "$OUT" ] && [ "$(cat "$STAMP" 2>/dev/null)" = "$NOW" ]; then
  echo "No change ($(basename "$WALLPAPER"))."; exit 0
fi

BIN="$HERE/ff-blur"
if [ ! -x "$BIN" ]; then BIN="${TMPDIR:-/tmp}/ff-blur"; swiftc -O -o "$BIN" "$HERE/blur.swift"; fi
mkdir -p "$PROFILE/chrome"
"$BIN" "$WALLPAPER" "$OUT.tmp" full "$WIDTH" "$RADIUS" 0 "$SAT"
mv "$OUT.tmp" "$OUT"; echo "$NOW" > "$STAMP"
echo "Done: $(basename "$WALLPAPER") -> window-blur.jpg (restart Firefox)"
