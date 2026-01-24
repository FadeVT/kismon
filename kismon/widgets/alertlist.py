#!/usr/bin/env python3
"""
AlertList widget - displays Kismet alerts in a table
"""

from gi.repository import Gtk, GObject, Pango
import kismon.utils as utils


class AlertList:
    """Widget displaying Kismet alerts in a table matching the WebUI."""

    def __init__(self, config=None):
        self.config = config if config else {}
        self.alerts = []  # List of alert dicts
        self.value_cache = {'time': {}}

        # Column definitions matching Kismet WebUI Alerts tab
        self.columns = (
            "Type",           # 0: alert header/type (e.g., ROOTUSER)
            "Class",          # 1: alert class (e.g., SYSTEM)
            "Severity",       # 2: severity level
            "Time",           # 3: timestamp
            "Transmitter",    # 4: transmitter MAC
            "Source",         # 5: source MAC
            "Destination",    # 6: destination MAC
            "Alert",          # 7: alert message text
        )

        # Column types for the ListStore
        self.column_types = (
            str,   # Type
            str,   # Class
            str,   # Severity
            str,   # Time (formatted)
            str,   # Transmitter
            str,   # Source
            str,   # Destination
            str,   # Alert
            int,   # timestamp (hidden, for sorting)
        )

        self._build_widget()

    def _build_widget(self):
        """Build the AlertList widget."""
        # Create ListStore with column types
        self.store = Gtk.ListStore(*self.column_types)

        # Create TreeView
        self.treeview = Gtk.TreeView(model=self.store)
        self.treeview.set_rules_hint(True)
        self.treeview.set_enable_search(True)
        self.treeview.set_search_column(7)  # Search by Alert message

        # Add visible columns
        for i, column_name in enumerate(self.columns):
            renderer = Gtk.CellRendererText()
            renderer.set_property("ellipsize", Pango.EllipsizeMode.END)

            column = Gtk.TreeViewColumn(column_name, renderer, text=i)
            column.set_resizable(True)
            column.set_reorderable(True)
            column.set_clickable(True)

            # Set sort column (use hidden column for Time)
            if column_name == "Time":
                column.set_sort_column_id(8)  # Hidden timestamp column
            else:
                column.set_sort_column_id(i)

            # Set minimum width based on column
            if column_name == "Alert":
                column.set_min_width(200)
                column.set_expand(True)
            elif column_name == "Time":
                column.set_min_width(140)
            elif column_name in ("Transmitter", "Source", "Destination"):
                column.set_min_width(120)
            elif column_name == "Severity":
                column.set_min_width(70)
            else:
                column.set_min_width(80)

            self.treeview.append_column(column)

        # Default sort by Time descending (newest first)
        self.store.set_sort_column_id(8, Gtk.SortType.DESCENDING)

        # Scrolled window
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.add(self.treeview)

        self.widget = scrolled

    def _get_severity_text(self, severity):
        """Convert numeric severity to text."""
        severity_map = {
            0: "INFO",
            1: "LOW",
            2: "MEDIUM",
            3: "HIGH",
            4: "CRITICAL",
        }
        return severity_map.get(severity, "UNKNOWN")

    def _get_class_text(self, class_num):
        """Convert numeric class to text."""
        class_map = {
            0: "SYSTEM",
            1: "DENIAL",
            2: "DOS",
            3: "ADMINED",
        }
        return class_map.get(class_num, "UNKNOWN")

    def prepare_time(self, value):
        """Format timestamp for display."""
        try:
            return self.value_cache['time'][value]
        except KeyError:
            result = utils.format_timestamp(value)
            self.value_cache['time'][value] = result
            return result

    def add_alert(self, server_uri, alert):
        """Add an alert to the list."""
        # Extract alert fields from Kismet alert structure
        timestamp = int(alert.get('kismet.alert.timestamp', 0))
        alert_type = alert.get('kismet.alert.header', 'UNKNOWN')
        alert_class = self._get_class_text(alert.get('kismet.alert.class', 0))
        severity = self._get_severity_text(alert.get('kismet.alert.severity', 0))
        transmitter = alert.get('kismet.alert.transmitter_mac', 'n/a')
        source = alert.get('kismet.alert.source_mac', 'n/a')
        destination = alert.get('kismet.alert.dest_mac', 'n/a')
        message = alert.get('kismet.alert.text', '')

        # Format "n/a" for empty MACs
        if not transmitter or transmitter == "00:00:00:00:00:00":
            transmitter = "n/a"
        if not source or source == "00:00:00:00:00:00":
            source = "n/a"
        if not destination or destination == "00:00:00:00:00:00":
            destination = "n/a"

        # Create row
        row = (
            alert_type,
            alert_class,
            severity,
            self.prepare_time(timestamp),
            transmitter,
            source,
            destination,
            message,
            timestamp,  # Hidden sort column
        )

        # Prepend to show newest first
        self.store.prepend(row)

        # Keep only last N alerts (configurable)
        max_alerts = self.config.get("window", {}).get("alert_list_max", 100)
        if max_alerts > 0:
            while len(self.store) > max_alerts:
                last_iter = self.store.iter_nth_child(None, len(self.store) - 1)
                if last_iter:
                    self.store.remove(last_iter)

    def clear(self):
        """Clear all alerts."""
        self.store.clear()
