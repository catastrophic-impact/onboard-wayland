# Onboard for Wayland (portable AppImage)

A fork of [Onboard](https://github.com/onboard-osk/onboard), the on-screen
keyboard, packaged as a single portable **AppImage** that works on Wayland.

![onb](https://github.com/onboard-osk/onboard/blob/main/onboard.png)

![onb](https://github.com/onboard-osk/onboard/blob/main/Onboard.gif)

## Why

The keyboards built into desktops are inconsistent (some do not appear for
every app), usually lack F-keys and mouse-click buttons, often cannot be moved
or resized, and cannot always be opened by hand. Onboard has all of these. This
fork makes it run as a self-contained download on Wayland desktops.

## Tested on KDE Plasma only

This was developed, tested and used on **KDE Plasma 6 (Wayland)**, including a
touchscreen machine. Typing, the mouse-click buttons (right, middle, double
click, drag), themes, moving/resizing, the floating icon and the settings
window were tried there.

It **may or may not work on GNOME or other desktop environments**. The author
has not tested those. Reports are welcome, but there is no promise of support.

## Using the AppImage

Download `Onboard-<version>-x86_64.AppImage` from the Releases page, then:

    chmod +x Onboard-*-x86_64.AppImage
    ./Onboard-*-x86_64.AppImage

- x86_64 only. If your system lacks FUSE 2, run it with
  `--appimage-extract-and-run`.
- **Portable:** everything is self-contained. Settings and your own themes live
  in an `onboard-data/` folder created next to the AppImage. Nothing is
  written to your home folder or `~/.config`. Move or delete the folder to
  move or reset the settings.
- Add `--debug=info` to see a log in the terminal.
- A fresh start shows a small floating icon (64x64 pixels) when the keyboard is
  hidden. Drag its edges to resize it.

### One-time setup for typing

On Wayland, Onboard types by creating a virtual keyboard through `/dev/uinput`,
which normally only root may use. If that is not available, Onboard asks once
whether to install a small udev rule
(`/etc/udev/rules.d/72-onboard-uinput.rules`). This needs your administrator
password (a normal graphical prompt). Nothing else on the system is changed.
You can also choose "Not now" or "Don't ask again", but typing into other
applications will not work without it. The same device is used to send the
right/middle/double/drag clicks.

## What differs from upstream Onboard

- Portable AppImage build (`packaging/appimage/`) and portable settings
  (`ONBOARD_PORTABLE_DIR`).
- The AppImage runs through XWayland so it can stay out of the way of focus
  without installing window rules or shell extensions into your home.
- Typing and mouse clicks go through uinput; the click buttons also work on a
  touchscreen.
- The chosen theme and layout are remembered even though an AppImage mounts
  itself in a different place at every start.

## Troubleshooting

- Run `./Onboard-*-x86_64.AppImage --debug=info` in a terminal to see what it
  is doing.
- `./Onboard-*-x86_64.AppImage --settings` opens only the settings window, in
  the foreground, and prints any error. If it gets stuck before opening, it
  prints where after 15 seconds.
- To reset everything, move or delete the `onboard-data/` folder next to the
  AppImage.

## Known limits

- The settings window has been seen to stop opening after a lot of use on one
  machine (cause not found yet). Moving `onboard-data/` away fixes it. If you
  hit this, please copy that folder first and open an issue.

- Tested on KDE Plasma only (see above).
- Hover click does not work (it needs mousetweaks, which is not bundled).
- Translations are not bundled.
- Replacing the desktop's own on-screen keyboard is not implemented.

## Building the AppImage

You need [distrobox](https://distrobox.it) (with Podman or Docker), git and an
internet connection. From a checkout of this repository, on the host:

    sh packaging/appimage/build-in-distrobox.sh

This creates an Ubuntu 22.04 box with its own home folder (default
`~/boxes/onboard-wayland-box`), installs all build dependencies (including the
DejaVu font that is bundled into the AppImage) and writes the result to
`dist/Onboard-x86_64.AppImage`. Nothing is installed on your host. Ubuntu
22.04 is used on purpose so the AppImage runs on most current distributions.
Set `BOX_NAME`, `BOX_HOME` or `OUT` to change the box name, its home folder or
the output file name. The script downloads linuxdeploy on first use.

Prefer to do it by hand? Inside an Ubuntu 22.04 container or machine:

    sudo apt-get install -y build-essential pkg-config git ca-certificates curl file \
      libcanberra-dev libdconf-dev libgtk-3-dev libhunspell-dev libxkbfile-dev \
      libxtst-dev libudev-dev libwayland-dev libxkbcommon-dev python3-dev \
      python3-setuptools python3-cairo python3-distutils-extra python3-packaging \
      python3-gi python3-gi-cairo python3-dbus gir1.2-gdkpixbuf-2.0 \
      gir1.2-glib-2.0 gir1.2-gtk-3.0 gir1.2-pango-1.0 \
      gir1.2-ayatanaappindicator3-0.1 gir1.2-atspi-2.0 gir1.2-gtklayershell-0.1 \
      iso-codes librsvg2-common librsvg2-bin libglib2.0-bin xdg-utils hunspell \
      fonts-dejavu-core dconf-gsettings-backend gsettings-desktop-schemas \
      desktop-file-utils shared-mime-info squashfs-tools
    sh packaging/appimage/build.sh      # result in dist/

## License and credits

GPL-3.0-or-later, like Onboard. See [COPYING](COPYING). All credit for Onboard
itself goes to the upstream authors, see [AUTHORS](AUTHORS). This fork only
adds the Wayland/AppImage work. For problems specific to this fork, use this
repository's issues; for Onboard in general see the upstream project.

---

# Upstream Onboard documentation

The text below is from the upstream README and describes building and
installing Onboard from source and as distribution packages.

## Building from Source
Find below short instructions on how to build Onboard straight from this
github repository. If you have improvements to share, get errors or run
into other problems, please let us know. Build instructions for
new distributions are always welcome too.

### !!! First uninstall ALL onboard and mousetweaks packages !!!

## Ubuntu and Debian:
        # Uninstall
        sudo apt purge onboard onboard-common onboard-data
        sudo apt purge mousetweaks

        # Note: It is recommended to build and install Debian packages see below.

        # Install dependencies
        sudo apt install git build-essential python3-packaging python3-dev
        sudo apt install dh-python python3-distutils-extra devscripts pkg-config
        sudo apt install libgtk-3-dev libxtst-dev libxkbfile-dev libdconf-dev libcanberra-dev
        sudo apt install libhunspell-dev libudev-dev
        sudo apt install python3-gi-cairo

        Next step is "Build and Install from Source"

## Arch Linux:
        # Uninstall
        sudo pacman -S mousetweaks
        sudo pacman -S onboard
        
        # Install dependencies
        pacman -S base-devel git python-packaging python-distutils-extra dconf gtk3 \
        libcanberra hunspell python-gobject gsettings-desktop-schemas \
        iso-codes python-cairo librsvg python-dbus dbus-glib

        Next step is "Build and Install from Source"

## Mageia:
        # Install dependencies
        urpmi git gcc-c++ lib64zlib-devel python3-distutils-extra
        urpmi libgtk+3.0-devel libxtst-devel libxkbfile-devel libdconf-devel
        urpmi libhunspell-devel libcanberra-devel libpython3-devel intltool
        # more or less optional, but recommended for full functionality
        urpmi lib64atspi-gir2.0 at-spi2-core-qt python3-dbus qtatspi-plugin

        Next step is "Build and Install from Source"

## Fedora Xfce:
        # Install dependencies
        sudo dnf install python3-distutils-extra dconf-devel intltool
        sudo dnf install libcanberra-devel libxkbfile-devel libXtst-devel
        sudo dnf install hunspell-devel python3-devel intltool gcc-c++ gcc
        sudo dnf install 'pkgconfig(udev)' 'pkgconfig(libudev)'

        Next step is "Build and Install from Source"


## openSUSE Xfce:
        # Install dependencies
        sudo zypper install python3-distutils-extra dconf-devel intltool
        sudo zypper install libcanberra-devel libxkbfile-devel libXtst-devel
        sudo zypper install hunspell-devel python3-devel intltool gcc-c++ gcc
        sudo zypper install 'pkgconfig(udev)' 'pkgconfig(libudev)'

        Next step is "Build and Install from Source"

## FreeBSD (not officially supported)
        See `README.FreeBSD.md` for build instructions.


## Build and Install from Source
        git clone https://github.com/onboard-osk/onboard
        cd onboard
        python3 setup.py clean
        python3 setup.py build
        
        # System-wide installation (requires root access):
        sudo python3 setup.py install

## Uninstall if installed from Source
        # System-wide uninstall (requires root access):
        sudo python3 setup.py uninstall
        
## Build and Install Debian Packages

To build Debian packages from the source, two scripts are available:
- `build_debs.sh`: Creates the `.deb` packages and related metadata.
- `apt_install_debs.sh`: Sets up a local repository and installs the packages on a target system.

---

### Notes
- Both scripts automatically use `sudo` to install dependencies or packages.
- Ensure you have `sudo` privileges and be ready to enter your password when prompted during execution.

---

### Build Debian Packages

The `build_debs.sh` script automates building `.deb` packages and associated metadata in **./build/debs**

#### Steps:
   - Execute:
     ```bash
     /bin/sh ./build_debs.sh
     ```

The Debian packages will be saved in the directory: `/path/to/onboard_sources/build/debs` 

---

### Install the Debian Packages

The `apt_install_debs.sh` script simplifies installing the generated `.deb` packages using a local repository.

#### Steps:
   - If the target system is the build system:
      - Execute:
     ```bash
     /bin/sh ./apt_install_debs.sh
     ```
   - If the target system is not the build system copy this files to a directory on the target:
     - All `build/debs/*.deb` files.
     - The `build/debs/Packages` file.
     - The `apt_install_debs.sh` script.
     - Execute in the directory on the target system:
     ```bash
     /bin/sh ./apt_install_debs.sh
     ```
        
### Uninstall the Debian Packages
   - Execute:
     ```bash
     /bin/sh ./apt_install_debs.sh "remove"
     ```
## Manuals

        # Terminal
        man onboard
        onboard -h
        
        # Interactive
        yelp "help:onboard"
        xdg-open "help:onboard"

        # Onboard
        # Right click on icon in systray -> Help 

        # Change keyboard language layout
        # setxkbmap -layout de
        # or [us|in|ru|...]
        # 
        # ISO (pc105) / ANSI (pc104) examples:
        # setxkbmap -model pc105 -layout de
        # setxkbmap -model pc104 -layout us

## D-Bus interface

The Onboard D-Bus interface allows communication between Onboard and other processes running concurrently on the Linux desktop.

Here the Interface description:
[DBUS.md](https://github.com/onboard-osk/onboard/blob/main/DBUS.md)

## Mousetweaks

This optional package provides mouse accessibility enhancements for the GNOME desktop.
It offers a way to perform clicks without using any physical mouse buttons (Hover Click).
The package is also available in various package managers. However, it is often
not working anymore with onboard. In this case a manual installation from https://github.com/onboard-osk/mousetweaks should help.

## Homepage
https://github.com/onboard-osk/onboard

## Reporting Bugs
https://github.com/onboard-osk/onboard/issues

## License
This program is released under the terms of the GNU General Public License. Please see the file COPYING for details.

---

> **Note (2026-05-23):** The commit history of this repository was rewritten
> using `git-filter-repo` to remove private email addresses from old commits.
> All commit content is unchanged. If you have a local clone, please re-clone:
> `git clone https://github.com/onboard-osk/onboard.git`
