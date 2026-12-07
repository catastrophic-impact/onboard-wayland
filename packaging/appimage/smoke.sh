#!/bin/sh
# Run the AppImage under Xvfb + private D-Bus with an empty HOME.
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
T=$(mktemp -d); mkdir -p $T/home $T/app $T/run; chmod 700 $T/run
cp $ROOT/dist/Onboard-x86_64.AppImage $T/app/
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 HOME=$T/home XDG_RUNTIME_DIR=$T/run XDG_CURRENT_DESKTOP=KDE \
  APPIMAGE_EXTRACT_AND_RUN=1 xvfb-run -a -s '-screen 0 1280x800x24' dbus-run-session -- sh -c "
  timeout -s INT 20 $T/app/Onboard-x86_64.AppImage --debug=info > $T/log 2>&1 &
  sleep 15; import -window root $ROOT/build/shot.png
  xwininfo -root -tree | grep -i onboard | head -5
  wait" > $T/out 2>&1
echo "--- windows"; grep -iv dbus-daemon $T/out | head -8
echo "--- log problems"; grep -nE 'ERROR|WARNING|Traceback|Error:|cannot|failed' $T/log | cut -c1-200 | head -30
echo "--- key synth / display"; grep -E 'key-synth|Display server|XWayland' $T/log | cut -c1-160
echo "--- next to AppImage"; (cd $T/app && find . -maxdepth 4 | head -20)
echo "--- written to HOME"; (cd $T/home && find . -mindepth 1 | head -20)
rm -rf $T
