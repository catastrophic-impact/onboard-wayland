#!/bin/sh
# Build dist/Onboard-x86_64.AppImage. Run inside the Ubuntu 22.04 build box.
set -eu
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
TOOLS="$HOME/tools/linuxdeploy"
LD="$TOOLS/linuxdeploy-x86_64.AppImage"
ARCHLIB=/usr/lib/x86_64-linux-gnu
APPDIR="$ROOT/build/AppDir"
PYV=python3.10

if [ ! -x "$LD" ]; then
    mkdir -p "$TOOLS"
    curl -fL -o "$LD" https://github.com/linuxdeploy/linuxdeploy/releases/download/continuous/linuxdeploy-x86_64.AppImage
    chmod +x "$LD"
fi

mkdir -p build
python3 setup.py build > build/build.log 2>&1 || { tail -20 build/build.log; exit 1; }

rm -rf "$APPDIR"
APP="$APPDIR/opt/onboard"
U="$APPDIR/usr"
mkdir -p "$APP" "$U/bin" "$U/lib/python3/dist-packages" "$U/lib/girepository-1.0" \
    "$U/lib/gio/modules" "$U/lib/gdk-pixbuf/loaders" "$U/share/onboard-schemas" \
    "$U/share/glib-2.0/schemas" "$U/share/fonts-bundled" "$ROOT/dist"

# Onboard, laid out like the source tree so it finds its data itself.
git ls-files -z -co --exclude-standard Onboard data layouts themes icons sounds models emojione scripts \
    onboard onboard-settings '*.ui' settings_ui.py COPYING COPYING.GPL3 COPYING.BSD3 AUTHORS \
    | xargs -0 cp --parents -t "$APP"
for so in build/lib.*/Onboard/osk.*.so build/lib.*/Onboard/pypredict/lm.*.so; do
    cp "$so" "$APP/${so#build/lib.*/}"
done
rm -rf "$APP/Onboard/test" "$APP/Onboard/pypredict/test"

# Python runtime
cp "/usr/bin/$PYV" "$U/bin/python3"
cp -r "/usr/lib/$PYV" "$U/lib/"
rm -rf "$U/lib/$PYV/test" "$U/lib/$PYV/ensurepip" "$U/lib/$PYV/idlelib" "$U/lib/$PYV"/config-*
for m in gi cairo dbus packaging pyparsing.py; do
    cp -r "/usr/lib/python3/dist-packages/$m" "$U/lib/python3/dist-packages/"
done
cp /usr/lib/python3/dist-packages/_dbus*.so "$U/lib/python3/dist-packages/"
find "$APPDIR" -name __pycache__ -prune -exec rm -rf {} +

# Introspection data, GIO and pixbuf modules, schemas, font
cp $ARCHLIB/girepository-1.0/*.typelib "$U/lib/girepository-1.0/"
cp /usr/lib/girepository-1.0/*.typelib "$U/lib/girepository-1.0/" 2>/dev/null || true
cp $ARCHLIB/gio/modules/libdconfsettings.so "$U/lib/gio/modules/"
cp $ARCHLIB/gdk-pixbuf-2.0/2.10.0/loaders/*.so "$U/lib/gdk-pixbuf/loaders/"
$ARCHLIB/gdk-pixbuf-2.0/gdk-pixbuf-query-loaders "$U"/lib/gdk-pixbuf/loaders/*.so \
    | sed "s|$APPDIR|@APPDIR@|g" > "$U/lib/gdk-pixbuf/loaders.cache.in"
cp data/org.onboard.gschema.xml "$U/share/onboard-schemas/"
glib-compile-schemas "$U/share/onboard-schemas"
cp /usr/share/glib-2.0/schemas/org.gnome.desktop.*.xml /usr/share/glib-2.0/schemas/org.gtk.*.xml \
    "$U/share/glib-2.0/schemas/"
glib-compile-schemas "$U/share/glib-2.0/schemas"
cp /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf \
    "$U/share/fonts-bundled/"
cp /usr/share/doc/fonts-dejavu-core/copyright "$U/share/fonts-bundled/DejaVu-LICENSE"

cat > build/onboard.desktop <<EOF
[Desktop Entry]
Type=Application
Name=Onboard
Exec=onboard
Icon=onboard
Categories=Utility;Accessibility;
EOF
ICON="$(find icons -name 'onboard.svg' | head -1)"

# Libraries that are only loaded at run time (through introspection or ctypes).
libs=""
for l in gtk-3.so.0 gdk-3.so.0 girepository-1.0.so.1 rsvg-2.so.2 gtk-layer-shell.so.0 \
         ayatana-appindicator3.so.1 atspi.so.0 pangocairo-1.0.so.0 canberra.so.0; do
    libs="$libs --library $ARCHLIB/lib$l"
done

# the current appimagetool wants a top level PNG icon and .DirIcon
convert -background none -resize 256x256 "$ICON" "$APPDIR/onboard.png"
cp "$APPDIR/onboard.png" "$APPDIR/.DirIcon"

cd "$ROOT/dist"
APPIMAGE_EXTRACT_AND_RUN=1 NO_STRIP=1 LDAI_OUTPUT="${OUT:-Onboard-x86_64.AppImage}" "$LD" --appdir "$APPDIR" \
    --executable /usr/bin/hunspell $libs \
    --deploy-deps-only "$U/bin/python3" \
    --deploy-deps-only "$U/lib/$PYV/lib-dynload" \
    --deploy-deps-only "$U/lib/python3/dist-packages" \
    --deploy-deps-only "$U/lib/gio/modules" \
    --deploy-deps-only "$U/lib/gdk-pixbuf/loaders" \
    --deploy-deps-only "$APP/Onboard" \
    --deploy-deps-only "$APP/Onboard/pypredict" \
    --desktop-file "$ROOT/build/onboard.desktop" --icon-file "$ROOT/$ICON" \
    --custom-apprun "$ROOT/packaging/appimage/AppRun" \
    --output appimage > "$ROOT/build/linuxdeploy.log" 2>&1 || { tail -30 "$ROOT/build/linuxdeploy.log"; exit 1; }
ls -lh "$ROOT/dist/${OUT:-Onboard-x86_64.AppImage}"
