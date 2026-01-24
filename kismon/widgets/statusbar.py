"""
Kismon Status Bar - Shows server/GPS status indicators and datasource count

Copyright (c) 2010-2019, Patrick Salecker
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

    * Redistributions of source code must retain the above copyright notice,
      this list of conditions and the following disclaimer.
    * Redistributions in binary form must reproduce the above copyright notice,
      this list of conditions and the following disclaimer in
      the documentation and/or other materials provided with the distribution.
    * Neither the name of the author nor the names of its
      contributors may be used to endorse or promote products derived
      from this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO,
THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS
BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY,
OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
POSSIBILITY OF SUCH DAMAGE.
"""

import time
from gi.repository import Gtk
from gi.repository import Gdk
from gi.repository import GObject
from gi.repository import Pango
import cairo

import kismon.utils as utils


class StatusIndicator(Gtk.DrawingArea):
    """A colored circle indicator (red/yellow/green)"""

    COLORS = {
        'red': (0.8, 0.2, 0.2),
        'yellow': (0.9, 0.8, 0.2),
        'green': (0.2, 0.8, 0.2),
        'gray': (0.5, 0.5, 0.5),
    }

    def __init__(self, size=16):
        super().__init__()
        self.size = size
        self.color = 'gray'
        self.set_size_request(size, size)
        self.connect('draw', self.on_draw)

    def on_draw(self, widget, cr):
        """Draw the colored circle"""
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()

        center_x = width / 2
        center_y = height / 2
        radius = min(width, height) / 2 - 2

        # Draw circle
        r, g, b = self.COLORS.get(self.color, self.COLORS['gray'])
        cr.set_source_rgb(r, g, b)
        cr.arc(center_x, center_y, radius, 0, 2 * 3.14159)
        cr.fill()

        # Draw border
        cr.set_source_rgb(0.3, 0.3, 0.3)
        cr.set_line_width(1)
        cr.arc(center_x, center_y, radius, 0, 2 * 3.14159)
        cr.stroke()

        return False

    def set_status(self, color):
        """Set the indicator color"""
        if color in self.COLORS:
            self.color = color
            self.queue_draw()


class ServerIndicator(Gtk.EventBox):
    """Server status indicator with label - clickable to toggle connection"""

    def __init__(self, server_id, name=None):
        super().__init__()
        self.server_id = server_id
        self.server_name = name or ""
        self.full_name = name or ("Server %d" % (server_id + 1))
        self.is_connected = False
        self.on_click_callback = None  # Callback for click events

        # Inner box for indicator and label
        self.box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        self.add(self.box)

        self.indicator = StatusIndicator(size=14)
        self.indicator.set_status('gray')  # Start not connected
        self.box.pack_start(self.indicator, False, False, 0)

        # Display custom name (truncated to 4 chars) or fallback to S1, S2, etc.
        display_name = self._get_display_name()
        self.label = Gtk.Label(label=display_name)
        self.label.set_tooltip_text("%s: Not connected (click to connect)" % self.full_name)
        self.box.pack_start(self.label, False, False, 0)

        # Make clickable with hand cursor
        self.set_events(self.get_events() | Gdk.EventMask.BUTTON_PRESS_MASK)
        self.connect("button-press-event", self._on_click)
        self.connect("realize", self._on_realize)

    def _on_realize(self, widget):
        """Set hand cursor when widget is realized"""
        window = self.get_window()
        if window:
            cursor = Gdk.Cursor.new_from_name(self.get_display(), "pointer")
            window.set_cursor(cursor)

    def _on_click(self, widget, event):
        """Handle click event"""
        if event.button == 1 and self.on_click_callback:  # Left click
            self.on_click_callback(self.server_id, self.is_connected)
        return True

    def set_click_callback(self, callback):
        """Set callback for click events: callback(server_id, is_connected)"""
        self.on_click_callback = callback

    def _get_display_name(self):
        """Get the display name (truncated to 4 characters)"""
        if self.server_name:
            return self.server_name[:4]
        return "S%d" % (self.server_id + 1)

    def set_name(self, name):
        """Update the server name"""
        self.server_name = name or ""
        self.full_name = name or ("Server %d" % (self.server_id + 1))
        self.label.set_text(self._get_display_name())

    def set_status(self, status, tooltip=None):
        """Set server status (red/yellow/green)"""
        self.indicator.set_status(status)
        self.is_connected = (status == 'green')
        # Add click hint to tooltip
        if tooltip:
            action = "disconnect" if self.is_connected else "connect"
            full_tooltip = "%s (click to %s)" % (tooltip, action)
            self.label.set_tooltip_text(full_tooltip)
            self.indicator.set_tooltip_text(full_tooltip)
            self.set_tooltip_text(full_tooltip)


