from gi.repository import Gtk
from gi.repository import Gdk
from gi.repository import GObject
from gi.repository import GLib

import kismon.utils as utils


class NetworkList:
    def __init__(self, networks, locate_network_on_map, on_signal_graph, config):
        self.network_lines = {}
        self.network_iter = {}
        self.network_selected = None
        self.locate_network_on_map = locate_network_on_map
        self.on_signal_graph = on_signal_graph
        self.on_device_activated = None  # Callback for double-click
        self.networks = networks
        self.config = config
        self.value_cache = {}
        for key in ('time', 'crypt', 'server', 'type', 'channel', 'signal', 'name', 'manuf', 'uptime'):
            self.value_cache[key] = {}

        self.networks.notify_add_list["network_list"] = self.add_network
        self.networks.notify_remove_list["network_list"] = self.remove_network
        self.networks.disable_refresh_functions.append(self.pause)
        self.networks.resume_refresh_functions.append(self.resume)

        self.treeview = Gtk.TreeView()
        num = 0
        self.enabled_columns = {}

        # Columns matching Kismet WebUI order
        self.columns = (
            "Name",           # 0: SSID or MAC
            "Type",           # 1: Wi-Fi AP, Wi-Fi Client, etc.
            "Encryption",     # 2: WPA2 WPA2-PSK AES-CCMP
            "Last Seen",      # 3: timestamp
            "Packets",        # 4: packet count with sparkline-style display
            "Signal",         # 5: signal dBm
            "Channel",        # 6: channel number
            "Manufacturer",   # 7: OUI manufacturer
            "Clients",        # 8: number of clients
            "Uptime",         # 9: BSS uptime
            "Location",           # 10: geocoded address from GPS
            # Additional columns (optional)
            "BSSID",          # 11: MAC address
            "First Seen",     # 12: first seen timestamp
            "Latitude",       # 13: GPS lat
            "Longitude",      # 14: GPS lon
            "Comment",        # 15: user comment
            "Servers",        # 16: server list
        )

        self.available_columns = {}

        # Migration: Convert old column names to new ones
        old_to_new_columns = {
            "SSID": "Name",
            "BSSID": "BSSID",
            "Crypt": "Encryption",
            "PHY": None,  # Removed - incorporated into Type
            "Ch": "Channel",
            "Signal dbm": "Signal",
            "First Seen": "First Seen",
            "Last Seen": "Last Seen",
            "Latitude": "Latitude",
            "Longitude": "Longitude",
            "Comment": "Comment",
            "Servers": "Servers",
            "QBSS Channel Usage": "Location",  # Replaced with geocoded address
        }

        # Default Kismet WebUI columns
        kismet_webui_columns = [
            "Name", "Type", "Encryption", "Last Seen", "Packets",
            "Signal", "Channel", "Manufacturer", "Clients", "Uptime", "Location"
        ]

        # Check if config has old column names and migrate
        if len(self.config['network_list_columns']) > 0:
            old_columns = self.config['network_list_columns']
            # Check if any old column names exist
            has_old_columns = any(col in old_to_new_columns and col not in self.columns for col in old_columns)
            # Also check if missing key Kismet WebUI columns (indicates old config)
            key_new_columns = ["Packets", "Clients", "Uptime", "Location"]
            missing_key_columns = not any(col in old_columns for col in key_new_columns)
            if has_old_columns or "SSID" in old_columns or "Crypt" in old_columns or "Ch" in old_columns or missing_key_columns:
                # Reset to new default columns
                self.config['network_list_columns'] = []

        if len(self.config['network_list_columns']) == 0:
            # Default to Kismet WebUI columns
            self.config['network_list_columns'] = kismet_webui_columns

        for column in self.columns:
            if column == "Signal":
                renderer = Gtk.CellRendererProgress()
            elif column == "Comment":
                renderer = Gtk.CellRendererText()
                renderer.set_property('editable', True)
                renderer.connect("editing-started", self.on_comment_editing_started)
            else:
                renderer = Gtk.CellRendererText()

            tvcolumn = Gtk.TreeViewColumn(column, renderer, text=num)
            self.available_columns[column] = tvcolumn
            cell = Gtk.CellRendererText()
            tvcolumn.pack_start(cell, True)
            tvcolumn.set_sort_column_id(num)
            tvcolumn.set_clickable(True)
            tvcolumn.set_resizable(True)
            tvcolumn.set_reorderable(True)

            if column == "Signal":
                tvcolumn.add_attribute(renderer, "value", 17)  # Progress bar value

            # Add background color to all columns
            tvcolumn.add_attribute(renderer, "cell-background", 18)
            num += 1

            self.treeview.insert_column(tvcolumn, 0)
            tvcolumbutton = tvcolumn.get_button()
            tvcolumbutton.connect('button-press-event', self.on_column_clicked, num)
            self.treeview.remove_column(tvcolumn)

        # Read the column list from the config to preserve their order
        for column in self.config['network_list_columns']:
            self.add_column(column)

        self.treeview.connect("button-press-event", self.on_treeview_clicked)
        self.treeview.connect("columns-changed", self.on_columns_changed)

        self.treeview.show()

        # ListStore matching new column order
        self.store = Gtk.ListStore(
            GObject.TYPE_STRING,  # 0: Name (SSID or MAC)
            GObject.TYPE_STRING,  # 1: Type
            GObject.TYPE_STRING,  # 2: Encryption
            GObject.TYPE_STRING,  # 3: Last Seen
            GObject.TYPE_STRING,  # 4: Packets
            GObject.TYPE_INT,     # 5: Signal dBm
            GObject.TYPE_INT,     # 6: Channel
            GObject.TYPE_STRING,  # 7: Manufacturer
            GObject.TYPE_INT,     # 8: Clients
            GObject.TYPE_STRING,  # 9: Uptime
            GObject.TYPE_STRING,  # 10: Location (geocoded address)
            GObject.TYPE_STRING,  # 11: BSSID
            GObject.TYPE_STRING,  # 12: First Seen
            GObject.TYPE_FLOAT,   # 13: Latitude
            GObject.TYPE_FLOAT,   # 14: Longitude
            GObject.TYPE_STRING,  # 15: Comment
            GObject.TYPE_STRING,  # 16: Servers
            GObject.TYPE_INT,     # 17: Signal progress (0-100)
            GObject.TYPE_STRING,  # 18: Background color
        )
        self.treeview.set_model(self.store)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.add(self.treeview)

        frame = Gtk.Frame()
        frame.set_label("Networks")
        frame.add(scrolled)

        self.scrolled_window = scrolled
        self.widget = frame

        # Sort by Last Seen descending
        self.store.set_sort_column_id(3, Gtk.SortType.DESCENDING)

        network_popup = Gtk.Menu()
        locate_item = Gtk.MenuItem.new_with_label('Copy field')
        network_popup.append(locate_item)
        locate_item.connect("activate", self.on_copy_field)
        locate_item = Gtk.MenuItem.new_with_label('Copy network')
        network_popup.append(locate_item)
        locate_item.connect("activate", self.on_copy_network)

        locate_item = Gtk.MenuItem.new_with_label('Locate on map')
        network_popup.append(locate_item)
        locate_item.connect("activate", self.on_locate_marker)

        signal_item = Gtk.MenuItem.new_with_label('Signal graph')
        network_popup.append(signal_item)
        signal_item.connect("activate", self.on_signal_graph)

        network_popup.show_all()
        self.network_popup = network_popup

        self.clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        self.treeview_click_event = None

    def add_column(self, column):
        if column not in self.available_columns:
            if column in self.config["network_list_columns"]:
                self.config["network_list_columns"].remove(column)
            return

        if column not in self.config["network_list_columns"]:
            x = 1
            while True:
                left_column_position = self.columns.index(column) - x
                if self.columns[left_column_position] in self.config["network_list_columns"]:
                    break
                if x < 0:
                    break
                x += 1
            column_position = left_column_position + 1
            self.config["network_list_columns"].insert(column_position, column)
        else:
            column_position = self.config["network_list_columns"].index(column)

        self.treeview.insert_column(self.available_columns[column], column_position)
        self.enabled_columns[column] = self.available_columns[column]

    def remove_column(self, column):
        self.treeview.remove_column(self.enabled_columns[column])
        del self.enabled_columns[column]
        self.config["network_list_columns"].remove(column)

    def on_column_clicked(self, widget, event, num=None):
        self.treeview_click_event = event

        if event.button == 1:
            self.treeview.set_search_column(num)
        elif event.button == 3:
            self.open_column_popup(event)

    def on_columns_changed(self, widget):
        columns = self.treeview.get_columns()
        if len(columns) != len(self.enabled_columns):
            return
        new_list = []
        for column in columns:
            new_list.append(column.get_title())

        self.config["network_list_columns"] = new_list

    def open_column_popup(self, event):
        column_popup = Gtk.Menu()
        for column in self.available_columns:
            item = Gtk.CheckMenuItem.new_with_label(column)
            column_popup.append(item)
            if column in self.enabled_columns:
                item.activate()
            item.connect("activate", self.on_column_activated, column)

        column_popup.show_all()
        column_popup.popup_at_pointer(event)

    def on_column_activated(self, widget, column):
        active = widget.get_active()
        if active:
            self.add_column(column)
        else:
            self.remove_column(column)

    def on_comment_editing_started(self, widget, editable, path):
        editable.connect("editing-done", self.on_comment_editing_done)

    def on_comment_editing_done(self, widget):
        network = self.networks.get_network(self.network_selected)
        network['comment'] = widget.get_text()
        self.add_network(self.network_selected)

    def prepare_network_name(self, ssid, mac):
        """Prepare display name: SSID if available, otherwise MAC"""
        if ssid and ssid.strip():
            name_str = ssid
        else:
            name_str = mac

        try:
            name = self.value_cache['name'][name_str]
        except KeyError:
            name = GObject.Value(GObject.TYPE_STRING, name_str)
            self.value_cache['name'][name_str] = name
        return name

    def prepare_network_type(self, value):
        """Format type as 'Wi-Fi AP', 'Wi-Fi Client', etc."""
        type_display = {
            "infrastructure": "Wi-Fi AP",
            "ad-hoc": "Wi-Fi Ad-Hoc",
            "client": "Wi-Fi Client",
            "probe": "Wi-Fi Client",
            "data": "Wi-Fi Bridged",
            "unknown": "Wi-Fi Device",
        }
        display_value = type_display.get(value.lower(), value)
        try:
            network_type = self.value_cache['type'][display_value]
        except KeyError:
            network_type = GObject.Value(GObject.TYPE_STRING, display_value)
            self.value_cache['type'][display_value] = network_type
        return network_type

    def prepare_network_encryption(self, value):
        """Prepare encryption string"""
        if not value or value.strip() == "":
            crypt_str = "n/a"
        else:
            crypt_str = value

        try:
            crypt = self.value_cache['crypt'][crypt_str]
        except KeyError:
            crypt = GObject.Value(GObject.TYPE_STRING, crypt_str)
            self.value_cache['crypt'][crypt_str] = crypt
        return crypt

    def prepare_network_time(self, value):
        try:
            result = self.value_cache['time'][value]
        except KeyError:
            result = GObject.Value(GObject.TYPE_STRING, utils.format_timestamp(value))
            self.value_cache['time'][value] = result
        return result

    def prepare_network_packets(self, value):
        """Format packet count with human-readable suffix"""
        if value is None or value == 0:
            return GObject.Value(GObject.TYPE_STRING, "0")
        elif value >= 1000000:
            return GObject.Value(GObject.TYPE_STRING, "%.1fM" % (value / 1000000))
        elif value >= 1000:
            return GObject.Value(GObject.TYPE_STRING, "%.1fk" % (value / 1000))
        else:
            return GObject.Value(GObject.TYPE_STRING, str(value))

    def prepare_network_signal(self, value):
        try:
            return self.value_cache['signal'][value]
        except KeyError:
            pass

        if -100 <= value <= 0:
            signal_strength = value + 100
        elif value < -100:
            signal_strength = 0
        elif 1 <= value <= 100:
            signal_strength = value
        else:
            signal_strength = 0

        signal = GObject.Value(GObject.TYPE_INT, value)
        signal_strength = GObject.Value(GObject.TYPE_INT, signal_strength)
        self.value_cache['signal'][value] = (signal, signal_strength)

        return signal, signal_strength

    def prepare_network_channel(self, value):
        try:
            channel = self.value_cache['channel'][value]
        except KeyError:
            channel = GObject.Value(GObject.TYPE_INT, value)
            self.value_cache['channel'][value] = channel
        return channel

    def prepare_network_manufacturer(self, value):
        """Prepare manufacturer string"""
        if not value or value.strip() == "":
            manuf_str = "Unknown"
        else:
            manuf_str = value

        try:
            manuf = self.value_cache['manuf'][manuf_str]
        except KeyError:
            manuf = GObject.Value(GObject.TYPE_STRING, manuf_str)
            self.value_cache['manuf'][manuf_str] = manuf
        return manuf

    def prepare_network_clients(self, value):
        """Prepare clients count"""
        return GObject.Value(GObject.TYPE_INT, value if value else 0)

    def prepare_network_uptime(self, bss_timestamp):
        """Convert BSS timestamp (microseconds) to uptime string"""
        if not bss_timestamp or bss_timestamp == 0:
            return GObject.Value(GObject.TYPE_STRING, "n/a")

        # BSS timestamp is in microseconds
        seconds = bss_timestamp // 1000000
        days = seconds // 86400
        hours = (seconds % 86400) // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60

        if days > 0:
            uptime_str = "%dd %dh %dm %ds" % (days, hours, minutes, secs)
        elif hours > 0:
            uptime_str = "%dh %dm %ds" % (hours, minutes, secs)
        elif minutes > 0:
            uptime_str = "%dm %ds" % (minutes, secs)
        else:
            uptime_str = "%ds" % secs

        try:
            uptime = self.value_cache['uptime'][uptime_str]
        except KeyError:
            uptime = GObject.Value(GObject.TYPE_STRING, uptime_str)
            self.value_cache['uptime'][uptime_str] = uptime
        return uptime

    def prepare_network_qbss(self, value):
        """Prepare QBSS channel usage percentage"""
        if not value or value == 0:
            return GObject.Value(GObject.TYPE_STRING, "n/a")
        return GObject.Value(GObject.TYPE_STRING, "%d%%" % value)

    def prepare_network_address(self, value):
        """Prepare geocoded address string"""
        if not value or not value.strip():
            return GObject.Value(GObject.TYPE_STRING, "")
        return GObject.Value(GObject.TYPE_STRING, value)

    def prepare_network_servers(self, value):
        if len(value) == 0 or value is None:
            servers = None
        else:
            servers_list = []
            for server in value:
                if server.endswith(':2501'):
                    server = server.rsplit(':', 1)[0]
                servers_list.append(server)
            servers_str = ", ".join(sorted(servers_list))

            try:
                servers = self.value_cache['server'][servers_str]
            except KeyError:
                servers = GObject.Value(GObject.TYPE_STRING, servers_str)
                self.value_cache['server'][servers_str] = servers
        return servers

    @staticmethod
    def prepare_network_coordinate(value):
        if value == 0.0:
            return None
        else:
            return value

    def add_network(self, mac):
        network = self.networks.get_network(mac)

        if "signal_dbm" not in network or len(network["signal_dbm"]) != 3:
            signal = 0
        else:
            signal = network["signal_dbm"]["last"]
        signal, signal_strength = self.prepare_network_signal(signal)

        comment = network.get('comment', '') or None

        # Get background color
        bg_color = None

        # Check custom OUI highlights first
        if "custom_oui_highlights" in self.config:
            mac_upper = mac.upper().replace("-", ":")
            for oui_id, oui_data in self.config["custom_oui_highlights"].items():
                if oui_data.get("enabled", False):
                    for oui_prefix in oui_data.get("ouis", []):
                        oui_normalized = oui_prefix.upper().replace("-", ":")
                        if mac_upper.startswith(oui_normalized):
                            bg_color = oui_data.get("color")
                            break
                    if bg_color:
                        break

        # Fall back to device type color
        if bg_color is None:
            network_type = network["type"].lower()
            network_to_device_map = {
                "infrastructure": "wifi_ap",
                "ad-hoc": "wifi_adhoc",
                "client": "wifi_client",
                "probe": "wifi_client",
                "data": "wifi_bridged",
                "unknown": "unknown"
            }

            device_group_enabled = self.config.get("device_group_enabled", {})
            device_group_colors = self.config.get("device_group_colors", {})

            if device_group_enabled.get("wifi", False):
                bg_color = device_group_colors.get("wifi")
            elif "device_type_colors" in self.config:
                device_type = network_to_device_map.get(network_type, "unknown")
                bg_color = self.config["device_type_colors"].get(device_type)

            if bg_color is None and "network_type_colors" in self.config:
                bg_color = self.config["network_type_colors"].get(network_type)

        line = [
            self.prepare_network_name(network["ssid"], mac),       # 0: Name
            self.prepare_network_type(network["type"]),            # 1: Type
            self.prepare_network_encryption(network["crypt"]),     # 2: Encryption
            self.prepare_network_time(network["lasttime"]),        # 3: Last Seen
            self.prepare_network_packets(network.get("packets", 0)),  # 4: Packets
            signal,                                                # 5: Signal dBm
            self.prepare_network_channel(network["channel"]),      # 6: Channel
            self.prepare_network_manufacturer(network.get("manuf", "")),  # 7: Manufacturer
            self.prepare_network_clients(network.get("clients", 0)),  # 8: Clients
            self.prepare_network_uptime(network.get("bss_timestamp", 0)),  # 9: Uptime
            self.prepare_network_address(network.get("address", "")),  # 10: Location
            mac,                                                   # 11: BSSID
            self.prepare_network_time(network["firsttime"]),       # 12: First Seen
            self.prepare_network_coordinate(network["lat"]),       # 13: Latitude
            self.prepare_network_coordinate(network["lon"]),       # 14: Longitude
            comment,                                               # 15: Comment
            self.prepare_network_servers(network["servers"]),      # 16: Servers
            signal_strength,                                       # 17: Signal progress
            bg_color,                                              # 18: Background color
        ]

        try:
            old_line = self.network_lines[mac]
        except:
            old_line = None
        self.network_lines[mac] = line

        if mac in self.network_iter:
            network_iter = self.network_iter[mac]
            num = 0
            for value in line:
                if old_line is not None and old_line.pop(0) == value:
                    num += 1
                    continue
                self.store.set_value(network_iter, num, value)
                num += 1
        else:
            self.network_iter[mac] = self.store.append(line)

            adj = self.scrolled_window.get_vadjustment()
            self.scroll_value = int(adj.get_value())
            if self.scroll_value == 0:
                GLib.idle_add(self.treeview.scroll_to_point, -1, 0)

    def remove_network(self, mac):
        try:
            network_iter = self.network_iter[mac]
        except KeyError:
            return

        self.store.remove(network_iter)
        del (self.network_iter[mac])

    def pause(self):
        self.treeview.freeze_child_notify()
        self.treeview.set_model(None)

    def resume(self):
        self.treeview.set_model(self.store)
        self.treeview.thaw_child_notify()

    def on_treeview_clicked(self, treeview, event):
        if self.treeview_click_event == event:
            return
        x = int(event.x)
        y = int(event.y)
        pthinfo = treeview.get_path_at_pos(x, y)
        if pthinfo is None:
            return

        path, col, cellx, celly = pthinfo
        treeview.grab_focus()
        treeview.set_cursor(path, col, 0)
        network_iter = self.store.get_iter(path)

        # Get MAC from BSSID column (index 11)
        mac = self.store.get_value(network_iter, 11)
        self.network_selected = mac
        self.column_selected = self.columns.index(col.get_title())

        if event.type == Gdk.EventType.DOUBLE_BUTTON_PRESS:
            if self.on_device_activated:
                self.on_device_activated(mac)
            else:
                self.on_locate_marker(None)
        elif event.button == 3:
            self.network_popup.popup(None, None, None, 0, event.button, event.time, )

    def on_locate_marker(self, widget):
        if self.locate_network_on_map is not None:
            self.locate_network_on_map(self.network_selected)

    def on_copy_field(self, widget):
        selected_text = self.get_value_from_cell(self.network_selected, self.column_selected)
        self.set_clipboard(selected_text)

    def on_copy_network(self, widget):
        text = []
        num = 0
        for column in self.available_columns:
            value = self.get_value_from_cell(self.network_selected, num)
            text.append("%s: %s" % (column, value))
            num += 1
        self.set_clipboard('\n'.join(text))

    def set_clipboard(self, text):
        self.clipboard.set_text("%s" % text, -1)
        self.clipboard.store()

    def get_value_from_cell(self, mac, column):
        value = self.network_lines[mac][column]
        try:
            value = value.get_value()
        except AttributeError:
            pass
        return value

    def set_device_activated_callback(self, callback):
        """Set callback for when a device is double-clicked."""
        self.on_device_activated = callback
