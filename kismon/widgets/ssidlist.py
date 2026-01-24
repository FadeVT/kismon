#!/usr/bin/env python3
"""
SSIDList widget - displays SSIDs aggregated from networks
"""

from gi.repository import Gtk, GObject, Pango
import kismon.utils as utils


class SSIDList:
    """Widget displaying SSIDs aggregated from network data."""

    def __init__(self, networks, config=None):
        self.networks = networks
        self.config = config if config else {}
        self.ssid_iters = {}  # ssid -> TreeIter
        self.value_cache = {'time': {}}
        self.on_ssid_activated = None  # Callback for double-click

        # Register for network notifications
        self.networks.notify_add_list["ssid_list"] = self.on_network_added
        self.networks.notify_remove_list["ssid_list"] = self.on_network_removed

        # Column definitions matching Kismet WebUI SSIDs tab
        self.columns = (
            "SSID",           # 0: SSID name
            "Length",         # 1: SSID length
            "Last Seen",      # 2: last seen timestamp
            "First Seen",     # 3: first seen timestamp
            "Encryption",     # 4: encryption type
            "# Probing",      # 5: count of probing clients
            "# Responding",   # 6: count of responding devices
            "# Advertising",  # 7: count of advertising APs
        )

        # Column types for the ListStore
        self.column_types = (
            str,   # SSID
            int,   # Length
            str,   # Last Seen (formatted string)
            str,   # First Seen (formatted string)
            str,   # Encryption
            int,   # # Probing
            int,   # # Responding
            int,   # # Advertising
            int,   # lasttime (hidden, for sorting)
            int,   # firsttime (hidden, for sorting)
        )

        self._build_widget()

        # Initial population with existing networks
        self.update_ssids()

    def _build_widget(self):
        """Build the SSIDList widget."""
        # Create ListStore with column types
        self.store = Gtk.ListStore(*self.column_types)

        # Create TreeView
        self.treeview = Gtk.TreeView(model=self.store)
        self.treeview.set_rules_hint(True)
        self.treeview.set_enable_search(True)
        self.treeview.set_search_column(0)  # Search by SSID

        # Add visible columns
        for i, column_name in enumerate(self.columns):
            renderer = Gtk.CellRendererText()
            renderer.set_property("ellipsize", Pango.EllipsizeMode.END)

            column = Gtk.TreeViewColumn(column_name, renderer, text=i)
            column.set_resizable(True)
            column.set_reorderable(True)
            column.set_clickable(True)

            # Set sort column (use hidden columns for time fields)
            if column_name == "Last Seen":
                column.set_sort_column_id(8)  # Hidden lasttime column
            elif column_name == "First Seen":
                column.set_sort_column_id(9)  # Hidden firsttime column
            else:
                column.set_sort_column_id(i)

            # Set minimum width based on column
            if column_name == "SSID":
                column.set_min_width(150)
                column.set_expand(True)
            elif column_name in ("Last Seen", "First Seen"):
                column.set_min_width(140)
            elif column_name == "Encryption":
                column.set_min_width(120)
            else:
                column.set_min_width(60)

            self.treeview.append_column(column)

        # Default sort by Last Seen descending
        self.store.set_sort_column_id(8, Gtk.SortType.DESCENDING)

        # Connect double-click handler
        self.treeview.connect("row-activated", self._on_row_activated)

        # Scrolled window
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.add(self.treeview)

        self.widget = scrolled

    def prepare_time(self, value):
        """Format timestamp for display."""
        try:
            return self.value_cache['time'][value]
        except KeyError:
            result = utils.format_timestamp(value)
            self.value_cache['time'][value] = result
            return result

    def update_ssids(self):
        """Update the SSID list from network data."""
        # Aggregate networks by SSID
        ssid_data = {}

        for mac, network in self.networks.networks.items():
            ssid = network.get("ssid", "")
            net_type = network.get("type", "unknown")
            encryption = network.get("crypt", "")
            lasttime = network.get("lasttime", 0)
            firsttime = network.get("firsttime", 0)

            # Process advertised SSID (for APs)
            if ssid:
                if ssid not in ssid_data:
                    ssid_data[ssid] = {
                        "length": len(ssid),
                        "lasttime": lasttime,
                        "firsttime": firsttime,
                        "encryption": encryption,
                        "probing": 0,
                        "responding": 0,
                        "advertising": 0,
                    }

                data = ssid_data[ssid]
                data["lasttime"] = max(data["lasttime"], lasttime)
                data["firsttime"] = min(data["firsttime"], firsttime) if data["firsttime"] > 0 else firsttime

                # Update encryption if we have a better value
                if encryption and (not data["encryption"] or data["encryption"] == "Open"):
                    data["encryption"] = encryption

                # Count by network type
                if net_type in ("client", "Wi-Fi Client"):
                    data["probing"] += 1
                elif net_type in ("ap", "Wi-Fi AP", "infrastructure"):
                    data["advertising"] += 1
                    data["responding"] += 1
                elif net_type in ("Wi-Fi Bridged",):
                    data["responding"] += 1
                else:
                    data["responding"] += 1

            # Process probed SSIDs (for clients)
            probed_ssids = network.get("probed_ssids", [])
            for probed in probed_ssids:
                probed_ssid = probed.get("ssid", "")
                if not probed_ssid:
                    continue

                probed_first = probed.get("first_time", 0)
                probed_last = probed.get("last_time", 0)

                if probed_ssid not in ssid_data:
                    ssid_data[probed_ssid] = {
                        "length": len(probed_ssid),
                        "lasttime": probed_last,
                        "firsttime": probed_first,
                        "encryption": "",
                        "probing": 0,
                        "responding": 0,
                        "advertising": 0,
                    }

                data = ssid_data[probed_ssid]
                data["lasttime"] = max(data["lasttime"], probed_last)
                if probed_first > 0:
                    data["firsttime"] = min(data["firsttime"], probed_first) if data["firsttime"] > 0 else probed_first
                data["probing"] += 1

        # Update the store
        existing_ssids = set(self.ssid_iters.keys())
        current_ssids = set(ssid_data.keys())

        # Remove SSIDs that no longer exist
        for ssid in existing_ssids - current_ssids:
            if ssid in self.ssid_iters:
                try:
                    self.store.remove(self.ssid_iters[ssid])
                except:
                    pass
                del self.ssid_iters[ssid]

        # Add or update SSIDs
        for ssid, data in ssid_data.items():
            row = (
                ssid,
                data["length"],
                self.prepare_time(data["lasttime"]),
                self.prepare_time(data["firsttime"]),
                data["encryption"] if data["encryption"] else "Open",
                data["probing"],
                data["responding"],
                data["advertising"],
                data["lasttime"],   # Hidden sort column
                data["firsttime"],  # Hidden sort column
            )

            if ssid in self.ssid_iters:
                # Update existing row
                tree_iter = self.ssid_iters[ssid]
                if self.store.iter_is_valid(tree_iter):
                    for i, value in enumerate(row):
                        self.store.set_value(tree_iter, i, value)
                else:
                    # Iterator invalid, re-add
                    tree_iter = self.store.append(row)
                    self.ssid_iters[ssid] = tree_iter
            else:
                # Add new row
                tree_iter = self.store.append(row)
                self.ssid_iters[ssid] = tree_iter

    def on_network_added(self, mac):
        """Called when a network is added - triggers update."""
        self.update_ssids()

    def on_network_removed(self, mac):
        """Called when a network is removed - triggers full refresh."""
        self.update_ssids()

    def _on_row_activated(self, treeview, path, column):
        """Handle double-click on a row."""
        model = treeview.get_model()
        tree_iter = model.get_iter(path)
        ssid = model.get_value(tree_iter, 0)  # SSID is in column 0

        if self.on_ssid_activated:
            self.on_ssid_activated(ssid)

    def set_ssid_activated_callback(self, callback):
        """Set callback for when an SSID is double-clicked."""
        self.on_ssid_activated = callback
