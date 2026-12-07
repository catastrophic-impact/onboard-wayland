# -*- coding: UTF-8 -*-
#
# This file is part of Onboard.
#
# Onboard is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.

"""
Click simulator for XWayland. XInput never reports clicks on native Wayland
windows, so while a click type is armed a transparent full screen window
catches the next tap, gets out of the way and replays it with XTest.
"""

import logging
import time

import cairo
from gi.repository import Gtk, Gdk, GLib

from Onboard.ClickSimulator import ClickSimulator
from Onboard.UinputMouse import UinputMouse
import Onboard.osk as osk

_logger = logging.getLogger("ClickOverlay")

# time for the compositor to remove the overlay before replaying (ms)
REPLAY_DELAY = 150


class CSOverlay(ClickSimulator):

    def __init__(self, keyboard):
        ClickSimulator.__init__(self)
        self._keyboard = keyboard
        self._osk_cm = osk.ClickMapper()
        self._overlay = None
        self._replay_id = 0
        self._points = []
        self._button = self.PRIMARY_BUTTON
        self._click_type = self.CLICK_TYPE_SINGLE
        self._click_done_notify_callbacks = []
        self._mouse = None

    def cleanup(self):
        self.end_mapping()
        if self._mouse:
            self._mouse.close()
            self._mouse = None
        self._click_done_notify_callbacks = []

    def is_valid(self):
        return True

    def supports_click_params(self, button, click_type):
        return True

    def map_primary_click(self, event_source, button, click_type):
        self.end_mapping()
        if event_source and (button != self.PRIMARY_BUTTON or
                             click_type != self.CLICK_TYPE_SINGLE):
            self._button = button
            self._click_type = click_type
            self._show_overlay(event_source.get_toplevel())

    def end_mapping(self):
        if self._replay_id:
            GLib.source_remove(self._replay_id)
            self._replay_id = 0
        self._destroy_overlay()
        self._points = []
        self._button = self.PRIMARY_BUTTON
        self._click_type = self.CLICK_TYPE_SINGLE

    def is_mapping_active(self):
        return bool(self._overlay or self._replay_id)

    def get_click_button(self):
        return self._button

    def get_click_type(self):
        return self._click_type

    def state_notify_add(self, callback):
        self._click_done_notify_callbacks.append(callback)

    def end_mapped_click(self):
        if self.is_mapping_active():
            self.end_mapping()
            self._keyboard.release_latched_sticky_keys()
            for callback in self._click_done_notify_callbacks:
                callback(None)

    def set_exclusion_rects(self, rects):
        pass  # the whole keyboard window is cut out of the overlay

    def _show_overlay(self, keyboard_window):
        screen = Gdk.Screen.get_default()
        width, height = screen.get_width(), screen.get_height()

        # override-redirect: covers everything and never takes focus
        window = Gtk.Window(type=Gtk.WindowType.POPUP)
        visual = screen.get_rgba_visual()
        if visual:
            window.set_visual(visual)
        window.set_app_paintable(True)
        window.move(0, 0)
        window.resize(width, height)
        window.add_events(Gdk.EventMask.BUTTON_PRESS_MASK |
                          Gdk.EventMask.BUTTON_RELEASE_MASK |
                          Gdk.EventMask.TOUCH_MASK)
        window.connect("button-press-event", self._on_press)
        window.connect("touch-event", self._on_touch)
        window.connect("draw", self._on_draw)
        window.connect("button-release-event", self._on_release)

        region = cairo.Region(cairo.RectangleInt(0, 0, width, height))
        gdk_window = keyboard_window and keyboard_window.get_window()
        if gdk_window:
            r = gdk_window.get_frame_extents()
            region.subtract(cairo.Region(
                cairo.RectangleInt(r.x, r.y, r.width, r.height)))
        window.input_shape_combine_region(region)

        window.show()
        self._overlay = window
        self._open_mouse(width, height)
        _logger.info("waiting for the tap, button {} type {}"
                     .format(self._button, self._click_type))

    def _open_mouse(self, width, height):
        # Created early: the compositor needs a moment to see the device.
        if self._mouse is None:
            try:
                self._mouse = UinputMouse(width, height)
                _logger.info("using a uinput mouse for replayed clicks")
            except OSError as ex:
                _logger.info("no uinput mouse ({}), using XTest".format(ex))

    def _destroy_overlay(self):
        if self._overlay:
            self._overlay.destroy()
            self._overlay = None
            Gdk.Display.get_default().sync()

    def _on_draw(self, window, cr):
        # faint tint so it is visible that a click is pending
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0.08)
        cr.paint()
        return True

    def _on_press(self, window, event):
        _logger.info("overlay button press {} at {},{}"
                     .format(event.button, event.x_root, event.y_root))
        return True

    def _on_touch(self, window, event):
        _logger.info("overlay touch event type {} at {},{}"
                     .format(event.type, event.x_root, event.y_root))
        if event.type == Gdk.EventType.TOUCH_END:
            self._add_point(window, event)
        return True

    def _on_release(self, window, event):
        _logger.info("overlay button release {} at {},{}"
                     .format(event.button, event.x_root, event.y_root))
        self._add_point(window, event)
        return True

    def _add_point(self, window, event):
        scale = window.get_scale_factor()
        self._points.append((int(event.x_root * scale),
                             int(event.y_root * scale)))
        # a drag needs two taps: start and end
        needed = 2 if self._click_type == self.CLICK_TYPE_DRAG else 1
        if len(self._points) >= needed:
            self._destroy_overlay()
            self._replay_id = GLib.timeout_add(REPLAY_DELAY, self._replay)

    def _replay(self):
        self._replay_id = 0
        button = self._button
        motion = self._osk_cm.generate_motion_event
        click = self._osk_cm.generate_button_event
        _logger.info("replaying button {} type {} at {}"
                     .format(button, self._click_type, self._points))

        mouse = self._mouse if self._mouse and self._mouse.is_ready() \
            else None
        if mouse:
            screen = Gdk.Screen.get_default()
            sx, sy = screen.get_width(), screen.get_height()

            def motion(x, y):
                mouse.move(min(max(x, 0), sx - 1), min(max(y, 0), sy - 1))
                time.sleep(0.1)

            def click(button, down, delay):
                mouse.button(button, down)
                time.sleep(delay / 1000.0)

        motion(*self._points[0])
        self._keyboard.maybe_send_alt_press(None, button, 0)
        click(button, True, 50)
        if self._click_type == self.CLICK_TYPE_DRAG:
            Gdk.Display.get_default().sync()
            motion(*self._points[1])
            click(button, False, 100)
        else:
            click(button, False, 50)
            if self._click_type == self.CLICK_TYPE_DOUBLE:
                click(button, True, 50)
                click(button, False, 50)
        self._keyboard.maybe_send_alt_release(None, button, 0)
        Gdk.Display.get_default().sync()

        self.end_mapped_click()
        self.end_mapping()
        return False
