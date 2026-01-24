#!/usr/bin/env python3
"""
SSID Details Dialog - Shows detailed information about an SSID and related devices
"""

from gi.repository import Gtk, Pango
import kismon.utils as utils


class SSIDDetailsDialog:
    """Dialog showing detailed SSID information including advertising APs and probing clients."""

    def __init__(self, parent_window, ssid, networks):
        self.ssid = ssid
        self.networks = networks

        # Create dialog
        self.dialog = Gtk.Dialog(
            title="SSID: %s" % ssid,
            transient_for=parent_window,
            modal=True,
            destroy_with_parent=True
        )
        self.dialog.set_default_size(1536, 864)  # 16:9 aspect ratio, 50% larger
        self.dialog.add_button("Close", Gtk.ResponseType.CLOSE)

        # Main content area
        content_area = self.dialog.get_content_area()
        content_area.set_spacing(10)
        content_area.set_margin_start(15)
        content_area.set_margin_end(15)
        content_area.set_margin_top(10)
        content_area.set_margin_bottom(10)

        # Gather data about this SSID
        ssid_data = self._gather_ssid_data()

        # Create scrolled window for content
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)
        scrolled.set_hexpand(True)

        # Main container
        main_box = Gtk.VBox(spacing=15)
        main_box.set_margin_start(10)
        main_box.set_margin_end(10)
        main_box.set_margin_top(10)
        main_box.set_margin_bottom(10)

        # SSID Info Section - Two column layout
        info_frame = self._create_section_frame("SSID Information")
        info_grid = Gtk.Grid()
        info_grid.set_column_spacing(40)  # Space between the two column pairs
        info_grid.set_row_spacing(6)
        info_grid.set_margin_start(10)
        info_grid.set_margin_end(10)
        info_grid.set_margin_top(10)
        info_grid.set_margin_bottom(10)

        # Collect all info items for two-column layout
        info_items = [
            ("SSID", "%s (%d characters)" % (ssid, len(ssid))),
            ("Encryption", ssid_data['encryption'] or "Open"),
            ("First Seen", utils.format_timestamp(ssid_data['first_seen'])),
            ("Last Seen", utils.format_timestamp(ssid_data['last_seen'])),
            ("Advertising APs", str(len(ssid_data['advertising_aps']))),
            ("Probing Devices", str(len(ssid_data['probing_devices']))),
        ]

        # Arrange items in two columns
        for i, (label_text, value_text) in enumerate(info_items):
            row = i // 2
            col = (i % 2) * 3  # 0 or 3 (label at 0/3, value at 1/4)
            self._add_info_row_at(info_grid, row, col, label_text, value_text)

        info_frame.add(info_grid)
        main_box.pack_start(info_frame, False, False, 0)

        # Advertising APs Section
        if ssid_data['advertising_aps']:
            ap_frame = self._create_section_frame("Advertising APs (%d)" % len(ssid_data['advertising_aps']))
            ap_list = self._create_device_list(ssid_data['advertising_aps'])
            ap_frame.add(ap_list)
            main_box.pack_start(ap_frame, True, True, 0)

        # Probing Devices Section
        if ssid_data['probing_devices']:
            probe_frame = self._create_section_frame("Probing Devices (%d)" % len(ssid_data['probing_devices']))
            probe_list = self._create_device_list(ssid_data['probing_devices'])
            probe_frame.add(probe_list)
            main_box.pack_start(probe_frame, True, True, 0)

        scrolled.add(main_box)
        content_area.pack_start(scrolled, True, True, 0)

        self.dialog.show_all()

    def _gather_ssid_data(self):
        """Gather all data related to this SSID from networks."""
        data = {
            'first_seen': float('inf'),
            'last_seen': 0,
            'encryption': None,
            'advertising_aps': [],
            'probing_devices': [],
        }

        # Track MACs we've already added as probing devices to avoid duplicates
        probing_macs = set()

        for mac, network in self.networks.networks.items():
            net_type = network.get('type', 'unknown')

            # Check if this device advertises the SSID (APs)
            if network.get('ssid', '') == self.ssid:
                # Update timestamps
                firsttime = network.get('firsttime', 0)
                lasttime = network.get('lasttime', 0)
                if firsttime > 0 and firsttime < data['first_seen']:
                    data['first_seen'] = firsttime
                if lasttime > data['last_seen']:
                    data['last_seen'] = lasttime

                # Get encryption
                encryption = network.get('crypt', '')
                if encryption and (not data['encryption'] or data['encryption'] == 'Open'):
                    data['encryption'] = encryption

                # Categorize device
                device_info = {
                    'mac': mac,
                    'name': network.get('ssid', mac),
                    'type': net_type,
                    'manufacturer': network.get('manuf', 'Unknown'),
                    'encryption': network.get('crypt', ''),
                    'signal': network.get('signal_dbm', {}).get('last', 0),
                    'channel': network.get('channel', 0),
                    'first_seen': network.get('firsttime', 0),
                    'last_seen': network.get('lasttime', 0),
                    'packets': network.get('packets', 0),
                }

                if net_type in ('Wi-Fi AP', 'ap', 'infrastructure', 'Wi-Fi Bridged'):
                    data['advertising_aps'].append(device_info)

            # Check if this device probes for the SSID (clients)
            probed_ssids = network.get('probed_ssids', [])
            for probed in probed_ssids:
                if probed.get('ssid', '') == self.ssid:
                    # Found a device probing for this SSID
                    probed_first = probed.get('first_time', 0)
                    probed_last = probed.get('last_time', 0)

                    if probed_first > 0 and probed_first < data['first_seen']:
                        data['first_seen'] = probed_first
                    if probed_last > data['last_seen']:
                        data['last_seen'] = probed_last

                    if mac not in probing_macs:
                        probing_macs.add(mac)
                        device_info = {
                            'mac': mac,
                            'name': self.ssid,
                            'type': net_type,
                            'manufacturer': network.get('manuf', 'Unknown'),
                            'encryption': '',
                            'signal': network.get('signal_dbm', {}).get('last', 0),
                            'channel': network.get('channel', 0),
                            'first_seen': probed_first,
                            'last_seen': probed_last,
                            'packets': network.get('packets', 0),
                        }
                        data['probing_devices'].append(device_info)
                    break  # Only add once per device for this SSID

        # Handle case where no networks found
        if data['first_seen'] == float('inf'):
            data['first_seen'] = 0

        return data

    def _create_section_frame(self, title):
        """Create a styled frame for a section."""
        frame = Gtk.Frame()
        label = Gtk.Label()
        label.set_markup("<b>%s</b>" % title)
        frame.set_label_widget(label)
        frame.set_shadow_type(Gtk.ShadowType.ETCHED_IN)
        return frame

    def _add_info_row(self, grid, row, label_text, value_text):
        """Add a label-value row to a grid."""
        label = Gtk.Label(label=label_text + ":")
        label.set_halign(Gtk.Align.END)
        label.set_valign(Gtk.Align.START)
        label.get_style_context().add_class("dim-label")

        value = Gtk.Label(label=value_text)
        value.set_halign(Gtk.Align.START)
        value.set_valign(Gtk.Align.START)
        value.set_selectable(True)
        value.set_line_wrap(True)

        grid.attach(label, 0, row, 1, 1)
        grid.attach(value, 1, row, 1, 1)

    def _add_info_row_at(self, grid, row, col, label_text, value_text):
        """Add a label-value row to a grid at a specific column position."""
        label = Gtk.Label(label=label_text + ":")
        label.set_halign(Gtk.Align.END)
        label.set_valign(Gtk.Align.START)
        label.get_style_context().add_class("dim-label")

        value = Gtk.Label(label=value_text)
        value.set_halign(Gtk.Align.START)
        value.set_valign(Gtk.Align.START)
        value.set_selectable(True)
        value.set_line_wrap(True)
        value.set_max_width_chars(50)

        grid.attach(label, col, row, 1, 1)
        grid.attach(value, col + 1, row, 1, 1)

    def _format_type(self, net_type):
        """Format network type for display."""
        type_display = {
            "infrastructure": "Wi-Fi AP",
            "ad-hoc": "Wi-Fi Ad-Hoc",
            "client": "Wi-Fi Client",
            "probe": "Wi-Fi Client",
            "data": "Wi-Fi Bridged",
            "unknown": "Wi-Fi Device",
        }
        return type_display.get(net_type.lower() if net_type else "unknown", net_type)

    def _create_device_list(self, devices):
        """Create a TreeView for displaying devices with proper fixed column widths."""
        # Create ListStore: MAC, Type, Manufacturer, Signal, Channel, First Seen, Last Seen
        store = Gtk.ListStore(str, str, str, str, str, str, str)

        for device in devices:
            signal_str = "%d dBm" % device['signal'] if device['signal'] != 0 else "n/a"
            channel_str = str(device['channel']) if device['channel'] != 0 else "n/a"

            store.append([
                device['mac'],
                self._format_type(device.get('type', 'unknown')),
                device.get('manufacturer', 'Unknown'),
                signal_str,
                channel_str,
                utils.format_timestamp(device.get('first_seen', 0)),
                utils.format_timestamp(device.get('last_seen', 0)),
            ])

        treeview = Gtk.TreeView(model=store)
        treeview.set_rules_hint(True)

        columns = ["MAC", "Type", "Manufacturer", "Signal", "Channel", "First Seen", "Last Seen"]
        for i, col_title in enumerate(columns):
            renderer = Gtk.CellRendererText()
            renderer.set_property("xpad", 10)  # Horizontal padding
            column = Gtk.TreeViewColumn(col_title, renderer, text=i)
            column.set_resizable(True)
            column.set_sort_column_id(i)

            # Set fixed widths that fit the content
            if col_title == "MAC":
                column.set_fixed_width(170)
                column.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
            elif col_title == "Type":
                column.set_fixed_width(120)
                column.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
            elif col_title == "Manufacturer":
                column.set_min_width(150)
                column.set_expand(True)
            elif col_title == "Signal":
                column.set_fixed_width(90)
                column.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
            elif col_title == "Channel":
                column.set_fixed_width(80)
                column.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
            elif col_title in ("First Seen", "Last Seen"):
                column.set_fixed_width(200)
                column.set_sizing(Gtk.TreeViewColumnSizing.FIXED)

            treeview.append_column(column)

        # Wrap in a scrolled window with a max height
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_min_content_height(min(200, 30 + len(devices) * 25))
        scrolled.set_max_content_height(300)
        scrolled.add(treeview)

        box = Gtk.VBox()
        box.set_margin_start(10)
        box.set_margin_end(10)
        box.set_margin_top(10)
        box.set_margin_bottom(10)
        box.pack_start(scrolled, True, True, 0)

        return box

    def run(self):
        """Run the dialog and return when closed."""
        response = self.dialog.run()
        self.dialog.destroy()
        return response
