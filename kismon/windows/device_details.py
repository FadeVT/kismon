#!/usr/bin/env python3
"""
Device Details Dialog - Shows detailed information about a network device
"""

from gi.repository import Gtk, Pango
import kismon.utils as utils


class DeviceDetailsDialog:
    """Dialog showing detailed device information including probed SSIDs and clients."""

    def __init__(self, parent_window, mac, networks):
        self.mac = mac
        self.networks = networks

        # Get network data
        try:
            self.network = networks.networks[mac]
        except KeyError:
            self.network = None

        # Create dialog
        display_name = self._get_display_name()
        self.dialog = Gtk.Dialog(
            title="Device: %s" % display_name,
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

        if self.network is None:
            # Device not found
            label = Gtk.Label(label="Device not found: %s" % mac)
            content_area.pack_start(label, True, True, 0)
            self.dialog.show_all()
            return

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

        # Device Info Section - Two column layout
        info_frame = self._create_section_frame("Device Information")
        info_grid = Gtk.Grid()
        info_grid.set_column_spacing(40)  # Space between the two column pairs
        info_grid.set_row_spacing(6)
        info_grid.set_margin_start(10)
        info_grid.set_margin_end(10)
        info_grid.set_margin_top(10)
        info_grid.set_margin_bottom(10)

        # Collect all info items
        info_items = []
        info_items.append(("MAC Address", mac))

        ssid = self.network.get('ssid', '')
        if ssid:
            info_items.append(("Name/SSID", ssid))

        info_items.append(("Type", self._format_type(self.network.get('type', 'unknown'))))
        info_items.append(("Manufacturer", self.network.get('manuf', 'Unknown')))
        info_items.append(("Encryption", self.network.get('crypt', '') or "Open/None"))
        info_items.append(("Channel", str(self.network.get('channel', 0))))

        # Signal info
        signal_dbm = self.network.get('signal_dbm', {})
        if signal_dbm:
            signal_str = "Last: %d dBm, Min: %d dBm, Max: %d dBm" % (
                signal_dbm.get('last', 0),
                signal_dbm.get('min', 0),
                signal_dbm.get('max', 0)
            )
            info_items.append(("Signal", signal_str))

        info_items.append(("First Seen", utils.format_timestamp(self.network.get('firsttime', 0))))
        info_items.append(("Last Seen", utils.format_timestamp(self.network.get('lasttime', 0))))
        info_items.append(("Packets", str(self.network.get('packets', 0))))

        # Clients count (for APs)
        clients = self.network.get('clients', 0)
        if clients > 0:
            info_items.append(("Associated Clients", str(clients)))

        # BSS Uptime
        bss_timestamp = self.network.get('bss_timestamp', 0)
        if bss_timestamp > 0:
            info_items.append(("Uptime", self._format_uptime(bss_timestamp)))

        # QBSS Channel Usage
        qbss = self.network.get('qbss_channel_usage', 0)
        if qbss > 0:
            info_items.append(("QBSS Channel Usage", "%d%%" % qbss))

        # GPS coordinates
        lat = self.network.get('lat', 0)
        lon = self.network.get('lon', 0)
        if lat != 0 or lon != 0:
            info_items.append(("Location", "%.6f, %.6f" % (lat, lon)))

        # Comment
        comment = self.network.get('comment', '')
        if comment:
            info_items.append(("Comment", comment))

        # Servers
        servers = self.network.get('servers', [])
        if servers:
            info_items.append(("Seen By", ", ".join(servers)))

        # Arrange items in two columns
        for i, (label_text, value_text) in enumerate(info_items):
            row = i // 2
            col = (i % 2) * 3  # 0 or 3 (label at 0/3, value at 1/4)
            self._add_info_row_at(info_grid, row, col, label_text, value_text)

        info_frame.add(info_grid)
        main_box.pack_start(info_frame, False, False, 0)

        # Probed SSIDs Section (for client devices)
        probed_ssids = self.network.get('probed_ssids', [])
        if probed_ssids:
            probed_frame = self._create_section_frame("Probed SSIDs (%d)" % len(probed_ssids))
            probed_list = self._create_probed_ssids_list(probed_ssids)
            probed_frame.add(probed_list)
            main_box.pack_start(probed_frame, True, True, 0)

        # Associated Devices Section (clients + related devices with same SSID)
        associated_devices = self._find_associated_devices(ssid)
        if associated_devices:
            devices_frame = self._create_section_frame("Associated Devices (%d)" % len(associated_devices))
            devices_list = self._create_devices_list(associated_devices)
            devices_frame.add(devices_list)
            main_box.pack_start(devices_frame, True, True, 0)

        scrolled.add(main_box)
        content_area.pack_start(scrolled, True, True, 0)

        self.dialog.show_all()

    def _get_display_name(self):
        """Get display name for the device."""
        if self.network:
            ssid = self.network.get('ssid', '')
            if ssid:
                return ssid
        return self.mac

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
        return type_display.get(net_type.lower(), net_type)

    def _format_uptime(self, bss_timestamp):
        """Convert BSS timestamp (microseconds) to uptime string."""
        seconds = bss_timestamp // 1000000
        days = seconds // 86400
        hours = (seconds % 86400) // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60

        if days > 0:
            return "%dd %dh %dm %ds" % (days, hours, minutes, secs)
        elif hours > 0:
            return "%dh %dm %ds" % (hours, minutes, secs)
        elif minutes > 0:
            return "%dm %ds" % (minutes, secs)
        else:
            return "%ds" % secs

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

    def _create_probed_ssids_list(self, probed_ssids):
        """Create a TreeView for displaying probed SSIDs."""
        # Create ListStore: SSID, First Seen, Last Seen
        store = Gtk.ListStore(str, str, str)

        for probed in probed_ssids:
            store.append([
                probed.get('ssid', ''),
                utils.format_timestamp(probed.get('first_time', 0)),
                utils.format_timestamp(probed.get('last_time', 0)),
            ])

        treeview = Gtk.TreeView(model=store)
        treeview.set_rules_hint(True)

        columns = ["SSID", "First Seen", "Last Seen"]
        for i, col_title in enumerate(columns):
            renderer = Gtk.CellRendererText()
            renderer.set_property("ellipsize", Pango.EllipsizeMode.END)
            renderer.set_property("xpad", 10)  # Horizontal padding
            column = Gtk.TreeViewColumn(col_title, renderer, text=i)
            column.set_resizable(True)
            column.set_sort_column_id(i)

            if col_title == "SSID":
                column.set_min_width(200)
                column.set_expand(True)
            else:
                column.set_min_width(140)

            treeview.append_column(column)

        # Wrap in a scrolled window
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_min_content_height(min(150, 30 + len(probed_ssids) * 25))
        scrolled.set_max_content_height(200)
        scrolled.add(treeview)

        box = Gtk.VBox()
        box.set_margin_start(10)
        box.set_margin_end(10)
        box.set_margin_top(10)
        box.set_margin_bottom(10)
        box.pack_start(scrolled, True, True, 0)

        return box

    def _find_associated_devices(self, ssid):
        """Find all associated devices: clients connected to this AP and devices with same SSID."""
        devices = []
        seen_macs = set()
        seen_macs.add(self.mac)  # Don't include ourselves

        # Add associated clients (devices connected to this AP)
        associated_clients = self.network.get('associated_clients', [])
        for client in associated_clients:
            client_mac = client.get('mac', '')
            if not client_mac or client_mac in seen_macs:
                continue
            seen_macs.add(client_mac)

            # Try to get additional info from networks if the client is tracked
            client_network = self.networks.networks.get(client_mac, {})
            manufacturer = client_network.get('manuf', 'Unknown')
            net_type = client_network.get('type', 'client')
            signal = client_network.get('signal_dbm', {}).get('last', 0)
            channel = client_network.get('channel', 0)

            devices.append({
                'mac': client_mac,
                'type': net_type,
                'manufacturer': manufacturer,
                'signal': signal,
                'channel': channel,
                'first_seen': client.get('first_time', 0),
                'last_seen': client.get('last_time', 0),
            })

        # Add other devices with same SSID
        if ssid:
            for other_mac, other_network in self.networks.networks.items():
                if other_mac in seen_macs:
                    continue
                if other_network.get('ssid', '') == ssid:
                    seen_macs.add(other_mac)
                    devices.append({
                        'mac': other_mac,
                        'type': other_network.get('type', 'unknown'),
                        'manufacturer': other_network.get('manuf', 'Unknown'),
                        'signal': other_network.get('signal_dbm', {}).get('last', 0),
                        'channel': other_network.get('channel', 0),
                        'first_seen': other_network.get('firsttime', 0),
                        'last_seen': other_network.get('lasttime', 0),
                    })

        return devices

    def _create_devices_list(self, devices):
        """Create a TreeView for displaying associated devices with auto-sized columns."""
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

        # Wrap in a scrolled window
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
