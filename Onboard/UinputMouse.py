# -*- coding: UTF-8 -*-
#
# This file is part of Onboard.
#
# Onboard is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.

"""
Virtual absolute mouse on /dev/uinput. XTest clicks only reach X11 windows
on some compositors; clicks from this device reach every window.
"""

import os
import fcntl
import struct
import time

_UI_SET_EVBIT = 0x40045564
_UI_SET_KEYBIT = 0x40045565
_UI_SET_ABSBIT = 0x40045567
_UI_DEV_CREATE = 0x5501
_UI_DEV_DESTROY = 0x5502
_EV_SYN, _EV_KEY, _EV_ABS = 0, 1, 3
_BUTTONS = {1: 0x110, 2: 0x112, 3: 0x111}   # X button -> BTN_LEFT/MIDDLE/RIGHT


class UinputMouse:

    def __init__(self, width, height):
        """ Raises OSError when /dev/uinput cannot be opened. """
        self._fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
        try:
            for ev in (_EV_KEY, _EV_ABS):
                fcntl.ioctl(self._fd, _UI_SET_EVBIT, ev)
            for code in _BUTTONS.values():
                fcntl.ioctl(self._fd, _UI_SET_KEYBIT, code)
            for axis in (0, 1):
                fcntl.ioctl(self._fd, _UI_SET_ABSBIT, axis)
            absmax = [0] * 64
            absmax[0], absmax[1] = width - 1, height - 1
            data = b"Onboard click simulator".ljust(80, b"\0")
            data += struct.pack("<HHHH", 3, 1, 1, 1) + struct.pack("<I", 0)
            data += struct.pack("<64i", *absmax)
            data += struct.pack("<64i", *([0] * 64)) * 3
            os.write(self._fd, data)
            fcntl.ioctl(self._fd, _UI_DEV_CREATE)
        except OSError:
            os.close(self._fd)
            self._fd = None
            raise
        self._ready_time = time.time() + 1.0   # compositor needs a moment

    def is_ready(self):
        return self._fd is not None and time.time() >= self._ready_time

    def _event(self, etype, code, value):
        os.write(self._fd, struct.pack("llHHi", 0, 0, etype, code, value))

    def move(self, x, y):
        self._event(_EV_ABS, 0, x)
        self._event(_EV_ABS, 1, y)
        self._event(_EV_SYN, 0, 0)

    def button(self, button, down):
        self._event(_EV_KEY, _BUTTONS[button], 1 if down else 0)
        self._event(_EV_SYN, 0, 0)

    def close(self):
        if self._fd is not None:
            try:
                fcntl.ioctl(self._fd, _UI_DEV_DESTROY)
            finally:
                os.close(self._fd)
                self._fd = None