class BellIcon(Gtk.DrawingArea):
    """A bell icon that can be gray or red"""

    def __init__(self, size=18):
        super().__init__()
        self.size = size
        self.active = False  # False = gray, True = red
        self.set_size_request(size, size)
        self.connect('draw', self.on_draw)

    def on_draw(self, widget, cr):
        """Draw the bell icon"""
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        scale = min(width, height) / 20.0

        # Set color based on active state
        if self.active:
            cr.set_source_rgb(0.9, 0.2, 0.2)  # Red
        else:
            cr.set_source_rgb(0.5, 0.5, 0.5)  # Gray

        # Draw bell shape (scaled)
        cx = width / 2
        cy = height / 2

        # Bell body (dome)
        cr.arc(cx, cy - 2 * scale, 6 * scale, 3.14159, 0)
        cr.line_to(cx + 6 * scale, cy + 4 * scale)
        cr.line_to(cx - 6 * scale, cy + 4 * scale)
        cr.close_path()
        cr.fill()

        # Bell bottom (clapper area)
        cr.rectangle(cx - 7 * scale, cy + 4 * scale, 14 * scale, 2 * scale)
        cr.fill()

        # Clapper
        cr.arc(cx, cy + 8 * scale, 2 * scale, 0, 2 * 3.14159)
        cr.fill()

        return False

    def set_active(self, active):
        """Set whether the bell should be red (has alerts) or gray (no alerts)"""
        self.active = active
        self.queue_draw()


