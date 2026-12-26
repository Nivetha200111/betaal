#!/bin/sh
# Redraws the icon and splash pictures from icon.html. Needs a Mac with Google Chrome.
set -e
cd "$(dirname "$0")"
chrome="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
res="../android/app/src/main/res"
big=$(mktemp -d)
for layer in back front whole splash hanging; do
  "$chrome" --headless=new --disable-gpu --hide-scrollbars --allow-file-access-from-files --user-data-dir="$big/$layer" \
    --default-background-color=00000000 --force-device-scale-factor=1 --window-size=1152,1152 --virtual-time-budget=3000 \
    --screenshot="$big/$layer.png" "file://$PWD/icon.html?layer=$layer" >/dev/null 2>&1
done
size() { # layer pixels file
  mkdir -p "$(dirname "$3")"
  sips -z "$2" "$2" "$big/$1.png" --out "$3" >/dev/null
}
while read -r name icon layer; do
  size whole "$icon" "$res/mipmap-$name/ic_launcher.png"
  size back "$layer" "$res/mipmap-$name/ic_back.png"
  size front "$layer" "$res/mipmap-$name/ic_front.png"
done <<SIZES
mdpi 48 108
hdpi 72 162
xhdpi 96 216
xxhdpi 144 324
xxxhdpi 192 432
SIZES
size splash 1152 "$res/drawable-xxxhdpi/splash.png"
size splash 576 "$res/drawable-xhdpi/splash.png"
size splash 864 ../assets/road.png
size hanging 864 ../assets/betaal.png
