# -*- coding: UTF-8 -*-
#
# This file is part of Onboard.
#
# Onboard is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.

"""
One-time setup of /dev/uinput access. On Wayland, typing into other
applications needs a virtual keyboard (uinput), which normally only root may
open. After asking the user, a udev rule is installed with pkexec.
"""

import os
import shutil
import subprocess
import tempfile
import logging

from gi.repository import Gtk, GLib

_logger = logging.getLogger("UinputSetup")

RULE_NAME = "72-onboard-uinput.rules"
RULE_DEST = "/etc/udev/rules.d/" + RULE_NAME

# runs as root; $1 is a copy of the rule that root can read
_SCRIPT = (
    'install -m 644 "$1" ' + RULE_DEST +
    ' && { modprobe uinput || true; }'
    ' && udevadm control --reload-rules'
    ' && udevadm trigger --subsystem-match=misc --sysname-match=uinput'
    ' && udevadm settle')

_MESSAGE = (
    "Onboard cannot type into other applications yet.\n\n"
    "On Wayland it needs permission to use a virtual keyboard "
    "(/dev/uinput). This one-time setup installs a small udev rule "
    "({}) and needs your administrator password.\n\n"
    "Nothing else on the system is changed.".format(RULE_DEST))


def uinput_usable():
    return os.access("/dev/uinput", os.W_OK)


def _rule_source():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, "data", RULE_NAME)


def _declined_marker(user_dir):
    return os.path.join(user_dir, "uinput-setup-declined")


def offer_setup(user_dir, done_callback):
    """
    Ask the user once whether to set up uinput access and, if agreed, run the
    setup. done_callback(success) is called after a successful setup so the
    caller can pick the key synthesizer again.
    """
    if uinput_usable() or os.path.exists(_declined_marker(user_dir)):
        return
    if not os.path.exists(_rule_source()):
        _logger.warning("udev rule {} not found".format(_rule_source()))
        return

    dialog = Gtk.MessageDialog(
        message_type=Gtk.MessageType.QUESTION,
        text="Allow Onboard to type into other applications?")
    dialog.format_secondary_text(_MESSAGE)
    dialog.add_button("Not now", Gtk.ResponseType.CANCEL)
    dialog.add_button("Don't ask again", Gtk.ResponseType.REJECT)
    dialog.add_button("Set up", Gtk.ResponseType.ACCEPT)
    dialog.set_keep_above(True)
    dialog.set_accept_focus(False)

    def on_response(dlg, response):
        dlg.destroy()
        if response == Gtk.ResponseType.ACCEPT:
            _run_setup(done_callback)
        elif response == Gtk.ResponseType.REJECT:
            try:
                os.makedirs(user_dir, exist_ok=True)
                open(_declined_marker(user_dir), "w").close()
            except OSError as ex:
                _logger.warning("cannot remember choice: {}".format(ex))

    dialog.connect("response", on_response)
    dialog.show()


def _run_setup(done_callback):
    # root cannot read the AppImage's FUSE mount: pass a plain copy
    tmp_dir = tempfile.mkdtemp(prefix="onboard-udev-")
    rule = os.path.join(tmp_dir, RULE_NAME)
    shutil.copyfile(_rule_source(), rule)
    os.chmod(tmp_dir, 0o755)
    os.chmod(rule, 0o644)

    # system tools must not see the AppImage's bundled libraries
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("LD_", "PYTHON", "GI_", "GIO_", "GTK", "GDK"))}
    env["PATH"] = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

    try:
        proc = subprocess.Popen(["pkexec", "sh", "-c", _SCRIPT, "sh", rule],
                                env=env)
    except OSError as ex:
        _logger.warning("cannot run pkexec: {}".format(ex))
        shutil.rmtree(tmp_dir, ignore_errors=True)
        return

    def on_exit(pid, status):
        shutil.rmtree(tmp_dir, ignore_errors=True)
        ok = os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0
        _logger.info("uinput setup {}".format("done" if ok else
                                              "failed or cancelled"))
        if ok:
            # give udev a moment to apply the access rights
            GLib.timeout_add(500, lambda: (done_callback(True), False)[1])

    GLib.child_watch_add(GLib.PRIORITY_DEFAULT, proc.pid, on_exit)