class AlertBell(Gtk.MenuButton):
    """Alert bell indicator with dropdown showing alerts"""

    def __init__(self, config):
        super().__init__()
        self.config = config
        self.alerts = []  # List of alert dicts

        # Container for bell icon and badge
        self.bell_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self.add(self.bell_box)

        # Bell icon
        self.bell_icon = BellIcon(size=18)
        self.bell_box.pack_start(self.bell_icon, False, False, 0)

        # Badge label for alert count (just shows count, no background)
        self.badge_label = Gtk.Label()
        self.badge_label.set_no_show_all(True)  # Prevent show_all from showing it
        self.bell_box.pack_start(self.badge_label, False, False, 0)

        # Style the button to be flat
        self.set_relief(Gtk.ReliefStyle.NONE)
        self.set_tooltip_text("No alerts")

        # Create popover for alert dropdown
        self.popover = Gtk.Popover()
        self.popover.set_position(Gtk.PositionType.BOTTOM)
        self.set_popover(self.popover)

        # Popover content
        popover_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        popover_box.set_margin_start(10)
        popover_box.set_margin_end(10)
        popover_box.set_margin_top(10)
        popover_box.set_margin_bottom(10)
        popover_box.set_size_request(400, -1)
        self.popover.add(popover_box)

        # Header
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        popover_box.pack_start(header_box, False, False, 0)

        header_label = Gtk.Label()
        header_label.set_markup("<b>Server Alerts</b>")
        header_box.pack_start(header_label, True, True, 0)

        dismiss_btn = Gtk.Button(label="Dismiss All")
        dismiss_btn.connect("clicked", self.on_dismiss_all)
        header_box.pack_end(dismiss_btn, False, False, 0)

        # Separator
        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        popover_box.pack_start(sep, False, False, 5)

        # Alert list (scrollable)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_min_content_height(100)
        scroll.set_max_content_height(300)
        popover_box.pack_start(scroll, True, True, 0)

        # Alert list store: time, server, severity, type, message
        self.alert_store = Gtk.ListStore(
            GObject.TYPE_STRING,  # time
            GObject.TYPE_STRING,  # server
            GObject.TYPE_STRING,  # severity
            GObject.TYPE_STRING,  # type
            GObject.TYPE_STRING,  # message
        )

        self.alert_tree = Gtk.TreeView(model=self.alert_store)
        self.alert_tree.set_headers_visible(True)

        # Columns
        columns = [("Time", 0, 70), ("Server", 1, 60), ("Severity", 2, 60), ("Type", 3, 80), ("Message", 4, 130)]
        for title, idx, width in columns:
            renderer = Gtk.CellRendererText()
            renderer.set_property('ellipsize', Pango.EllipsizeMode.END)
            col = Gtk.TreeViewColumn(title, renderer, text=idx)
            col.set_resizable(True)
            col.set_min_width(width)
            if title == "Severity":
                col.set_cell_data_func(renderer, self._severity_cell_color)
            self.alert_tree.append_column(col)

        scroll.add(self.alert_tree)

        # Empty state label
        self.empty_label = Gtk.Label(label="No alerts")
        self.empty_label.set_margin_top(20)
        self.empty_label.set_margin_bottom(20)
        popover_box.pack_start(self.empty_label, False, False, 0)

        popover_box.show_all()
        self._update_ui()

    def _severity_cell_color(self, column, cell, model, iter, data=None):
        """Color code the severity cell"""
        severity = model.get_value(iter, 2)
        if severity in ("CRITICAL", "HIGH"):
            cell.set_property('foreground', '#FF0000')
        elif severity in ("MEDIUM", "WARNING"):
            cell.set_property('foreground', '#FFA500')
        elif severity == "LOW":
            cell.set_property('foreground', '#0000FF')
        else:
            cell.set_property('foreground', None)

    def _get_severity_text(self, severity_code):
        """Convert numeric severity to text"""
        severity_map = {
            0: "INFO",
            1: "LOW",
            2: "MEDIUM",
            3: "HIGH",
            4: "CRITICAL",
        }
        return severity_map.get(severity_code, "UNKNOWN")

    def add_alert(self, server_uri, alert):
        """Add an alert to the list"""
        # Extract alert fields
        timestamp = alert.get('kismet.alert.timestamp', time.time())
        alert_type = alert.get('kismet.alert.header', 'UNKNOWN')
        message = alert.get('kismet.alert.text', '')
        severity = self._get_severity_text(alert.get('kismet.alert.severity', 0))

        # Add to store
        self.alert_store.prepend([
            utils.format_timestamp(timestamp),
            server_uri,
            severity,
            alert_type,
            message
        ])

        # Keep only last 100 alerts
        max_alerts = self.config.get("window", {}).get("alert_list_max", 100)
        if max_alerts > 0:
            while len(self.alert_store) > max_alerts:
                last_iter = self.alert_store.get_iter(len(self.alert_store) - 1)
                self.alert_store.remove(last_iter)

        self._update_ui()

    def on_dismiss_all(self, widget):
        """Clear all alerts"""
        self.alert_store.clear()
        self._update_ui()
        self.popover.popdown()

    def _update_ui(self):
        """Update the bell icon and badge based on alert count"""
        count = len(self.alert_store)
        has_alerts = count > 0

        self.bell_icon.set_active(has_alerts)

        if has_alerts:
            self.badge_label.set_markup('<span size="x-small" foreground="red"><b>%d</b></span>' % count)
            self.badge_label.show()
            self.set_tooltip_text("%d alert%s" % (count, "s" if count != 1 else ""))
            self.empty_label.hide()
            self.alert_tree.show()
        else:
            self.badge_label.hide()
            self.set_tooltip_text("No alerts")
            self.empty_label.show()
            self.alert_tree.hide()

    def get_alert_count(self):
        """Return current alert count"""
        return len(self.alert_store)


