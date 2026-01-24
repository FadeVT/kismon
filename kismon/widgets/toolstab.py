"""
Kismet Alerts Tab - Displays alerts from the Kismet server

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

import kismon.utils as utils


class ToolsTab:
    """Tools tab containing Kismet server alerts"""

    def __init__(self, config):
        self.config = config
        self.widget = Gtk.VBox()

        # Create alert list
        self.alert_list = AlertList(config)

        # Create header with label and clear button
        header_box = Gtk.HBox()
        header_box.set_spacing(5)

        label = Gtk.Label()
        label.set_markup("<b>Kismet Server Alerts</b>")
        label.set_halign(Gtk.Align.START)
        header_box.pack_start(label, True, True, 5)

        clear_button = Gtk.Button.new_with_label("Clear")
        clear_button.connect("clicked", self.on_clear_clicked)
        header_box.pack_end(clear_button, False, False, 5)

        self.widget.pack_start(header_box, False, False, 5)
        self.widget.pack_start(self.alert_list.widget, True, True, 0)

    def on_clear_clicked(self, widget):
        """Clear all alerts from the list"""
        self.alert_list.clear()

    def add_alert(self, server_uri, alert):
        """Add an alert to the list"""
        self.alert_list.add(server_uri, alert)


class AlertList:
    """Widget displaying Kismet alerts in a TreeView"""

    def __init__(self, config):
        self.rows = []
        self.config = config
        self.treeview = Gtk.TreeView()

        columns = ("Time", "Server", "Severity", "Type", "Source", "Message")
        num = 0
        for column in columns:
            tvcolumn = Gtk.TreeViewColumn(column)
            self.treeview.append_column(tvcolumn)
            cell = Gtk.CellRendererText()

            # Color code severity column
            if column == "Severity":
                tvcolumn.set_cell_data_func(cell, self._severity_cell_color)

            tvcolumn.pack_start(cell, True)
            tvcolumn.add_attribute(cell, 'text', num)
            tvcolumn.set_sort_column_id(num)
            tvcolumn.set_clickable(True)
            tvcolumn.set_resizable(True)
            num += 1

        self.store = Gtk.ListStore(
            GObject.TYPE_STRING,  # time
            GObject.TYPE_STRING,  # server
            GObject.TYPE_STRING,  # severity
            GObject.TYPE_STRING,  # type
            GObject.TYPE_STRING,  # source
            GObject.TYPE_STRING,  # message
        )
        self.treeview.set_model(self.store)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_shadow_type(Gtk.ShadowType.NONE)
        scrolled.add(self.treeview)

        self.widget = scrolled

    def _severity_cell_color(self, column, cell, model, iter, data=None):
        """Color code the severity cell based on alert severity"""
        severity = model.get_value(iter, 2)
        if severity in ("CRITICAL", "HIGH"):
            cell.set_property('foreground', '#FF0000')  # Red
        elif severity in ("MEDIUM", "WARNING"):
            cell.set_property('foreground', '#FFA500')  # Orange
        elif severity == "LOW":
            cell.set_property('foreground', '#0000FF')  # Blue
        else:
            cell.set_property('foreground', None)

    def add(self, server_uri, alert):
        """Add an alert to the list

        Args:
            server_uri: The server this alert came from
            alert: Alert dictionary from Kismet with keys like:
                   - kismet.alert.timestamp
                   - kismet.alert.header (alert type)
                   - kismet.alert.text
                   - kismet.alert.source_mac
                   - kismet.alert.severity
        """
        if not self.cleanup():
            return

        # Extract alert fields with safe defaults
        timestamp = alert.get('kismet.alert.timestamp', time.time())
        alert_type = alert.get('kismet.alert.header', 'UNKNOWN')
        message = alert.get('kismet.alert.text', '')
        source_mac = alert.get('kismet.alert.source_mac', '')
        severity = self._get_severity_text(alert.get('kismet.alert.severity', 0))

        row = self.store.append([
            utils.format_timestamp(timestamp),
            server_uri,
            severity,
            alert_type,
            source_mac,
            message
        ])
        path = self.store.get_path(row)
        self.treeview.scroll_to_cell(path)
        self.rows.append(row)

    def _get_severity_text(self, severity_code):
        """Convert numeric severity to text"""
        severity_map = {
            0: "INFO",
            1: "LOW",
            2: "MEDIUM",
            3: "HIGH",
            4: "CRITICAL",
        }
        return severity_map.get(severity_code, "UNKNOWN (%s)" % severity_code)

    def clear(self):
        """Clear all alerts from the list"""
        self.store.clear()
        self.rows = []

    def cleanup(self, new=1):
        """Cleanup old entries if we exceed max rows"""
        max_rows = self.config.get("window", {}).get("alert_list_max", 500)
        num_rows = len(self.rows)

        if max_rows == -1:
            return True
        if num_rows == 0 and max_rows == 0:
            return False

        if max_rows - new < 0:
            stop = 0
        else:
            stop = max_rows - new

        while num_rows > stop:
            row = self.rows.pop(0)
            self.store.remove(row)
            num_rows -= 1

        if max_rows == 0:
            return False

        return True
