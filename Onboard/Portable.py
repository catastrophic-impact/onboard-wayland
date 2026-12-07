# -*- coding: UTF-8 -*-
#
# This file is part of Onboard.
#
# Onboard is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.

"""
Portable mode: keep Onboard's settings and user files in one folder,
named by the environment variable ONBOARD_PORTABLE_DIR. Child processes
(e.g. the settings dialog) inherit the variable.
"""

import os

ENV_VAR = "ONBOARD_PORTABLE_DIR"

_backend = None


def get_dir():
    """ Portable folder or None when not running portable. """
    path = os.environ.get(ENV_VAR)
    if path and os.path.isabs(path):
        return path
    return None


def new_settings(schema):
    """
    Gio.Settings for the given schema. Onboard's own schemas are stored in
    a keyfile inside the portable folder; desktop schemas stay untouched.
    """
    from gi.repository import Gio

    path = get_dir()
    if not path or \
       not (schema == "org.onboard" or schema.startswith("org.onboard.")):
        return Gio.Settings.new(schema)

    global _backend
    if _backend is None:
        config_dir = os.path.join(path, "config")
        os.makedirs(config_dir, mode=0o700, exist_ok=True)
        _backend = Gio.keyfile_settings_backend_new(
            os.path.join(config_dir, "settings.ini"),
            "/org/onboard/", "onboard")
    return Gio.Settings.new_with_backend(schema, _backend)