class KismonStatusBar(Gtk.Box):
    """Status bar showing server indicators, GPS status, and datasource count"""

    def __init__(self, config, client_threads):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.config = config
        self.client_threads = client_threads
        self.server_indicators = {}
        self.sources_count = {}
        self.on_servers_label_click = None  # Callback for Servers label click
        self.on_server_indicator_click = None  # Callback for server indicator click
        self.on_sources_label_click = None  # Callback for Sources label click

        # Progress bar for loading networks (hidden by default)
        self.progress_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        progress_label = Gtk.Label(label="Loading networks:")
        self.progress_box.pack_start(progress_label, False, False, 0)

        self.progress_bar = Gtk.ProgressBar()
        self.progress_bar.set_size_request(200, -1)
        self.progress_bar.set_show_text(True)
        self.progress_box.pack_start(self.progress_bar, False, False, 0)

        self.pack_start(self.progress_box, False, False, 0)
        self.progress_box.set_no_show_all(True)  # Don't show with show_all()
        self.progress_box.hide()

        # Right-align content by adding expanding spacer on left
        spacer = Gtk.Box()
        self.pack_start(spacer, True, True, 0)

        # Servers section
        servers_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)

        # Make "Servers:" label clickable
        servers_label_eventbox = Gtk.EventBox()
        servers_label = Gtk.Label()
        servers_label.set_markup("<b>Servers:</b>")
        servers_label.set_tooltip_text("Click to open server settings")
        servers_label_eventbox.add(servers_label)
        servers_label_eventbox.set_events(servers_label_eventbox.get_events() | Gdk.EventMask.BUTTON_PRESS_MASK)
        servers_label_eventbox.connect("button-press-event", self._on_servers_label_click)
        servers_label_eventbox.connect("realize", self._set_pointer_cursor)
        servers_box.pack_start(servers_label_eventbox, False, False, 0)

        self.servers_indicators_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        servers_box.pack_start(self.servers_indicators_box, False, False, 0)

        self.pack_start(servers_box, False, False, 0)

        # Note: Server indicators are added by gui.py's add_server_tab, not here

        # Separator
        sep1 = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        self.pack_start(sep1, False, False, 5)

        # GPS section
        gps_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        gps_label = Gtk.Label()
        gps_label.set_markup("<b>GPS:</b>")
        gps_box.pack_start(gps_label, False, False, 0)

        self.gps_indicator = StatusIndicator(size=14)
        self.gps_indicator.set_status('red')
        self.gps_indicator.set_tooltip_text("GPS: No fix")
        gps_box.pack_start(self.gps_indicator, False, False, 0)

        self.gps_status_label = Gtk.Label(label="No fix")
        gps_box.pack_start(self.gps_status_label, False, False, 0)

        self.pack_start(gps_box, False, False, 0)

        # Separator
        sep2 = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        self.pack_start(sep2, False, False, 5)

        # Sources (datasources) section
        sources_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)

        # Make "Sources:" label clickable
        sources_label_eventbox = Gtk.EventBox()
        sources_label = Gtk.Label()
        sources_label.set_markup("<b>Sources:</b>")
        sources_label.set_tooltip_text("Click to open datasource settings")
        sources_label_eventbox.add(sources_label)
        sources_label_eventbox.set_events(sources_label_eventbox.get_events() | Gdk.EventMask.BUTTON_PRESS_MASK)
        sources_label_eventbox.connect("button-press-event", self._on_sources_label_click)
        sources_label_eventbox.connect("realize", self._set_pointer_cursor)
        sources_box.pack_start(sources_label_eventbox, False, False, 0)

        self.sources_count_label = Gtk.Label(label="0")
        self.sources_count_label.set_tooltip_text("Active datasources")
        sources_box.pack_start(self.sources_count_label, False, False, 0)

        self.pack_start(sources_box, False, False, 0)

        # Separator
        sep3 = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        self.pack_start(sep3, False, False, 5)

        # Alerts bell
        self.alert_bell = AlertBell(config)
        self.pack_start(self.alert_bell, False, False, 0)

        # Right margin
        self.set_margin_end(10)
        self.set_margin_top(2)
        self.set_margin_bottom(2)

        self.show_all()

    def _set_pointer_cursor(self, widget):
        """Set pointer cursor on widget"""
        window = widget.get_window()
        if window:
            cursor = Gdk.Cursor.new_from_name(widget.get_display(), "pointer")
            window.set_cursor(cursor)

    def _on_servers_label_click(self, widget, event):
        """Handle click on Servers label"""
        if event.button == 1 and self.on_servers_label_click:  # Left click
            self.on_servers_label_click()
        return True

    def _on_sources_label_click(self, widget, event):
        """Handle click on Sources label"""
        if event.button == 1 and self.on_sources_label_click:  # Left click
            self.on_sources_label_click()
        return True

    def _on_server_indicator_clicked(self, server_id, is_connected):
        """Handle click on a server indicator"""
        if self.on_server_indicator_click:
            self.on_server_indicator_click(server_id, is_connected)

    def set_servers_label_callback(self, callback):
        """Set callback for Servers label click: callback()"""
        self.on_servers_label_click = callback

    def set_sources_label_callback(self, callback):
        """Set callback for Sources label click: callback()"""
        self.on_sources_label_click = callback

    def set_server_indicator_callback(self, callback):
        """Set callback for server indicator click: callback(server_id, is_connected)"""
        self.on_server_indicator_click = callback
        # Update existing indicators
        for indicator in self.server_indicators.values():
            indicator.set_click_callback(self._on_server_indicator_clicked)

    def add_server_indicator(self, server_id):
        """Add a new server indicator"""
        if server_id in self.server_indicators:
            return  # Already exists
        # Get custom name from config if available
        name = None
        if server_id < len(self.config['servers']):
            name = self.config['servers'][server_id].get('name', '')
        indicator = ServerIndicator(server_id, name)
        indicator.set_click_callback(self._on_server_indicator_clicked)
        self.server_indicators[server_id] = indicator
        self.servers_indicators_box.pack_start(indicator, False, False, 0)
        self.sources_count[server_id] = 0
        indicator.show_all()

    def remove_server_indicator(self, server_id):
        """Remove a server indicator"""
        if server_id in self.server_indicators:
            indicator = self.server_indicators.pop(server_id)
            self.servers_indicators_box.remove(indicator)
            if server_id in self.sources_count:
                del self.sources_count[server_id]
            self._update_sources_count()

    def set_server_status(self, server_id, connected, connecting=False, error=False):
        """Update server connection status

        Args:
            server_id: The server identifier
            connected: Whether the server is connected
            connecting: Whether the server is currently connecting
            error: Whether there was a connection error

        Color scheme:
            Gray - Not connected
            Yellow - Connecting
            Green - Connected
            Red - Error
        """
        if server_id not in self.server_indicators:
            return  # Indicator doesn't exist yet

        indicator = self.server_indicators[server_id]
        name = indicator.full_name
        if error:
            indicator.set_status('red', "%s: Error" % name)
        elif connecting:
            indicator.set_status('yellow', "%s: Connecting..." % name)
        elif connected:
            indicator.set_status('green', "%s: Connected" % name)
        else:
            indicator.set_status('gray', "%s: Not connected" % name)

    def update_server_name(self, server_id, name):
        """Update the display name for a server indicator"""
        if server_id in self.server_indicators:
            self.server_indicators[server_id].set_name(name)

    def set_gps_status(self, fix):
        """Update GPS status

        Args:
            fix: GPS fix level (-1=none, 2=2D, 3=3D)
        """
        if fix == 3:
            self.gps_indicator.set_status('green')
            self.gps_status_label.set_text("3D")
            self.gps_indicator.set_tooltip_text("GPS: 3D fix")
        elif fix == 2:
            self.gps_indicator.set_status('yellow')
            self.gps_status_label.set_text("2D")
            self.gps_indicator.set_tooltip_text("GPS: 2D fix")
        else:
            self.gps_indicator.set_status('red')
            self.gps_status_label.set_text("No fix")
            self.gps_indicator.set_tooltip_text("GPS: No fix")

    def set_sources_count(self, server_id, count):
        """Update the active datasources count for a server"""
        self.sources_count[server_id] = count
        self._update_sources_count()

    def _update_sources_count(self):
        """Update the total sources count label"""
        total = sum(self.sources_count.values())

        if total == 0:
            self.sources_count_label.set_markup('<span foreground="red">0</span>')
        else:
            self.sources_count_label.set_markup('<span foreground="green">%d</span>' % total)

    def add_alert(self, server_uri, alert):
        """Add an alert to the bell indicator"""
        self.alert_bell.add_alert(server_uri, alert)

    def show_progress(self):
        """Show the progress bar"""
        self.progress_box.show_all()

    def hide_progress(self):
        """Hide the progress bar"""
        self.progress_box.hide()

    def update_progress(self, fraction, text):
        """Update the progress bar

        Args:
            fraction: Progress as a float between 0 and 1
            text: Text to display on the progress bar
        """
        self.progress_bar.set_fraction(fraction)
        self.progress_bar.set_text(text)
