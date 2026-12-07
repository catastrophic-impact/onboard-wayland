#!/bin/sh
# Build a portable Onboard AppImage from scratch, using a distrobox.
#
# Run this on the host (not inside a container). It
#   1. creates an Ubuntu 22.04 distrobox with its own home folder (once),
#   2. installs every build dependency inside it,
#   3. builds the AppImage into dist/.
# Nothing is installed on the host. Ubuntu 22.04 is used on purpose: the
# AppImage then runs on most current distributions.
#
# Optional environment variables:
#   BOX_NAME  name of the distrobox       (default: onboard-wayland-box)
#   BOX_HOME  home folder of the distrobox (default: ~/boxes/$BOX_NAME)
#   OUT       file name of the result      (default: Onboard-x86_64.AppImage)
set -eu

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
BOX_NAME="${BOX_NAME:-onboard-wayland-box}"
BOX_HOME="${BOX_HOME:-$HOME/boxes/$BOX_NAME}"
OUT="${OUT:-Onboard-x86_64.AppImage}"
IMAGE="docker.io/library/ubuntu:22.04"

if [ "$(uname -m)" != "x86_64" ]; then
    echo "error: the AppImage build only supports x86_64." >&2
    exit 1
fi
if [ -f /run/.containerenv ] || [ -f /.dockerenv ]; then
    echo "error: run this on the host, not inside a container." >&2
    exit 1
fi
if ! command -v distrobox >/dev/null 2>&1; then
    echo "error: distrobox is not installed (https://distrobox.it)." >&2
    exit 1
fi
if [ ! -d "$ROOT/.git" ]; then
    echo "error: $ROOT is not a git checkout; the build needs one." >&2
    exit 1
fi

if ! distrobox list 2>/dev/null | awk -F'|' 'NR>1 {gsub(/ /,"",$2); print $2}' \
        | grep -qx "$BOX_NAME"; then
    echo "==> Creating distrobox '$BOX_NAME' (home: $BOX_HOME)"
    mkdir -p "$BOX_HOME"
    distrobox create --yes --name "$BOX_NAME" --image "$IMAGE" --home "$BOX_HOME"
fi

echo "==> Building in '$BOX_NAME' (the first start of a new box takes a few minutes)"
# The inner script runs inside the box; ROOT and OUT are passed as arguments.
distrobox enter "$BOX_NAME" -- sh -eu -c '
ROOT="$1"; OUT="$2"
export DEBIAN_FRONTEND=noninteractive

echo "==> Installing build dependencies"
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
    build-essential pkg-config git ca-certificates curl file \
    libcanberra-dev libdconf-dev libgtk-3-dev libhunspell-dev libxkbfile-dev \
    libxtst-dev libudev-dev libwayland-dev libxkbcommon-dev \
    python3-dev python3-setuptools python3-cairo python3-distutils-extra \
    python3-packaging python3-gi python3-gi-cairo python3-dbus \
    gir1.2-gdkpixbuf-2.0 gir1.2-glib-2.0 gir1.2-gtk-3.0 gir1.2-pango-1.0 \
    gir1.2-ayatanaappindicator3-0.1 gir1.2-atspi-2.0 gir1.2-gtklayershell-0.1 \
    iso-codes librsvg2-common librsvg2-bin libglib2.0-bin xdg-utils hunspell \
    fonts-dejavu-core dconf-gsettings-backend gsettings-desktop-schemas \
    desktop-file-utils shared-mime-info squashfs-tools

echo "==> Building the AppImage"
cd "$ROOT"
OUT="$OUT" sh packaging/appimage/build.sh
' sh "$ROOT" "$OUT"

echo
echo "Done: $ROOT/dist/$OUT"
echo "Run it with:  chmod +x dist/$OUT && ./dist/$OUT"
