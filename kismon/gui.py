#!/usr/bin/env python3
"""
Copyright (c) 2010, Patrick Salecker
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

from kismon.windows import *
from kismon.widgets import *
import kismon.utils as utils

from gi.repository import Gtk
from gi.repository import Gdk
from gi.repository import GLib


class MainWindow(TemplateWindow):
    def __init__(self, config, client_start, client_stop, map, networks, sources, tracks, client_threads, logger):
        TemplateWindow.__init__(self)
        self.config = config
        self.config_window = None
        self.progress_bar_win = None
        self.client_start = client_start
        self.client_stop = client_stop
        self.networks = networks
        self.map = map
        self.tracks = tracks
        self.logger = logger

        if map is not None:
            self.locate_marker = map.locate_marker
        else:
            self.locate_marker = None

        self.export_networks = {}
        self.networks.notify_add_list["export"] = self.export_add_network
        self.networks.notify_remove_list["export"] = self.export_remove_network

        self.network_list = NetworkList(self.networks, self.locate_marker, self.on_signal_graph, config=config)

        self.gtkwin.set_title("Kismon")
        self.gtkwin.connect("window-state-event", self.on_window_state)
        self.gtkwin.connect('configure-event', self.on_configure_event)

        self.gtkwin.set_default_size(self.config["window"]["width"],
                                     self.config["window"]["height"])

        if self.config["window"]["maximized"] is True:
            self.gtkwin.maximize()

        self.network_filter = {}
        self.signal_graphs = {}
        self.sources = sources
        self.client_threads = client_threads

        self.main_vbox = Gtk.VBox()
        self.gtkwin.add(self.main_vbox)
        menubar = self.init_menu()
        self.main_vbox.pack_start(menubar, False, False, 0)

        # Status bar with server/GPS indicators
        self.kismon_statusbar = KismonStatusBar(config=self.config, client_threads=self.client_threads)
        status_frame = Gtk.Frame()
        status_frame.add(self.kismon_statusbar)
        self.main_vbox.pack_start(status_frame, False, False, 0)

        # Set up statusbar click callbacks
        self.kismon_statusbar.set_servers_label_callback(self._on_statusbar_servers_click)
        self.kismon_statusbar.set_server_indicator_callback(self._on_statusbar_server_toggle)
        self.kismon_statusbar.set_sources_label_callback(self._on_statusbar_sources_click)

        # Keep server_tabs for internal functionality (not displayed)
        self.server_tabs = {}
        for server_id in self.client_threads:
            self.add_server_tab(server_id)

        # Filter functionality is available via Settings > Networks Window
        # Keep filter_tab object for filter logic but don't add to notebook
        self.filter_tab = FilterTab(config=self.config,
                                    networks=self.networks,
                                    networks_queue_progress=self.networks_queue_progress)

        # Create log list
        self.log_list = LogList(self.config["window"])

        # Create channel coverage widget
        self.channel_coverage = ChannelCoverage(
            sources_getter=lambda: self.sources,
            logger=self.logger
        )

        # Build the layout - Networks on top, notebook (with tabs) on bottom
        self.paned = Gtk.VPaned()
        self.paned.set_position(400)
        self.paned.add1(self.network_list.widget)

        self.notebook = Gtk.Notebook()
        self.notebook.append_page(self.log_list.widget)
        self.notebook.set_tab_label_text(self.log_list.widget, "Log")
        self.notebook.append_page(self.channel_coverage.widget)
        self.notebook.set_tab_label_text(self.channel_coverage.widget, "Channel Coverage")

        self.paned.add2(self.notebook)
        self.main_vbox.pack_start(self.paned, True, True, 0)

        self.statusbar = Gtk.Statusbar()
        self.statusbar_context = self.statusbar.get_context_id("Starting...")
        self.main_vbox.pack_end(self.statusbar, expand=False, fill=False, padding=0)

        self.gtkwin.show_all()

        # Start channel coverage updates
        self.channel_coverage.start_updates(interval_ms=500)

        # Debug: Check menubar visibility after show_all
        menubar_widget = self.main_vbox.get_children()[0]
        self.logger.info("After show_all - menubar visible: %s, allocated height: %d" %
                         (menubar_widget.get_visible(), menubar_widget.get_allocated_height()))

        self.apply_config()
        self.auto_connect_servers()

    def apply_config(self):
        if self.map is None:
            return
        if self.config["window"]["map_position"] == "widget":
            self.on_map_widget(override=True)
        elif self.config["window"]["map_position"] == "window":
            self.on_map_window(override=True)
        else:
            self.on_map_hide(None)

    def auto_connect_servers(self):
        """Automatically connect to servers that have 'connect on startup' enabled."""
        for server_id, server_config in enumerate(self.config["servers"]):
            if server_config.get('connect', False):
                self.logger.info("Auto-connecting to server %d (%s)" % (
                    server_id + 1, server_config.get('name', server_config['uri'])))
                if server_id in self.server_tabs:
                    self.server_tabs[server_id].set_active(True)

    def on_destroy(self, widget):
        self.logger.debug("Window destroyed")
        if hasattr(self, 'channel_coverage'):
            self.channel_coverage.stop_updates()
        self.gtkwin = None
        Gtk.main_quit()

    def _set_menu_width(self, menu, min_width=200):
        """Set minimum width for a menu to ensure uniform dropdown sizes"""
        menu.set_size_request(min_width, -1)

    def init_menu(self):
        menubar = Gtk.MenuBar()
        menu_min_width = 200  # Uniform width for all dropdown menus

        file_menu = Gtk.Menu()
        self._set_menu_width(file_menu, menu_min_width)
        file_menuitem = Gtk.MenuItem.new_with_label("File")
        file_menuitem.set_submenu(file_menu)

        file_import = Gtk.MenuItem.new_with_mnemonic('_Open')
        file_import.set_label("Import Networks")
        file_import.connect("activate", self.on_file_import)
        file_menu.append(file_import)

        export_menu = Gtk.Menu()
        self._set_menu_width(export_menu, menu_min_width)
        export_menuitem = Gtk.MenuItem.new_with_mnemonic('Save _As')
        export_menuitem.set_label("Export Networks")
        export_menuitem.set_submenu(export_menu)
        file_menu.append(export_menuitem)

        for export_format, extension in (("Kismon", "json"), ("Kismet netxml", "netxml"),
                                         ("Google Earth KMZ", "kmz"), ("MapPoint csv", "csv")):

            menu = Gtk.Menu()
            self._set_menu_width(menu, menu_min_width)
            menuitem = Gtk.MenuItem.new_with_mnemonic('Save _As')
            menuitem.set_label(export_format)
            menuitem.set_submenu(menu)
            export_menu.append(menuitem)

            for amount in ("All", "Filtered"):
                item = Gtk.MenuItem.new_with_label(amount)
                item.connect("activate", self.on_file_export, export_format.lower(), extension, amount)
                menu.append(item)

        sep = Gtk.SeparatorMenuItem()
        file_menu.append(sep)

        exit_menuitem = Gtk.MenuItem.new_with_mnemonic('_Quit')
        exit_menuitem.connect("activate", self.on_destroy)
        file_menu.append(exit_menuitem)

        menubar.append(file_menuitem)
        file_menuitem.show()

        # Settings menu
        settings_menu = Gtk.Menu()
        self._set_menu_width(settings_menu, menu_min_width)
        settings_menuitem = Gtk.MenuItem.new_with_label("Settings")
        settings_menuitem.set_submenu(settings_menu)

        # Settings > General
        general_menuitem = Gtk.MenuItem.new_with_label("General...")
        general_menuitem.connect("activate", self.on_general_settings)
        settings_menu.append(general_menuitem)

        # Settings > Map
        map_menuitem = Gtk.MenuItem.new_with_label("Map...")
        map_menuitem.connect("activate", self.on_map_settings)
        settings_menu.append(map_menuitem)

        # Settings > Networks Window
        netlist_menuitem = Gtk.MenuItem.new_with_label("Networks Window...")
        netlist_menuitem.connect("activate", self.on_network_list_settings)
        settings_menu.append(netlist_menuitem)

        # Settings > Connections
        connections_menuitem = Gtk.MenuItem.new_with_label("Connections...")
        connections_menuitem.connect("activate", self.on_connections_settings)
        settings_menu.append(connections_menuitem)

        # Settings > Kismet
        kismet_menuitem = Gtk.MenuItem.new_with_label("Kismet...")
        kismet_menuitem.connect("activate", self.on_kismet_settings)
        settings_menu.append(kismet_menuitem)

        menubar.append(settings_menuitem)
        settings_menuitem.show()

        # Tools menu
        tools_menu = Gtk.Menu()
        self._set_menu_width(tools_menu, menu_min_width)
        tools_menuitem = Gtk.MenuItem.new_with_label("Tools")
        tools_menuitem.set_submenu(tools_menu)

        download_maps = Gtk.MenuItem.new_with_label("Download Map Tiles...")
        download_maps.connect("activate", self.on_download_maps)
        tools_menu.append(download_maps)

        menubar.append(tools_menuitem)
        tools_menuitem.show()

        help_menu = Gtk.Menu()
        self._set_menu_width(help_menu, menu_min_width)
        help_menuitem = Gtk.MenuItem.new_with_label("Help")
        help_menuitem.set_submenu(help_menu)

        about = Gtk.MenuItem.new_with_mnemonic('_About')
        about.connect("activate", self.on_about_dialog)
        help_menu.append(about)

        check_updates = Gtk.MenuItem.new_with_mnemonic('Check for _Updates')
        check_updates.connect("activate", self.on_check_updates)
        help_menu.append(check_updates)

        menubar.append(help_menuitem)
        help_menuitem.show()

        # Debug: Log menu creation
        self.logger.info("Menu created with %d items" % len(menubar.get_children()))
        for i, child in enumerate(menubar.get_children()):
            self.logger.info("Menu item %d: %s (visible=%s)" % (i, child.get_label(), child.get_visible()))

        return menubar

    def on_network_filter_regexpr(self, widget, key):
        dialog = Gtk.Dialog("%s (regular expression)" % key.upper())
        dialog.set_transient_for(self.gtkwin)
        entry = Gtk.Entry()
        entry.set_width_chars(100)
        entry.set_text(self.config["filter_regexpr"][key])
        hbox = Gtk.HBox()
        hbox.pack_start(Gtk.Label("Regular expression:", True, True, 0), False, 5, 5)
        hbox.pack_end(entry, True, True, 0)
        dialog.vbox.pack_end(hbox, True, True, 0)
        dialog.add_button("Apply", 1)
        dialog.show_all()
        dialog.run()
        regexpr = entry.get_text()
        dialog.destroy()
        self.config["filter_regexpr"][key] = regexpr
        self.networks.apply_filters()
        self.networks_queue_progress()

    def networks_queue_progress(self):
        if self.progress_bar_win is not None:
            return

        self.progress_bar_max = float(len(self.networks.notify_add_queue))
        if self.networks.queue_task:
            self.progress_bar = Gtk.ProgressBar()
            self.progress_bar.set_text("0.0%%, %s networks left" % len(self.networks.notify_add_queue))
            self.progress_bar.set_show_text(True)
            self.progress_bar.set_fraction(0)

            self.progress_bar_win = Gtk.Window()
            self.progress_bar_win.set_title("Adding networks")
            self.progress_bar_win.set_position(Gtk.WindowPosition.CENTER)
            self.progress_bar_win.set_default_size(300, 30)
            self.progress_bar_win.set_modal(True)
            self.progress_bar_win.set_transient_for(self.gtkwin)
            self.progress_bar_win.add(self.progress_bar)
            self.progress_bar_win.show_all()

            def on_delete_event(widget, event):
                return True

            self.progress_bar_win.connect("delete-event", on_delete_event)
            self.progress_bar_win.connect("destroy", self.on_destroy_progress_bar_win)

            GLib.idle_add(self.networks_queue_progress_update)

    def networks_queue_progress_update(self):
        if self.networks.queue_task is None:
            self.progress_bar_win.destroy()
            return False
        progress = 100 / self.progress_bar_max * (self.progress_bar_max - len(self.networks.notify_add_queue))
        self.progress_bar.set_text("%s%%, %s networks left" % (round(progress, 1), len(self.networks.notify_add_queue)))
        self.progress_bar.set_fraction(progress / 100)
        return True

    def on_destroy_progress_bar_win(self, window):
        self.progress_bar_win = None

    def add_server_tab(self, server_id):
        """Create server tab for internal functionality (not displayed visually)"""
        self.server_tabs[server_id] = ServerTab(server_id, self.map, self.config, self.client_threads,
                                                self.client_start, self.client_stop, self.set_server_tab_label,
                                                self.on_server_remove_clicked, window=self.gtkwin, logger=self.logger)
        # Don't append to any visual notebook - just keep for internal use
        self.server_tabs[server_id].set_active()
        # Add indicator to status bar
        self.kismon_statusbar.add_server_indicator(server_id)

    def set_server_tab_label(self, server_id, icon, tooltip):
        """Update server status in the status bar"""
        if icon == 'gtk-connect':
            self.kismon_statusbar.set_server_status(server_id, connected=True)
        elif icon == 'gtk-disconnect':
            self.kismon_statusbar.set_server_status(server_id, connected=False)

    def get_server_tab_widget(self, server_id):
        return self.server_tabs[server_id].widget

    def on_server_remove_clicked(self, widget, server_id):
        """Remove a server"""
        if len(self.server_tabs) == 1:
            # last connection
            dialog = Gtk.Dialog("Info")
            dialog.set_transient_for(self.gtkwin)
            label = Gtk.Label("You can't remove the last connection!")
            area = dialog.get_content_area()
            area.add(label)
            dialog.add_button('gtk-cancel', 1)
            dialog.show_all()
            dialog.run()
            dialog.destroy()
            return

        self.client_stop(server_id)
        self.config['servers'][server_id] = None
        if self.map:
            self.map.remove_track(server_id)
            self.map.remove_marker("server%s" % (server_id + 1))
        self.kismon_statusbar.remove_server_indicator(server_id)
        del self.server_tabs[server_id]

    def on_add_server_clicked(self, widget):
        server_id = len(self.client_threads)
        self.logger.debug("adding server %s" % (server_id + 1))
        self.config['servers'].append(
            {
                'uri': "http://127.0.0.1:2501",
                'username': '',
                'password': '',
                'name': '',
                'id': server_id
            }
        )
        self.client_start(server_id)
        self.add_server_tab(server_id)
        # Open the edit dialog so user can configure the connection
        if server_id in self.server_tabs:
            self.server_tabs[server_id].on_server_edit(None)

    def on_map_hide(self, widget):
        self.config["window"]["map_position"] = "hide"

    def on_map_window(self, widget=None, override=False):
        if (widget is not None and widget.get_active()) or override is True:
            try:
                self.map_window.gtkwin.hide()
                self.map_window.gtkwin.show()
                return
            except:
                pass
            self.config["window"]["map_position"] = "window"
            self.map_window = MapWindow(self.map)
            self.map_window.gtkwin.show_all()
        else:
            try:
                self.map_window.gtkwin.destroy()
            except AttributeError:
                pass

    def on_map_widget(self, widget=None, override=False):
        map_widget = self.map.widget
        if (widget is not None and widget.get_active()) or override is True:
            if self.config["window"]["map_position"] == "widget" and self.notebook.page_num(map_widget) != -1:
                # the widget is already attached
                return
            self.config["window"]["map_position"] = "widget"
            # Insert map at position after server tabs but before Server Alerts/Log
            # Tab order: [Server tabs] / Map / Server Alerts / Log
            insert_pos = len(self.server_tabs)
            self.notebook.insert_page(map_widget, Gtk.Label(label="Map"), insert_pos)
            map_widget.show_all()
            self.map.set_last_from_config()
            self.notebook.set_current_page(insert_pos)
        else:
            page = self.notebook.page_num(map_widget)
            if page >= 0:
                self.notebook.remove_page(page)

    def on_about_dialog(self, widget):
        dialog = Gtk.AboutDialog()
        dialog.set_transient_for(self.gtkwin)
        dialog.set_modal(True)

        dialog.set_program_name("Kismon")
        dialog.set_version("v" + utils.get_version())
        dialog.set_comments(
            "A GUI client for Kismet wireless network detector.\n\n"
            "Features:\n"
            "• Real-time network monitoring\n"
            "• Interactive map with GPS tracking\n"
            "• Network filtering and search\n"
            "• Signal strength graphs\n"
            "• Export to various formats"
        )

        dialog.set_website("https://github.com/FadeVT/kismon")
        dialog.set_website_label("GitHub Repository")

        dialog.set_authors([
            "Patrick Salecker (Original Author)",
            "FadeVT (Windows Fork Maintainer)",
        ])

        dialog.set_copyright(
            "(c) 2010-2019 Patrick Salecker\n"
            "(c) 2024-2026 FadeVT (Windows Fork)"
        )

        dialog.set_license(
            "BSD 3-Clause License\n\n"
            "Redistribution and use in source and binary forms, with or without "
            "modification, are permitted provided that the following conditions are met:\n\n"
            "1. Redistributions of source code must retain the above copyright notice.\n"
            "2. Redistributions in binary form must reproduce the above copyright notice.\n"
            "3. Neither the name of the copyright holder nor the names of its contributors "
            "may be used to endorse or promote products derived from this software."
        )
        dialog.set_wrap_license(True)

        dialog.set_logo_icon_name("network-wireless")

        dialog.run()
        dialog.destroy()

    def on_check_updates(self, widget):
        has_update, latest, release_url, installer_url, error = utils.check_for_updates()

        if error:
            dialog = Gtk.MessageDialog(
                transient_for=self.gtkwin,
                message_type=Gtk.MessageType.ERROR,
                buttons=Gtk.ButtonsType.OK,
                text="Update Check Failed"
            )
            dialog.format_secondary_text(str(error))
            dialog.run()
            dialog.destroy()
            return

        if not has_update:
            dialog = Gtk.MessageDialog(
                transient_for=self.gtkwin,
                message_type=Gtk.MessageType.INFO,
                buttons=Gtk.ButtonsType.OK,
                text="You're up to date!"
            )
            dialog.format_secondary_text(
                "Version %s is the latest version." % utils.get_version()
            )
            dialog.run()
            dialog.destroy()
            return

        # Update available - ask user if they want to install
        if installer_url:
            dialog = Gtk.MessageDialog(
                transient_for=self.gtkwin,
                message_type=Gtk.MessageType.QUESTION,
                buttons=Gtk.ButtonsType.YES_NO,
                text="Update Available: v%s" % latest
            )
            dialog.format_secondary_text(
                "Current version: v%s\n\nWould you like to download and install the update now?" % utils.get_version()
            )
            response = dialog.run()
            dialog.destroy()

            if response == Gtk.ResponseType.YES:
                self._download_and_install_update(installer_url)
        else:
            # No installer found, just show the release URL
            dialog = Gtk.MessageDialog(
                transient_for=self.gtkwin,
                message_type=Gtk.MessageType.INFO,
                buttons=Gtk.ButtonsType.OK,
                text="Update Available: v%s" % latest
            )
            dialog.format_secondary_text(
                "Current version: v%s\n\nNo installer found. Please download manually:\n%s" % (utils.get_version(), release_url)
            )
            dialog.run()
            dialog.destroy()

    def _download_and_install_update(self, installer_url):
        """Download and install update with progress dialog."""
        # Create progress dialog
        progress_dialog = Gtk.Dialog(
            title="Downloading Update",
            transient_for=self.gtkwin,
            modal=True
        )
        progress_dialog.set_default_size(300, 100)

        content = progress_dialog.get_content_area()
        label = Gtk.Label(label="Downloading update...")
        label.set_margin_top(10)
        label.set_margin_bottom(5)
        content.add(label)

        progress_bar = Gtk.ProgressBar()
        progress_bar.set_margin_start(20)
        progress_bar.set_margin_end(20)
        progress_bar.set_margin_bottom(10)
        content.add(progress_bar)

        progress_dialog.show_all()

        def update_progress(downloaded, total):
            fraction = downloaded / total if total else 0
            GLib.idle_add(progress_bar.set_fraction, fraction)
            GLib.idle_add(label.set_text, "Downloading: %d%%" % int(fraction * 100))

        def do_download():
            success, error = utils.download_and_install_update(installer_url, update_progress)
            GLib.idle_add(on_download_complete, success, error)

        def on_download_complete(success, error):
            progress_dialog.destroy()
            if success:
                # Close the application to let installer run
                Gtk.main_quit()
            else:
                error_dialog = Gtk.MessageDialog(
                    transient_for=self.gtkwin,
                    message_type=Gtk.MessageType.ERROR,
                    buttons=Gtk.ButtonsType.OK,
                    text="Update Failed"
                )
                error_dialog.format_secondary_text(str(error))
                error_dialog.run()
                error_dialog.destroy()

        # Run download in background thread
        import threading
        thread = threading.Thread(target=do_download)
        thread.daemon = True
        thread.start()

    def on_window_state(self, window, event):
        if event.new_window_state == Gdk.WindowState.MAXIMIZED:
            self.config["window"]["maximized"] = True
        else:
            self.config["window"]["maximized"] = False

    def on_configure_event(self, widget, event):
        width, height = self.gtkwin.get_size()
        self.config["window"]["width"] = width
        self.config["window"]["height"] = height

    def on_config_window(self, widget):
        if self.config_window is not None:
            try:
                self.config_window.gtkwin.hide()
                self.config_window.gtkwin.show()
                return
            except:
                pass

        self.config_window = ConfigWindow(self)

    def on_download_maps(self, widget):
        if self.map is None:
            dialog = Gtk.MessageDialog(
                transient_for=self.gtkwin,
                flags=0,
                message_type=Gtk.MessageType.ERROR,
                buttons=Gtk.ButtonsType.OK,
                text="Map Disabled"
            )
            dialog.format_secondary_text("Map functionality is not available. Cannot download tiles.")
            dialog.run()
            dialog.destroy()
            return

        MapDownloadWindow(self.map, self.config)

    def on_signal_graph(self, widget):
        mac = self.network_list.network_selected
        signal_window = SignalWindow(mac, self.on_signal_graph_destroy, seconds=self.config['window']['signal_window_seconds'])
        self.signal_graphs[mac] = signal_window

    def on_signal_graph_destroy(self, window, mac):
        del self.signal_graphs[mac]

    def on_file_import(self, widget):
        file_import_window = FileImportWindow(self.networks, self.networks_queue_progress)
        file_import_window.gtkwin.set_transient_for(self.gtkwin)
        file_import_window.gtkwin.set_modal(True)

    def on_file_export(self, widget, export_format, extension, amount):
        dialog = Gtk.FileChooserDialog(title="Export as %s" % export_format,
                                       action=Gtk.FileChooserAction.SAVE)
        dialog.set_transient_for(self.gtkwin)
        dialog.add_button('gtk-save', Gtk.ResponseType.OK)
        dialog.add_button('gtk-cancel', Gtk.ResponseType.CANCEL)
        dialog.set_do_overwrite_confirmation(True)
        dialog.set_current_name("kismon.%s" % extension)

        filename = False
        if dialog.run() == Gtk.ResponseType.OK:
            filename = dialog.get_filename()
        dialog.destroy()
        if not filename:
            return

        if amount == "Filtered":
            networks = []
            for mac in self.export_networks:
                if self.export_networks[mac] is True:
                    networks.append(mac)
            filtered = True
        else:
            networks = None
            filtered = False

        self.networks.export_networks(export_format, filename, networks, self.tracks, filtered)

    def export_add_network(self, mac):
        self.export_networks[mac] = True

    def export_remove_network(self, mac):
        self.export_networks[mac] = False

    def on_general_settings(self, widget):
        """Open General settings dialog"""
        dialog = Gtk.Dialog(title="General Settings")
        dialog.set_transient_for(self.gtkwin)
        dialog.set_default_size(640, 360)  # 16:9 aspect ratio

        box = dialog.get_content_area()
        box.set_spacing(10)
        box.set_margin_start(10)
        box.set_margin_end(10)
        box.set_margin_top(10)
        box.set_margin_bottom(10)

        # Log List frame
        log_frame = Gtk.Frame(label="Log List")
        box.pack_start(log_frame, False, False, 0)
        log_hbox = Gtk.HBox(spacing=5)
        log_hbox.set_margin_start(10)
        log_hbox.set_margin_end(10)
        log_hbox.set_margin_top(5)
        log_hbox.set_margin_bottom(5)
        log_frame.add(log_hbox)

        log_hbox.pack_start(Gtk.Label(label="Max rows:"), False, False, 0)
        log_spin = Gtk.SpinButton()
        log_spin.set_numeric(True)
        log_spin.set_increments(1, 100)
        log_spin.set_range(-1, 99999)
        log_spin.set_value(self.config["window"]["log_list_max"])
        log_spin.connect("value-changed", self._on_log_list_max_changed)
        log_hbox.pack_start(log_spin, False, False, 0)
        log_hbox.pack_start(Gtk.Label(label="(-1 = unlimited, 0 = disable)"), False, False, 0)

        # Autosave frame
        save_frame = Gtk.Frame(label="Autosave")
        box.pack_start(save_frame, False, False, 0)
        save_hbox = Gtk.HBox(spacing=5)
        save_hbox.set_margin_start(10)
        save_hbox.set_margin_end(10)
        save_hbox.set_margin_top(5)
        save_hbox.set_margin_bottom(5)
        save_frame.add(save_hbox)

        save_hbox.pack_start(Gtk.Label(label="Save networks every (minutes):"), False, False, 0)
        save_spin = Gtk.SpinButton()
        save_spin.set_numeric(True)
        save_spin.set_increments(1, 10)
        save_spin.set_range(0, 99999)
        save_spin.set_value(self.config["networks"]["autosave"])
        save_spin.connect("value-changed", self._on_autosave_changed)
        save_hbox.pack_start(save_spin, False, False, 0)
        save_hbox.pack_start(Gtk.Label(label="(0 = disable)"), False, False, 0)

        # Tracks frame
        tracks_frame = Gtk.Frame(label="Tracks")
        box.pack_start(tracks_frame, False, False, 0)
        tracks_vbox = Gtk.VBox()
        tracks_vbox.set_margin_start(10)
        tracks_vbox.set_margin_end(10)
        tracks_vbox.set_margin_top(5)
        tracks_vbox.set_margin_bottom(5)
        tracks_frame.add(tracks_vbox)

        store_tracks = Gtk.CheckButton(label="Store GPS Tracks")
        if 'tracks' in self.config and self.config['tracks'].get('store', False):
            store_tracks.set_active(True)
        store_tracks.connect("toggled", self._on_tracks_store_changed)
        tracks_vbox.pack_start(store_tracks, False, False, 0)

        # Theme frame
        theme_frame = Gtk.Frame(label="Theme")
        box.pack_start(theme_frame, False, False, 0)
        theme_vbox = Gtk.VBox()
        theme_vbox.set_margin_start(10)
        theme_vbox.set_margin_end(10)
        theme_vbox.set_margin_top(5)
        theme_vbox.set_margin_bottom(5)
        theme_frame.add(theme_vbox)

        light_radio = Gtk.RadioButton(group=None, label="Light Mode")
        dark_radio = Gtk.RadioButton(group=light_radio, label="Dark Mode")
        if self.config["window"].get("theme", "light") == "dark":
            dark_radio.set_active(True)
        else:
            light_radio.set_active(True)
        light_radio.connect("toggled", self._on_theme_changed, "light")
        dark_radio.connect("toggled", self._on_theme_changed, "dark")
        theme_vbox.pack_start(light_radio, False, False, 0)
        theme_vbox.pack_start(dark_radio, False, False, 0)

        dialog.add_button("Close", Gtk.ResponseType.CLOSE)
        dialog.show_all()
        dialog.run()
        dialog.destroy()

    def _on_log_list_max_changed(self, widget):
        self.config["window"]["log_list_max"] = int(widget.get_value())
        self.log_list.cleanup(0)

    def _on_autosave_changed(self, widget):
        self.config["networks"]["autosave"] = int(widget.get_value())
        self.networks.set_autosave(self.config["networks"]["autosave"])

    def _on_tracks_store_changed(self, widget):
        if 'tracks' not in self.config:
            self.config['tracks'] = {}
        self.config["tracks"]["store"] = widget.get_active()

    def _on_theme_changed(self, widget, theme):
        if widget.get_active():
            self.config["window"]["theme"] = theme
            settings = Gtk.Settings.get_default()
            settings.set_property("gtk-application-prefer-dark-theme", theme == "dark")

    def on_map_settings(self, widget):
        """Open Map settings dialog"""
        dialog = Gtk.Dialog(title="Map Settings")
        dialog.set_transient_for(self.gtkwin)
        dialog.set_default_size(800, 450)  # 16:9 aspect ratio

        box = dialog.get_content_area()
        box.set_spacing(10)
        box.set_margin_start(10)
        box.set_margin_end(10)
        box.set_margin_top(10)
        box.set_margin_bottom(10)

        if self.map is None:
            box.pack_start(Gtk.Label(label="Map functionality is disabled."), False, False, 0)
            dialog.add_button("Close", Gtk.ResponseType.CLOSE)
            dialog.show_all()
            dialog.run()
            dialog.destroy()
            return

        # GPS Track Controls frame
        track_frame = Gtk.Frame(label="GPS Track")
        box.pack_start(track_frame, False, False, 0)
        track_vbox = Gtk.VBox(spacing=5)
        track_vbox.set_margin_start(10)
        track_vbox.set_margin_end(10)
        track_vbox.set_margin_top(5)
        track_vbox.set_margin_bottom(5)
        track_frame.add(track_vbox)

        show_track = Gtk.CheckButton(label="Show GPS Track")
        show_track.set_active(True)
        show_track.connect("toggled", self.on_track_toggle)
        track_vbox.pack_start(show_track, False, False, 0)

        track_btn_box = Gtk.HBox(spacing=10)
        track_vbox.pack_start(track_btn_box, False, False, 0)

        reset_btn = Gtk.Button(label="Reset Track")
        reset_btn.connect("clicked", lambda w: self.on_track_reset(None))
        track_btn_box.pack_start(reset_btn, False, False, 0)

        jump_btn = Gtk.Button(label="Jump to GPS")
        jump_btn.connect("clicked", lambda w: self.on_jump_to_gps(None))
        track_btn_box.pack_start(jump_btn, False, False, 0)

        # Position frame
        pos_frame = Gtk.Frame(label="Map Position")
        box.pack_start(pos_frame, False, False, 0)
        pos_vbox = Gtk.VBox()
        pos_vbox.set_margin_start(10)
        pos_vbox.set_margin_end(10)
        pos_vbox.set_margin_top(5)
        pos_vbox.set_margin_bottom(5)
        pos_frame.add(pos_vbox)

        map_widget_radio = Gtk.RadioButton(group=None, label="In main window (default)")
        map_window_radio = Gtk.RadioButton(group=map_widget_radio, label="In separate window")
        map_hide_radio = Gtk.RadioButton(group=map_widget_radio, label="Hide")

        if self.config["window"]["map_position"] == "widget":
            map_widget_radio.set_active(True)
        elif self.config["window"]["map_position"] == "window":
            map_window_radio.set_active(True)
        else:
            map_hide_radio.set_active(True)

        map_widget_radio.connect("toggled", self.on_map_widget)
        map_window_radio.connect("toggled", self.on_map_window)
        map_hide_radio.connect("toggled", self.on_map_hide)

        pos_vbox.pack_start(map_widget_radio, False, False, 0)
        pos_vbox.pack_start(map_window_radio, False, False, 0)
        pos_vbox.pack_start(map_hide_radio, False, False, 0)

        # Source frame
        source_frame = Gtk.Frame(label="Map Source")
        box.pack_start(source_frame, False, False, 0)
        source_vbox = Gtk.VBox()
        source_vbox.set_margin_start(10)
        source_vbox.set_margin_end(10)
        source_vbox.set_margin_top(5)
        source_vbox.set_margin_bottom(5)
        source_frame.add(source_vbox)

        osm_radio = Gtk.RadioButton(group=None, label="OpenStreetMap (default)")
        ocm_radio = Gtk.RadioButton(group=osm_radio, label="OpenCycleMap")
        custom_radio = Gtk.RadioButton(group=osm_radio, label="Custom tile source")

        if self.config["map"]["source"] == "openstreetmap":
            osm_radio.set_active(True)
        elif self.config["map"]["source"] == "opencyclemap":
            ocm_radio.set_active(True)
        else:
            custom_radio.set_active(True)

        def on_source_changed(widget, source):
            if widget.get_active():
                self.map.change_source(source)
                if self.config["window"]["map_position"] == "widget":
                    self.on_map_widget(None, True)

        osm_radio.connect("toggled", on_source_changed, "openstreetmap")
        ocm_radio.connect("toggled", on_source_changed, "opencyclemap")
        custom_radio.connect("toggled", on_source_changed, "custom")

        source_vbox.pack_start(osm_radio, False, False, 0)
        source_vbox.pack_start(ocm_radio, False, False, 0)
        source_vbox.pack_start(custom_radio, False, False, 0)

        # Custom URL entry
        url_hbox = Gtk.HBox(spacing=5)
        source_vbox.pack_start(url_hbox, False, False, 0)
        url_hbox.pack_start(Gtk.Label(label="URL:"), False, False, 0)
        url_entry = Gtk.Entry()
        url_entry.set_width_chars(40)
        url_entry.set_text(self.config["map"]["custom_source_url"])
        url_entry.connect("changed", lambda w: self.config["map"].__setitem__("custom_source_url", w.get_text()))
        url_hbox.pack_start(url_entry, True, True, 0)

        # Performance frame
        perf_frame = Gtk.Frame(label="Performance")
        box.pack_start(perf_frame, False, False, 0)
        perf_vbox = Gtk.VBox()
        perf_vbox.set_margin_start(10)
        perf_vbox.set_margin_end(10)
        perf_vbox.set_margin_top(5)
        perf_vbox.set_margin_bottom(5)
        perf_frame.add(perf_vbox)

        update_markers = Gtk.CheckButton(label="Update marker positions")
        update_markers.set_active(self.config["map"].get("update_marker_positions", True))
        update_markers.connect("toggled", lambda w: self.config["map"].__setitem__("update_marker_positions", w.get_active()))
        perf_vbox.pack_start(update_markers, False, False, 0)

        dialog.add_button("Close", Gtk.ResponseType.CLOSE)
        dialog.show_all()
        dialog.run()
        dialog.destroy()

    def on_network_list_settings(self, widget):
        """Open Networks Window settings dialog with tabs"""
        dialog = Gtk.Dialog(title="Networks Window Settings")
        dialog.set_transient_for(self.gtkwin)
        dialog.set_default_size(800, 450)  # 16:9 aspect ratio

        box = dialog.get_content_area()

        notebook = Gtk.Notebook()
        box.pack_start(notebook, True, True, 0)

        # === Layout Tab (columns - first tab) ===
        columns_box = Gtk.VBox(spacing=10)
        columns_box.set_margin_start(15)
        columns_box.set_margin_end(15)
        columns_box.set_margin_top(15)
        columns_box.set_margin_bottom(15)
        notebook.append_page(columns_box, Gtk.Label(label="Layout"))

        columns_label = Gtk.Label()
        columns_label.set_markup("<b>Configure List Columns</b>\n"
                                "Select which columns to show and arrange their order.")
        columns_label.set_line_wrap(True)
        columns_box.pack_start(columns_label, False, False, 0)

        # Column list with checkboxes
        columns_hbox = Gtk.HBox(spacing=10)
        columns_box.pack_start(columns_hbox, True, True, 0)

        # ListStore: visible, column_name
        column_store = Gtk.ListStore(bool, str)
        all_columns = self.network_list.columns
        enabled_columns = self.config.get('network_list_columns', list(all_columns))

        for col in all_columns:
            column_store.append([col in enabled_columns, col])

        column_tree = Gtk.TreeView(model=column_store)
        column_tree.set_reorderable(True)

        # Checkbox column
        toggle_renderer = Gtk.CellRendererToggle()
        toggle_renderer.connect("toggled", self._on_column_toggled, column_store)
        toggle_col = Gtk.TreeViewColumn("Show", toggle_renderer, active=0)
        column_tree.append_column(toggle_col)

        # Column name
        text_renderer = Gtk.CellRendererText()
        name_col = Gtk.TreeViewColumn("Column", text_renderer, text=1)
        column_tree.append_column(name_col)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.add(column_tree)
        columns_hbox.pack_start(scroll, True, True, 0)

        # Up/Down buttons
        btn_vbox = Gtk.VBox(spacing=5)
        columns_hbox.pack_start(btn_vbox, False, False, 0)

        up_btn = Gtk.Button(label="Move Up")
        up_btn.connect("clicked", self._on_column_move_up, column_tree)
        btn_vbox.pack_start(up_btn, False, False, 0)

        down_btn = Gtk.Button(label="Move Down")
        down_btn.connect("clicked", self._on_column_move_down, column_tree)
        btn_vbox.pack_start(down_btn, False, False, 0)

        # Apply button
        apply_btn = Gtk.Button(label="Apply Changes")
        apply_btn.connect("clicked", self._on_apply_columns, column_store)
        columns_box.pack_start(apply_btn, False, False, 0)

        # === Appearance Tab (colors - second tab) ===
        colors_box = Gtk.VBox(spacing=10)
        colors_box.set_margin_start(15)
        colors_box.set_margin_end(15)
        colors_box.set_margin_top(15)
        colors_box.set_margin_bottom(15)
        notebook.append_page(colors_box, Gtk.Label(label="Appearance"))

        colors_label = Gtk.Label()
        colors_label.set_markup("<b>Device Row Highlighting</b>\n"
                               "Customize row colors by device type. Enable group coloring to apply one color to all devices in a group.")
        colors_label.set_line_wrap(True)
        colors_box.pack_start(colors_label, False, False, 0)

        # Scrollable area for the grouped color options
        colors_scroll = Gtk.ScrolledWindow()
        colors_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        colors_scroll.set_min_content_height(300)
        colors_box.pack_start(colors_scroll, True, True, 0)

        main_vbox = Gtk.VBox(spacing=10)
        main_vbox.set_margin_top(10)
        main_vbox.set_margin_bottom(10)
        main_vbox.set_margin_start(5)
        main_vbox.set_margin_end(5)
        colors_scroll.add(main_vbox)

        # Define device groups
        device_groups = {
            "wifi": {
                "label": "Wi-Fi",
                "default_color": "#90EE90",
                "types": ["wifi_ap", "wifi_adhoc", "wifi_client", "wifi_bridged", "wifi_wds", "wpa_handshake"]
            },
            "bluetooth": {
                "label": "Bluetooth",
                "default_color": "#DDA0DD",
                "types": ["bluetooth", "bluetooth_bredr", "bluetooth_ble"]
            },
            "rtlsdr": {
                "label": "RTL-SDR",
                "default_color": "#F0E68C",
                "types": ["rtl433", "rtladsb", "rtlamr"]
            },
            "other": {
                "label": "Other Devices",
                "default_color": "#20B2AA",
                "types": ["zwave", "meter", "sensor", "switch", "802.15.4"]
            },
            "status": {
                "label": "Status",
                "default_color": "#00FF7F",
                "types": ["active", "unknown"]
            }
        }

        # Device type display names
        device_type_display_names = {
            "wifi_ap": "Wi-Fi AP",
            "wifi_adhoc": "Wi-Fi Ad-hoc",
            "wifi_client": "Wi-Fi Client",
            "wifi_bridged": "Wi-Fi Bridged",
            "wifi_wds": "Wi-Fi WDS",
            "wpa_handshake": "WPA Handshake",
            "bluetooth": "Bluetooth Device",
            "bluetooth_bredr": "Bluetooth BR/EDR",
            "bluetooth_ble": "Bluetooth BLE",
            "rtl433": "RTL433 Device",
            "rtladsb": "ADSB Aircraft",
            "rtlamr": "AMR Meter",
            "zwave": "Z-Wave Device",
            "meter": "Meter Device",
            "sensor": "Sensor Device",
            "switch": "Switch Device",
            "802.15.4": "802.15.4/Zigbee",
            "active": "Active Device",
            "unknown": "Unknown"
        }

        # Default device type colors
        default_device_colors = {
            "wifi_ap": "#90EE90", "wifi_adhoc": "#98FB98", "wifi_client": "#FFDAB9",
            "wifi_bridged": "#87CEEB", "wifi_wds": "#B0C4DE", "wpa_handshake": "#FFD700",
            "bluetooth": "#DDA0DD", "bluetooth_bredr": "#DA70D6", "bluetooth_ble": "#EE82EE",
            "rtl433": "#F0E68C", "rtladsb": "#87CEFA", "rtlamr": "#FFA07A",
            "zwave": "#20B2AA", "meter": "#FFE4B5", "sensor": "#E6E6FA",
            "switch": "#F5DEB3", "802.15.4": "#98D8C8",
            "active": "#00FF7F", "unknown": "#D3D3D3"
        }

        # Ensure configs exist
        if "device_type_colors" not in self.config:
            self.config["device_type_colors"] = default_device_colors.copy()
        if "device_group_colors" not in self.config:
            self.config["device_group_colors"] = {g: info["default_color"] for g, info in device_groups.items()}
        if "device_group_enabled" not in self.config:
            self.config["device_group_enabled"] = {g: False for g in device_groups}

        # Legacy compatibility for network type colors
        if "network_type_colors" not in self.config:
            self.config["network_type_colors"] = {
                "infrastructure": "#90EE90", "ad-hoc": "#FFB6C1", "probe": "#87CEEB",
                "data": "#DDA0DD", "unknown": "#D3D3D3", "client": "#FFDAB9"
            }

        color_buttons = {}
        group_checkboxes = {}
        group_color_buttons = {}

        # Create grouped frames
        for group_id, group_info in device_groups.items():
            frame = Gtk.Frame()
            frame.set_label(group_info["label"])
            main_vbox.pack_start(frame, False, False, 0)

            frame_vbox = Gtk.VBox(spacing=5)
            frame_vbox.set_margin_start(10)
            frame_vbox.set_margin_end(10)
            frame_vbox.set_margin_top(5)
            frame_vbox.set_margin_bottom(8)
            frame.add(frame_vbox)

            # Group color row
            group_hbox = Gtk.HBox(spacing=10)
            frame_vbox.pack_start(group_hbox, False, False, 0)

            group_check = Gtk.CheckButton.new_with_label("Use group color:")
            group_check.set_active(self.config["device_group_enabled"].get(group_id, False))
            group_hbox.pack_start(group_check, False, False, 0)
            group_checkboxes[group_id] = group_check

            group_color = Gdk.RGBA()
            group_color.parse(self.config["device_group_colors"].get(group_id, group_info["default_color"]))
            group_color_btn = Gtk.ColorButton()
            group_color_btn.set_rgba(group_color)
            group_hbox.pack_start(group_color_btn, False, False, 0)
            group_color_buttons[group_id] = group_color_btn

            # Separator
            sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
            frame_vbox.pack_start(sep, False, False, 2)

            # Individual device type colors in a grid
            grid = Gtk.Grid()
            grid.set_row_spacing(4)
            grid.set_column_spacing(10)
            frame_vbox.pack_start(grid, False, False, 0)

            row = 0
            for device_type in group_info["types"]:
                if device_type not in self.config["device_type_colors"]:
                    self.config["device_type_colors"][device_type] = default_device_colors.get(device_type, "#D3D3D3")

                display_name = device_type_display_names.get(device_type, device_type.replace("_", " ").title())
                label = Gtk.Label(label="  " + display_name + ":")
                label.set_property("xalign", 0)
                grid.attach(label, 0, row, 1, 1)

                color = Gdk.RGBA()
                color.parse(self.config["device_type_colors"].get(device_type, default_device_colors.get(device_type, "#D3D3D3")))
                color_btn = Gtk.ColorButton()
                color_btn.set_rgba(color)
                color_btn.connect("color-set", self._on_device_color_changed, device_type)
                grid.attach(color_btn, 1, row, 1, 1)
                color_buttons[device_type] = color_btn

                # Disable individual buttons if group coloring is enabled
                color_btn.set_sensitive(not self.config["device_group_enabled"].get(group_id, False))
                row += 1

            # Connect group checkbox to enable/disable individual buttons
            group_check.connect("toggled", self._on_group_color_toggled, group_id, group_info["types"], color_buttons, group_color_btn)
            group_color_btn.connect("color-set", self._on_group_color_changed, group_id, group_info["types"], color_buttons)

        # Reset button
        reset_btn = Gtk.Button(label="Reset to Defaults")
        colors_box.pack_start(reset_btn, False, False, 10)
        reset_btn.connect("clicked", lambda w: self._on_reset_device_colors(
            color_buttons, default_device_colors, group_checkboxes, group_color_buttons, device_groups))

        # === Custom OUI Highlighting Section ===
        oui_sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        colors_box.pack_start(oui_sep, False, False, 5)

        oui_label = Gtk.Label()
        oui_label.set_markup("<b>Custom OUI Highlighting</b>\n"
                            "Highlight devices by manufacturer (OUI prefix). Useful for detecting specific device types like body cameras.")
        oui_label.set_line_wrap(True)
        colors_box.pack_start(oui_label, False, False, 0)

        # Ensure custom_oui_highlights exists in config
        if "custom_oui_highlights" not in self.config:
            self.config["custom_oui_highlights"] = {}

        # OUI highlights list in a frame
        oui_frame = Gtk.Frame()
        colors_box.pack_start(oui_frame, False, False, 0)

        oui_vbox = Gtk.VBox(spacing=5)
        oui_vbox.set_margin_start(10)
        oui_vbox.set_margin_end(10)
        oui_vbox.set_margin_top(5)
        oui_vbox.set_margin_bottom(8)
        oui_frame.add(oui_vbox)

        # ListStore: id, enabled, name, ouis_text, color
        oui_store = Gtk.ListStore(str, bool, str, str, str)
        for oui_id, oui_data in self.config["custom_oui_highlights"].items():
            ouis_text = ", ".join(oui_data.get("ouis", []))
            oui_store.append([
                oui_id,
                oui_data.get("enabled", False),
                oui_data.get("name", ""),
                ouis_text,
                oui_data.get("color", "#FFFFFF")
            ])

        oui_tree = Gtk.TreeView(model=oui_store)
        oui_tree.set_headers_visible(True)

        # Enabled column (toggle)
        enabled_renderer = Gtk.CellRendererToggle()
        enabled_renderer.connect("toggled", self._on_oui_enabled_toggled, oui_store)
        enabled_col = Gtk.TreeViewColumn("On", enabled_renderer, active=1)
        oui_tree.append_column(enabled_col)

        # Name column
        name_renderer = Gtk.CellRendererText()
        name_col = Gtk.TreeViewColumn("Name", name_renderer, text=2)
        name_col.set_min_width(120)
        oui_tree.append_column(name_col)

        # OUIs column
        ouis_renderer = Gtk.CellRendererText()
        ouis_col = Gtk.TreeViewColumn("OUI Prefixes", ouis_renderer, text=3)
        ouis_col.set_min_width(200)
        oui_tree.append_column(ouis_col)

        # Color column (shows color as background)
        color_renderer = Gtk.CellRendererText()
        color_col = Gtk.TreeViewColumn("Color", color_renderer, text=4)
        color_col.set_cell_data_func(color_renderer, self._oui_color_cell_func)
        oui_tree.append_column(color_col)

        oui_scroll = Gtk.ScrolledWindow()
        oui_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        oui_scroll.set_min_content_height(100)
        oui_scroll.add(oui_tree)
        oui_vbox.pack_start(oui_scroll, True, True, 0)

        # Buttons row
        oui_btn_box = Gtk.HBox(spacing=5)
        oui_vbox.pack_start(oui_btn_box, False, False, 0)

        add_oui_btn = Gtk.Button(label="Add")
        add_oui_btn.connect("clicked", self._on_add_oui_highlight, oui_store)
        oui_btn_box.pack_start(add_oui_btn, False, False, 0)

        edit_oui_btn = Gtk.Button(label="Edit")
        edit_oui_btn.connect("clicked", self._on_edit_oui_highlight, oui_tree, oui_store)
        oui_btn_box.pack_start(edit_oui_btn, False, False, 0)

        remove_oui_btn = Gtk.Button(label="Remove")
        remove_oui_btn.connect("clicked", self._on_remove_oui_highlight, oui_tree, oui_store)
        oui_btn_box.pack_start(remove_oui_btn, False, False, 0)

        # === Filters Tab (third tab) ===
        filters_box = Gtk.VBox(spacing=10)
        filters_box.set_margin_start(15)
        filters_box.set_margin_end(15)
        filters_box.set_margin_top(15)
        filters_box.set_margin_bottom(15)
        notebook.append_page(filters_box, Gtk.Label(label="Filters"))

        filters_label = Gtk.Label()
        filters_label.set_markup("<b>Device Filters</b>\n"
                                "Configure which devices to display. PHY type is the primary filter.")
        filters_label.set_line_wrap(True)
        filters_box.pack_start(filters_label, False, False, 0)

        # Filters grid - holds the filter frames horizontally
        filters_grid = Gtk.Grid()
        filters_grid.set_column_spacing(15)
        filters_grid.set_row_spacing(10)
        filters_box.pack_start(filters_grid, True, True, 0)

        # PHY type filter frame (primary filter)
        phy_frame = Gtk.Frame(label="PHY Type")
        filters_grid.attach(phy_frame, 0, 0, 1, 1)
        phy_box = Gtk.VBox(spacing=2)
        phy_box.set_margin_start(10)
        phy_box.set_margin_end(10)
        phy_box.set_margin_top(5)
        phy_box.set_margin_bottom(5)
        phy_frame.add(phy_box)

        # Ensure filter_phy exists in config
        if "filter_phy" not in self.config:
            self.config["filter_phy"] = {
                "wifi": True, "bluetooth": True, "rtl433": True,
                "adsb": True, "zwave": True, "meter": True, "802154": True
            }

        phy_display_names = {
            "wifi": "Wi-Fi",
            "bluetooth": "Bluetooth",
            "rtl433": "RTL433 Sensors",
            "adsb": "ADSB Aircraft",
            "zwave": "Z-Wave",
            "meter": "Meters (AMR)",
            "802154": "802.15.4/Zigbee"
        }
        for phy_type in self.config['filter_phy'].keys():
            display_name = phy_display_names.get(phy_type, phy_type)
            checkbox = Gtk.CheckButton.new_with_label(display_name)
            if self.config['filter_phy'][phy_type]:
                checkbox.set_active(True)
            checkbox.connect('toggled', self._on_filter_toggled, 'filter_phy', phy_type)
            phy_box.pack_start(checkbox, False, False, 0)

        # Encryption filter frame
        crypt_frame = Gtk.Frame(label="Encryption")
        filters_grid.attach(crypt_frame, 1, 0, 1, 1)
        crypt_box = Gtk.VBox(spacing=2)
        crypt_box.set_margin_start(10)
        crypt_box.set_margin_end(10)
        crypt_box.set_margin_top(5)
        crypt_box.set_margin_bottom(5)
        crypt_frame.add(crypt_box)

        crypt_kv = (('Open', 'none'), ('WEP', 'wep'), ('WPA', 'wpa'), ('WPA2', 'wpa2'), ('Other', 'other'))
        for key, value in crypt_kv:
            checkbox = Gtk.CheckButton.new_with_label(key)
            if self.config['filter_crypt'][value]:
                checkbox.set_active(True)
            checkbox.connect('toggled', self._on_filter_toggled, 'filter_crypt', value)
            crypt_box.pack_start(checkbox, False, False, 0)

        # Wi-Fi sub-type filter frame (only applies to Wi-Fi PHY)
        type_frame = Gtk.Frame(label="Wi-Fi Sub-type")
        filters_grid.attach(type_frame, 2, 0, 1, 1)
        type_box = Gtk.VBox(spacing=2)
        type_box.set_margin_start(10)
        type_box.set_margin_end(10)
        type_box.set_margin_top(5)
        type_box.set_margin_bottom(5)
        type_frame.add(type_box)

        wifi_type_display_names = {
            "unknown": "Unknown",
            "client": "Client",
            "infrastructure": "Access Point",
            "ad-hoc": "Ad-hoc"
        }
        for network_type in self.config['filter_type'].keys():
            display_name = wifi_type_display_names.get(network_type, network_type.capitalize())
            checkbox = Gtk.CheckButton.new_with_label(display_name)
            if self.config['filter_type'][network_type]:
                checkbox.set_active(True)
            checkbox.connect('toggled', self._on_filter_toggled, 'filter_type', network_type)
            type_box.pack_start(checkbox, False, False, 0)

        # Limit networks frame
        limit_frame = Gtk.Frame(label="Limit Networks")
        filters_grid.attach(limit_frame, 3, 0, 1, 1)
        limit_grid = Gtk.Grid()
        limit_grid.set_column_spacing(10)
        limit_grid.set_row_spacing(5)
        limit_grid.set_margin_start(10)
        limit_grid.set_margin_end(10)
        limit_grid.set_margin_top(5)
        limit_grid.set_margin_bottom(5)
        limit_frame.add(limit_grid)

        # Header labels
        for col, text in enumerate(['', 'Disable', 'Current', 'All'], 0):
            label = Gtk.Label(label=text)
            label.set_property("xalign", 0)
            limit_grid.attach(label, col, 0, 1, 1)

        limit_groups = {}
        for row_idx, (name, key) in enumerate([("Network List", "network_list"), ("Map", "map"), ("Export", "export")], 1):
            label = Gtk.Label(label=name)
            label.set_property("xalign", 0)
            limit_grid.attach(label, 0, row_idx, 1, 1)

            for col_idx, (text, value) in enumerate([('Disable', 'none'), ('Current', 'current'), ('All', 'all')], 1):
                if key not in limit_groups:
                    radiobutton = Gtk.RadioButton.new_from_widget(None)
                    limit_groups[key] = radiobutton
                else:
                    radiobutton = Gtk.RadioButton.new_from_widget(limit_groups[key])

                if self.config["filter_networks"][key] == value:
                    radiobutton.set_active(True)
                radiobutton.connect('toggled', self._on_limiter_toggled, key, value)
                limit_grid.attach(radiobutton, col_idx, row_idx, 1, 1)

        # Regular expression frame (second row, spans 2 columns)
        regex_frame = Gtk.Frame(label="Regular Expression")
        filters_grid.attach(regex_frame, 0, 1, 2, 1)
        regex_box = Gtk.VBox(spacing=5)
        regex_box.set_margin_start(10)
        regex_box.set_margin_end(10)
        regex_box.set_margin_top(5)
        regex_box.set_margin_bottom(5)
        regex_frame.add(regex_box)

        for key in ('ssid', 'bssid'):
            hbox = Gtk.HBox(spacing=5)
            label = Gtk.Label(label="%s:" % key.upper())
            label.set_width_chars(6)
            label.set_property("xalign", 0)
            hbox.pack_start(label, False, False, 0)
            entry = Gtk.Entry()
            entry.set_width_chars(20)
            entry.set_text(self.config["filter_regexpr"][key])
            entry.connect('changed', self._on_regex_filter_changed, key)
            hbox.pack_start(entry, True, True, 0)
            regex_box.pack_start(hbox, False, False, 0)

        dialog.add_button("Close", Gtk.ResponseType.CLOSE)
        dialog.show_all()
        dialog.run()
        dialog.destroy()

    def _on_column_toggled(self, renderer, path, store):
        """Toggle column visibility in the list"""
        store[path][0] = not store[path][0]

    def _on_column_move_up(self, button, tree):
        """Move selected column up"""
        selection = tree.get_selection()
        model, tree_iter = selection.get_selected()
        if tree_iter:
            path = model.get_path(tree_iter)
            if path[0] > 0:
                prev_iter = model.get_iter(path[0] - 1)
                model.swap(tree_iter, prev_iter)

    def _on_column_move_down(self, button, tree):
        """Move selected column down"""
        selection = tree.get_selection()
        model, tree_iter = selection.get_selected()
        if tree_iter:
            path = model.get_path(tree_iter)
            next_iter = model.iter_next(tree_iter)
            if next_iter:
                model.swap(tree_iter, next_iter)

    def _on_apply_columns(self, button, store):
        """Apply column visibility and order changes"""
        new_columns = []
        for row in store:
            if row[0]:  # If checked
                new_columns.append(row[1])

        # Update config
        self.config['network_list_columns'] = new_columns

        # Remove all columns from treeview
        for col_name in list(self.network_list.enabled_columns.keys()):
            self.network_list.remove_column(col_name)

        # Add columns in new order
        for col_name in new_columns:
            self.network_list.add_column(col_name)

    def _on_network_color_changed(self, widget, network_type):
        rgba = widget.get_rgba()
        color_hex = "#{:02x}{:02x}{:02x}".format(
            int(rgba.red * 255),
            int(rgba.green * 255),
            int(rgba.blue * 255)
        )
        self.config["network_type_colors"][network_type] = color_hex
        # Refresh the network list to apply new colors
        for mac in list(self.network_list.network_iter.keys()):
            self.network_list.remove_network(mac)
            self.network_list.add_network(mac)

    def _on_reset_network_colors(self, color_buttons):
        default_colors = {
            "infrastructure": "#90EE90",
            "ad-hoc": "#FFB6C1",
            "probe": "#87CEEB",
            "data": "#DDA0DD",
            "unknown": "#D3D3D3",
            "client": "#FFDAB9"
        }
        for network_type, color_hex in default_colors.items():
            self.config["network_type_colors"][network_type] = color_hex
            if network_type in color_buttons:
                color = Gdk.RGBA()
                color.parse(color_hex)
                color_buttons[network_type].set_rgba(color)

        # Refresh the network list
        for mac in list(self.network_list.network_iter.keys()):
            self.network_list.remove_network(mac)
            self.network_list.add_network(mac)

    def _on_device_color_changed(self, widget, device_type):
        """Handle device type color change"""
        rgba = widget.get_rgba()
        color_hex = "#{:02x}{:02x}{:02x}".format(
            int(rgba.red * 255),
            int(rgba.green * 255),
            int(rgba.blue * 255)
        )
        self.config["device_type_colors"][device_type] = color_hex
        self._refresh_network_list()

    def _on_group_color_toggled(self, widget, group_id, device_types, color_buttons, group_color_btn):
        """Handle group color checkbox toggle"""
        enabled = widget.get_active()
        self.config["device_group_enabled"][group_id] = enabled

        # Enable/disable individual color buttons
        for device_type in device_types:
            if device_type in color_buttons:
                color_buttons[device_type].set_sensitive(not enabled)

        # If enabled, apply group color to all types in the group
        if enabled:
            rgba = group_color_btn.get_rgba()
            color_hex = "#{:02x}{:02x}{:02x}".format(
                int(rgba.red * 255),
                int(rgba.green * 255),
                int(rgba.blue * 255)
            )
            for device_type in device_types:
                self.config["device_type_colors"][device_type] = color_hex
                if device_type in color_buttons:
                    color = Gdk.RGBA()
                    color.parse(color_hex)
                    color_buttons[device_type].set_rgba(color)

        self._refresh_network_list()

    def _on_group_color_changed(self, widget, group_id, device_types, color_buttons):
        """Handle group color button change"""
        rgba = widget.get_rgba()
        color_hex = "#{:02x}{:02x}{:02x}".format(
            int(rgba.red * 255),
            int(rgba.green * 255),
            int(rgba.blue * 255)
        )
        self.config["device_group_colors"][group_id] = color_hex

        # If group coloring is enabled, apply to all types in the group
        if self.config["device_group_enabled"].get(group_id, False):
            for device_type in device_types:
                self.config["device_type_colors"][device_type] = color_hex
                if device_type in color_buttons:
                    color = Gdk.RGBA()
                    color.parse(color_hex)
                    color_buttons[device_type].set_rgba(color)

        self._refresh_network_list()

    def _on_reset_device_colors(self, color_buttons, default_colors, group_checkboxes=None, group_color_buttons=None, device_groups=None):
        """Reset device type colors to defaults"""
        # Reset individual colors
        for device_type, color_hex in default_colors.items():
            self.config["device_type_colors"][device_type] = color_hex
            if device_type in color_buttons:
                color = Gdk.RGBA()
                color.parse(color_hex)
                color_buttons[device_type].set_rgba(color)
                color_buttons[device_type].set_sensitive(True)

        # Reset group settings
        if group_checkboxes and group_color_buttons and device_groups:
            for group_id, group_info in device_groups.items():
                self.config["device_group_enabled"][group_id] = False
                self.config["device_group_colors"][group_id] = group_info["default_color"]
                if group_id in group_checkboxes:
                    group_checkboxes[group_id].set_active(False)
                if group_id in group_color_buttons:
                    color = Gdk.RGBA()
                    color.parse(group_info["default_color"])
                    group_color_buttons[group_id].set_rgba(color)

        self._refresh_network_list()

    def _refresh_network_list(self):
        """Refresh the network list to apply color changes"""
        for mac in list(self.network_list.network_iter.keys()):
            self.network_list.remove_network(mac)
            self.network_list.add_network(mac)

    def _oui_color_cell_func(self, column, cell, model, iter, data=None):
        """Cell data function to display color as background"""
        color_hex = model.get_value(iter, 4)
        cell.set_property("background", color_hex)
        cell.set_property("text", "")

    def _on_oui_enabled_toggled(self, renderer, path, store):
        """Toggle OUI highlight enabled state"""
        iter = store.get_iter(path)
        oui_id = store.get_value(iter, 0)
        current = store.get_value(iter, 1)
        new_value = not current
        store.set_value(iter, 1, new_value)
        if oui_id in self.config["custom_oui_highlights"]:
            self.config["custom_oui_highlights"][oui_id]["enabled"] = new_value
        self._refresh_network_list()

    def _on_add_oui_highlight(self, widget, store):
        """Add a new OUI highlight rule"""
        dialog = Gtk.Dialog(title="Add OUI Highlight", parent=self.gtkwin, modal=True)
        dialog.set_default_size(400, 300)
        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        dialog.add_button("Add", Gtk.ResponseType.OK)

        content = dialog.get_content_area()
        content.set_spacing(10)
        content.set_margin_start(15)
        content.set_margin_end(15)
        content.set_margin_top(15)
        content.set_margin_bottom(15)

        # Name entry
        name_hbox = Gtk.HBox(spacing=10)
        content.pack_start(name_hbox, False, False, 0)
        name_label = Gtk.Label(label="Name:")
        name_label.set_size_request(100, -1)
        name_label.set_property("xalign", 0)
        name_hbox.pack_start(name_label, False, False, 0)
        name_entry = Gtk.Entry()
        name_entry.set_placeholder_text("e.g., Body Worn Cameras")
        name_hbox.pack_start(name_entry, True, True, 0)

        # OUI prefixes entry
        oui_hbox = Gtk.HBox(spacing=10)
        content.pack_start(oui_hbox, False, False, 0)
        oui_label = Gtk.Label(label="OUI Prefixes:")
        oui_label.set_size_request(100, -1)
        oui_label.set_property("xalign", 0)
        oui_hbox.pack_start(oui_label, False, False, 0)
        oui_entry = Gtk.Entry()
        oui_entry.set_placeholder_text("e.g., 00:40:8C, AC:CC:8E")
        oui_hbox.pack_start(oui_entry, True, True, 0)

        oui_info = Gtk.Label()
        oui_info.set_markup("<small>Enter OUI prefixes separated by commas. Format: XX:XX:XX</small>")
        oui_info.set_property("xalign", 0)
        content.pack_start(oui_info, False, False, 0)

        # Color picker
        color_hbox = Gtk.HBox(spacing=10)
        content.pack_start(color_hbox, False, False, 0)
        color_label = Gtk.Label(label="Color:")
        color_label.set_size_request(100, -1)
        color_label.set_property("xalign", 0)
        color_hbox.pack_start(color_label, False, False, 0)
        color_btn = Gtk.ColorButton()
        default_color = Gdk.RGBA()
        default_color.parse("#FFB3B3")
        color_btn.set_rgba(default_color)
        color_hbox.pack_start(color_btn, False, False, 0)

        # Enabled checkbox
        enabled_check = Gtk.CheckButton.new_with_label("Enable this highlight")
        enabled_check.set_active(True)
        content.pack_start(enabled_check, False, False, 0)

        dialog.show_all()
        response = dialog.run()

        if response == Gtk.ResponseType.OK:
            name = name_entry.get_text().strip()
            ouis_text = oui_entry.get_text().strip().upper()
            enabled = enabled_check.get_active()
            rgba = color_btn.get_rgba()
            color_hex = "#{:02x}{:02x}{:02x}".format(
                int(rgba.red * 255),
                int(rgba.green * 255),
                int(rgba.blue * 255)
            )

            if name and ouis_text:
                # Parse OUIs
                ouis = [o.strip() for o in ouis_text.replace("-", ":").split(",") if o.strip()]
                # Generate unique ID
                oui_id = name.lower().replace(" ", "_").replace("-", "_")
                base_id = oui_id
                counter = 1
                while oui_id in self.config["custom_oui_highlights"]:
                    oui_id = f"{base_id}_{counter}"
                    counter += 1

                # Add to config
                self.config["custom_oui_highlights"][oui_id] = {
                    "name": name,
                    "ouis": ouis,
                    "color": color_hex,
                    "enabled": enabled
                }

                # Add to store
                store.append([oui_id, enabled, name, ", ".join(ouis), color_hex])
                self._refresh_network_list()

        dialog.destroy()

    def _on_edit_oui_highlight(self, widget, tree, store):
        """Edit selected OUI highlight rule"""
        selection = tree.get_selection()
        model, iter = selection.get_selected()
        if not iter:
            return

        oui_id = model.get_value(iter, 0)
        if oui_id not in self.config["custom_oui_highlights"]:
            return

        oui_data = self.config["custom_oui_highlights"][oui_id]

        dialog = Gtk.Dialog(title="Edit OUI Highlight", parent=self.gtkwin, modal=True)
        dialog.set_default_size(400, 300)
        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        dialog.add_button("Save", Gtk.ResponseType.OK)

        content = dialog.get_content_area()
        content.set_spacing(10)
        content.set_margin_start(15)
        content.set_margin_end(15)
        content.set_margin_top(15)
        content.set_margin_bottom(15)

        # Name entry
        name_hbox = Gtk.HBox(spacing=10)
        content.pack_start(name_hbox, False, False, 0)
        name_label = Gtk.Label(label="Name:")
        name_label.set_size_request(100, -1)
        name_label.set_property("xalign", 0)
        name_hbox.pack_start(name_label, False, False, 0)
        name_entry = Gtk.Entry()
        name_entry.set_text(oui_data.get("name", ""))
        name_hbox.pack_start(name_entry, True, True, 0)

        # OUI prefixes entry
        oui_hbox = Gtk.HBox(spacing=10)
        content.pack_start(oui_hbox, False, False, 0)
        oui_label = Gtk.Label(label="OUI Prefixes:")
        oui_label.set_size_request(100, -1)
        oui_label.set_property("xalign", 0)
        oui_hbox.pack_start(oui_label, False, False, 0)
        oui_entry = Gtk.Entry()
        oui_entry.set_text(", ".join(oui_data.get("ouis", [])))
        oui_hbox.pack_start(oui_entry, True, True, 0)

        oui_info = Gtk.Label()
        oui_info.set_markup("<small>Enter OUI prefixes separated by commas. Format: XX:XX:XX</small>")
        oui_info.set_property("xalign", 0)
        content.pack_start(oui_info, False, False, 0)

        # Color picker
        color_hbox = Gtk.HBox(spacing=10)
        content.pack_start(color_hbox, False, False, 0)
        color_label = Gtk.Label(label="Color:")
        color_label.set_size_request(100, -1)
        color_label.set_property("xalign", 0)
        color_hbox.pack_start(color_label, False, False, 0)
        color_btn = Gtk.ColorButton()
        current_color = Gdk.RGBA()
        current_color.parse(oui_data.get("color", "#FFB3B3"))
        color_btn.set_rgba(current_color)
        color_hbox.pack_start(color_btn, False, False, 0)

        # Enabled checkbox
        enabled_check = Gtk.CheckButton.new_with_label("Enable this highlight")
        enabled_check.set_active(oui_data.get("enabled", True))
        content.pack_start(enabled_check, False, False, 0)

        dialog.show_all()
        response = dialog.run()

        if response == Gtk.ResponseType.OK:
            name = name_entry.get_text().strip()
            ouis_text = oui_entry.get_text().strip().upper()
            enabled = enabled_check.get_active()
            rgba = color_btn.get_rgba()
            color_hex = "#{:02x}{:02x}{:02x}".format(
                int(rgba.red * 255),
                int(rgba.green * 255),
                int(rgba.blue * 255)
            )

            if name and ouis_text:
                # Parse OUIs
                ouis = [o.strip() for o in ouis_text.replace("-", ":").split(",") if o.strip()]

                # Update config
                self.config["custom_oui_highlights"][oui_id]["name"] = name
                self.config["custom_oui_highlights"][oui_id]["ouis"] = ouis
                self.config["custom_oui_highlights"][oui_id]["color"] = color_hex
                self.config["custom_oui_highlights"][oui_id]["enabled"] = enabled

                # Update store
                store.set_value(iter, 1, enabled)
                store.set_value(iter, 2, name)
                store.set_value(iter, 3, ", ".join(ouis))
                store.set_value(iter, 4, color_hex)
                self._refresh_network_list()

        dialog.destroy()

    def _on_remove_oui_highlight(self, widget, tree, store):
        """Remove selected OUI highlight rule"""
        selection = tree.get_selection()
        model, iter = selection.get_selected()
        if not iter:
            return

        oui_id = model.get_value(iter, 0)

        # Remove from config
        if oui_id in self.config["custom_oui_highlights"]:
            del self.config["custom_oui_highlights"][oui_id]

        # Remove from store
        store.remove(iter)
        self._refresh_network_list()

    def _on_filter_toggled(self, widget, config_key, filter_key):
        """Handle filter checkbox toggle"""
        active = widget.get_active()
        self.config[config_key][filter_key] = active
        self.filter_tab.apply()

    def _on_limiter_toggled(self, widget, key, value):
        """Handle limiter radio button toggle"""
        if not widget.get_active():
            return
        self.config["filter_networks"][key] = value
        self.filter_tab.apply()

    def _on_regex_filter_changed(self, widget, key):
        """Handle regex filter entry change"""
        text = widget.get_text()
        if text == self.config["filter_regexpr"][key]:
            return
        self.config["filter_regexpr"][key] = text
        self.filter_tab.apply()

    def on_connections_settings(self, widget, initial_tab=0):
        """Open Connections settings dialog with Servers and Datasources tabs

        Args:
            widget: The widget that triggered this (can be None)
            initial_tab: Index of tab to show (0=Servers, 1=Datasources)
        """
        dialog = Gtk.Dialog(title="Connections")
        dialog.set_transient_for(self.gtkwin)
        dialog.set_default_size(800, 450)  # 16:9 aspect ratio

        box = dialog.get_content_area()

        notebook = Gtk.Notebook()
        box.pack_start(notebook, True, True, 0)

        # === Servers Tab ===
        servers_box = Gtk.VBox(spacing=10)
        servers_box.set_margin_start(10)
        servers_box.set_margin_end(10)
        servers_box.set_margin_top(10)
        servers_box.set_margin_bottom(10)
        notebook.append_page(servers_box, Gtk.Label(label="Servers"))

        # Server list
        server_store = Gtk.ListStore(int, str, str)  # ID, Name, URI
        for server_id in self.server_tabs:
            server_config = self.config['servers'][server_id]
            uri = server_config['uri']
            # Use custom name if set, otherwise default to "Server N"
            name = server_config.get('name', '') or "Server %d" % (server_id + 1)
            server_store.append([server_id, name, uri])

        server_tree = Gtk.TreeView(model=server_store)
        renderer = Gtk.CellRendererText()
        server_tree.append_column(Gtk.TreeViewColumn("Name", renderer, text=1))
        server_tree.append_column(Gtk.TreeViewColumn("URI", renderer, text=2))

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.add(server_tree)
        servers_box.pack_start(scroll, True, True, 0)

        # Server buttons
        server_btn_box = Gtk.HBox(spacing=5)
        servers_box.pack_start(server_btn_box, False, False, 0)

        add_server_btn = Gtk.Button(label="Add Server")
        add_server_btn.connect("clicked", lambda w: self._add_server_from_dialog(dialog, server_store))
        server_btn_box.pack_start(add_server_btn, False, False, 0)

        edit_server_btn = Gtk.Button(label="Edit")
        edit_server_btn.connect("clicked", lambda w: self._edit_server_from_dialog(server_tree))
        server_btn_box.pack_start(edit_server_btn, False, False, 0)

        remove_server_btn = Gtk.Button(label="Remove")
        remove_server_btn.connect("clicked", lambda w: self._remove_server_from_dialog(server_tree, server_store))
        server_btn_box.pack_start(remove_server_btn, False, False, 0)

        # Connect button on the right
        connect_server_btn = Gtk.Button(label="Connect")
        connect_server_btn.connect("clicked", lambda w: self._connect_server_from_dialog(server_tree))
        server_btn_box.pack_end(connect_server_btn, False, False, 0)

        # === Datasources Tab ===
        datasources_box = Gtk.VBox(spacing=10)
        datasources_box.set_margin_start(10)
        datasources_box.set_margin_end(10)
        datasources_box.set_margin_top(10)
        datasources_box.set_margin_bottom(10)
        notebook.append_page(datasources_box, Gtk.Label(label="Datasources"))

        datasources_label = Gtk.Label()
        datasources_label.set_markup("<b>Datasource Management</b>\n\n"
                                     "Use these controls to manage datasources (WiFi adapters)\n"
                                     "connected to your Kismet servers.")
        datasources_label.set_line_wrap(True)
        datasources_box.pack_start(datasources_label, False, False, 0)

        # Datasource buttons
        datasource_btn_box = Gtk.VBox(spacing=5)
        datasources_box.pack_start(datasource_btn_box, False, False, 0)

        add_datasource_btn = Gtk.Button(label="Manage Datasources...")
        add_datasource_btn.connect("clicked", lambda w: (dialog.hide(), self.on_manage_datasources_menu(None)))
        datasource_btn_box.pack_start(add_datasource_btn, False, False, 0)

        channel_btn = Gtk.Button(label="Configure Channels...")
        channel_btn.connect("clicked", lambda w: (dialog.hide(), self.on_channel_config_menu(None)))
        datasource_btn_box.pack_start(channel_btn, False, False, 0)

        dialog.show_all()
        notebook.set_current_page(initial_tab)
        dialog.run()
        dialog.destroy()

    def _add_server_from_dialog(self, parent_dialog, server_store):
        """Add a new server and open edit dialog"""
        server_id = len(self.client_threads)
        self.logger.debug("adding server %s" % (server_id + 1))
        self.config['servers'].append({
            'uri': "http://127.0.0.1:2501",
            'username': '',
            'password': '',
            'name': '',
            'id': server_id
        })
        self.client_start(server_id)
        self.add_server_tab(server_id)

        # Add to the list with default name
        uri = self.config['servers'][server_id]['uri']
        tree_iter = server_store.append([server_id, "Server %d" % (server_id + 1), uri])

        # Open edit dialog for the new server
        if server_id in self.server_tabs:
            self.server_tabs[server_id].on_server_edit(None)
            # Update the list entry with the new name/uri after editing
            server_config = self.config['servers'][server_id]
            name = server_config.get('name', '') or "Server %d" % (server_id + 1)
            server_store.set_value(tree_iter, 1, name)
            server_store.set_value(tree_iter, 2, server_config['uri'])

    def _edit_server_from_dialog(self, tree):
        """Edit selected server"""
        selection = tree.get_selection()
        model, tree_iter = selection.get_selected()
        if tree_iter:
            server_id = model.get_value(tree_iter, 0)
            if server_id in self.server_tabs:
                self.server_tabs[server_id].on_server_edit(None)
                # Update the list entry with the new name/uri after editing
                server_config = self.config['servers'][server_id]
                name = server_config.get('name', '') or "Server %d" % (server_id + 1)
                model.set_value(tree_iter, 1, name)
                model.set_value(tree_iter, 2, server_config['uri'])

    def _connect_server_from_dialog(self, tree):
        """Connect/disconnect selected server"""
        selection = tree.get_selection()
        model, tree_iter = selection.get_selected()
        if tree_iter:
            server_id = model.get_value(tree_iter, 0)
            if server_id in self.server_tabs:
                # Toggle connection state
                if self.client_threads[server_id].is_running:
                    self.client_stop(server_id)
                else:
                    self.client_start(server_id)

    def _remove_server_from_dialog(self, tree, store):
        """Remove selected server"""
        selection = tree.get_selection()
        model, tree_iter = selection.get_selected()
        if tree_iter:
            server_id = model.get_value(tree_iter, 0)
            if len(self.server_tabs) == 1:
                dialog = Gtk.MessageDialog(
                    transient_for=self.gtkwin,
                    flags=0,
                    message_type=Gtk.MessageType.WARNING,
                    buttons=Gtk.ButtonsType.OK,
                    text="Cannot Remove"
                )
                dialog.format_secondary_text("You can't remove the last connection!")
                dialog.run()
                dialog.destroy()
                return

            self.on_server_remove_clicked(None, server_id)
            store.remove(tree_iter)

    def _select_server_dialog(self, title="Select Server"):
        """Show a dialog to select a server when multiple servers exist"""
        if len(self.server_tabs) == 1:
            return list(self.server_tabs.keys())[0]

        dialog = Gtk.Dialog(title=title)
        dialog.set_transient_for(self.gtkwin)
        dialog.add_button('gtk-cancel', Gtk.ResponseType.CANCEL)
        dialog.add_button('gtk-ok', Gtk.ResponseType.OK)

        box = dialog.get_content_area()
        label = Gtk.Label(label="Select a server:")
        box.pack_start(label, False, False, 5)

        combo = Gtk.ComboBoxText()
        for server_id in self.server_tabs:
            uri = self.config['servers'][server_id]['uri']
            combo.append(str(server_id), "Server %d: %s" % (server_id + 1, uri))
        combo.set_active(0)
        box.pack_start(combo, False, False, 5)

        dialog.show_all()
        response = dialog.run()
        selected_id = combo.get_active_id()
        dialog.destroy()

        if response == Gtk.ResponseType.OK and selected_id is not None:
            return int(selected_id)
        return None

    def on_server_edit_menu(self, widget):
        """Edit server connection from menu"""
        server_id = self._select_server_dialog("Edit Server Connection")
        if server_id is not None and server_id in self.server_tabs:
            self.server_tabs[server_id].on_server_edit(None)

    def on_server_remove_menu(self, widget):
        """Remove server from menu"""
        server_id = self._select_server_dialog("Remove Server")
        if server_id is not None:
            self.on_server_remove_clicked(None, server_id)

    def on_manage_datasources_menu(self, widget):
        """Manage datasources from menu"""
        server_id = self._select_server_dialog("Add Datasource")
        if server_id is not None and server_id in self.server_tabs:
            self.server_tabs[server_id].on_manage_datasources()

    def on_channel_config_menu(self, widget):
        """Change channel from menu"""
        server_id = self._select_server_dialog("Change Channel")
        if server_id is not None and server_id in self.server_tabs:
            self.server_tabs[server_id].on_channel_config(None)

    def on_track_toggle(self, widget):
        """Toggle GPS track visibility"""
        if self.map is None:
            return
        # Toggle for all servers
        for server_id in self.server_tabs:
            if widget.get_active():
                self.map.show_track(server_id)
            else:
                self.map.hide_track(server_id)

    def on_track_reset(self, widget):
        """Reset GPS track"""
        if self.map is None:
            return
        server_id = self._select_server_dialog("Reset GPS Track")
        if server_id is not None:
            self.map.remove_track(server_id)

    def on_jump_to_gps(self, widget):
        """Jump to current GPS position"""
        if self.map is None:
            return
        server_id = self._select_server_dialog("Jump to GPS Position")
        if server_id is not None:
            if server_id == 0:
                self.map.start_moving()
            else:
                server_key = "server%s" % (server_id + 1)
                self.map.locate_marker(server_key)

    def on_kismet_settings(self, widget):
        """Open Kismet settings dialog with Alerts and Filters tabs"""
        dialog = Gtk.Dialog(title="Kismet Settings")
        dialog.set_transient_for(self.gtkwin)
        dialog.set_default_size(800, 500)

        box = dialog.get_content_area()

        notebook = Gtk.Notebook()
        box.pack_start(notebook, True, True, 0)

        # Get the first connected server's client for API calls
        client = None
        for server_id in self.server_tabs:
            if server_id in self.client_threads and self.client_threads[server_id].is_running:
                client = self.client_threads[server_id].client
                break

        # === Alerts Tab ===
        alerts_box = Gtk.VBox(spacing=10)
        alerts_box.set_margin_start(10)
        alerts_box.set_margin_end(10)
        alerts_box.set_margin_top(10)
        alerts_box.set_margin_bottom(10)
        notebook.append_page(alerts_box, Gtk.Label(label="Alerts"))

        # Alert Definitions Section
        alert_def_frame = Gtk.Frame(label="Alert Definitions")
        alerts_box.pack_start(alert_def_frame, True, True, 0)

        alert_def_box = Gtk.VBox(spacing=5)
        alert_def_box.set_margin_start(10)
        alert_def_box.set_margin_end(10)
        alert_def_box.set_margin_top(10)
        alert_def_box.set_margin_bottom(10)
        alert_def_frame.add(alert_def_box)

        # Alert definitions list
        alert_store = Gtk.ListStore(str, str, int, int)  # name, description, throttle, burst
        if client:
            try:
                definitions = client.get_alert_definitions()
                if isinstance(definitions, list):
                    for alert_def in definitions:
                        name = alert_def.get('kismet.alert.definition.header', 'Unknown')
                        desc = alert_def.get('kismet.alert.definition.description', '')
                        throttle = alert_def.get('kismet.alert.definition.limit_rate', 10)
                        burst = alert_def.get('kismet.alert.definition.limit_burst', 1)
                        alert_store.append([name, desc[:50], throttle, burst])
            except Exception:
                pass

        alert_tree = Gtk.TreeView(model=alert_store)
        renderer = Gtk.CellRendererText()
        alert_tree.append_column(Gtk.TreeViewColumn("Name", renderer, text=0))
        alert_tree.append_column(Gtk.TreeViewColumn("Description", renderer, text=1))
        alert_tree.append_column(Gtk.TreeViewColumn("Throttle", renderer, text=2))
        alert_tree.append_column(Gtk.TreeViewColumn("Burst", renderer, text=3))

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.add(alert_tree)
        scroll.set_min_content_height(120)
        alert_def_box.pack_start(scroll, True, True, 0)

        # Alert buttons
        alert_btn_box = Gtk.HBox(spacing=5)
        alert_def_box.pack_start(alert_btn_box, False, False, 0)

        define_btn = Gtk.Button(label="Define Alert...")
        define_btn.connect("clicked", self._on_define_alert, alert_store)
        alert_btn_box.pack_start(define_btn, False, False, 0)

        test_btn = Gtk.Button(label="Test Alert")
        test_btn.connect("clicked", self._on_test_alert, alert_tree)
        alert_btn_box.pack_start(test_btn, False, False, 0)

        # Device Alerts Section
        device_alert_frame = Gtk.Frame(label="Device Alerts")
        alerts_box.pack_start(device_alert_frame, True, True, 0)

        device_alert_box = Gtk.HBox(spacing=20)
        device_alert_box.set_margin_start(10)
        device_alert_box.set_margin_end(10)
        device_alert_box.set_margin_top(10)
        device_alert_box.set_margin_bottom(10)
        device_alert_frame.add(device_alert_box)

        # Alert on Found list
        found_box = Gtk.VBox(spacing=5)
        device_alert_box.pack_start(found_box, True, True, 0)

        found_label = Gtk.Label()
        found_label.set_markup("<b>Alert on Device Found</b>")
        found_box.pack_start(found_label, False, False, 0)

        found_store = Gtk.ListStore(str)
        if client:
            try:
                found_list = client.get_device_alerts("found")
                if isinstance(found_list, list):
                    for mac in found_list:
                        found_store.append([mac])
            except Exception:
                pass

        found_tree = Gtk.TreeView(model=found_store)
        found_tree.append_column(Gtk.TreeViewColumn("MAC / OUI", Gtk.CellRendererText(), text=0))
        found_scroll = Gtk.ScrolledWindow()
        found_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        found_scroll.add(found_tree)
        found_scroll.set_min_content_height(80)
        found_box.pack_start(found_scroll, True, True, 0)

        found_btn_box = Gtk.HBox(spacing=5)
        found_box.pack_start(found_btn_box, False, False, 0)

        add_found_btn = Gtk.Button(label="Add")
        add_found_btn.connect("clicked", self._on_add_device_alert, found_store, "found")
        found_btn_box.pack_start(add_found_btn, False, False, 0)

        remove_found_btn = Gtk.Button(label="Remove")
        remove_found_btn.connect("clicked", self._on_remove_device_alert, found_tree, "found")
        found_btn_box.pack_start(remove_found_btn, False, False, 0)

        # Alert on Lost list
        lost_box = Gtk.VBox(spacing=5)
        device_alert_box.pack_start(lost_box, True, True, 0)

        lost_label = Gtk.Label()
        lost_label.set_markup("<b>Alert on Device Lost</b>")
        lost_box.pack_start(lost_label, False, False, 0)

        lost_store = Gtk.ListStore(str)
        if client:
            try:
                lost_list = client.get_device_alerts("lost")
                if isinstance(lost_list, list):
                    for mac in lost_list:
                        lost_store.append([mac])
            except Exception:
                pass

        lost_tree = Gtk.TreeView(model=lost_store)
        lost_tree.append_column(Gtk.TreeViewColumn("MAC / OUI", Gtk.CellRendererText(), text=0))
        lost_scroll = Gtk.ScrolledWindow()
        lost_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        lost_scroll.add(lost_tree)
        lost_scroll.set_min_content_height(80)
        lost_box.pack_start(lost_scroll, True, True, 0)

        lost_btn_box = Gtk.HBox(spacing=5)
        lost_box.pack_start(lost_btn_box, False, False, 0)

        add_lost_btn = Gtk.Button(label="Add")
        add_lost_btn.connect("clicked", self._on_add_device_alert, lost_store, "lost")
        lost_btn_box.pack_start(add_lost_btn, False, False, 0)

        remove_lost_btn = Gtk.Button(label="Remove")
        remove_lost_btn.connect("clicked", self._on_remove_device_alert, lost_tree, "lost")
        lost_btn_box.pack_start(remove_lost_btn, False, False, 0)

        # === Filters Tab ===
        filters_box = Gtk.VBox(spacing=10)
        filters_box.set_margin_start(10)
        filters_box.set_margin_end(10)
        filters_box.set_margin_top(10)
        filters_box.set_margin_bottom(10)
        notebook.append_page(filters_box, Gtk.Label(label="Packet Filters"))

        # Filter Defaults Section
        defaults_frame = Gtk.Frame(label="Filter Defaults")
        filters_box.pack_start(defaults_frame, False, False, 0)

        defaults_box = Gtk.VBox(spacing=10)
        defaults_box.set_margin_start(10)
        defaults_box.set_margin_end(10)
        defaults_box.set_margin_top(10)
        defaults_box.set_margin_bottom(10)
        defaults_frame.add(defaults_box)

        defaults_hbox = Gtk.HBox(spacing=10)
        defaults_box.pack_start(defaults_hbox, False, False, 0)

        phy_label = Gtk.Label(label="PHY:")
        defaults_hbox.pack_start(phy_label, False, False, 0)

        phy_combo = Gtk.ComboBoxText()
        phy_combo.append("IEEE802.11", "IEEE802.11 (WiFi)")
        phy_combo.append("Bluetooth", "Bluetooth")
        phy_combo.append("RTLADSB", "RTLADSB")
        phy_combo.append("RTLAMR", "RTLAMR")
        phy_combo.set_active(0)
        defaults_hbox.pack_start(phy_combo, False, False, 0)
        self._filter_phy_combo = phy_combo

        defaults_hbox.pack_start(Gtk.Label(label="    Default:"), False, False, 0)

        allow_radio = Gtk.RadioButton.new_with_label_from_widget(None, "Allow")
        block_radio = Gtk.RadioButton.new_with_label_from_widget(allow_radio, "Block")
        defaults_hbox.pack_start(allow_radio, False, False, 0)
        defaults_hbox.pack_start(block_radio, False, False, 0)
        self._filter_allow_radio = allow_radio
        self._filter_block_radio = block_radio

        apply_default_btn = Gtk.Button(label="Apply Default")
        apply_default_btn.connect("clicked", self._on_apply_filter_default)
        defaults_hbox.pack_start(apply_default_btn, False, False, 0)

        # MAC Filters Section
        mac_frame = Gtk.Frame(label="MAC Address Filters")
        filters_box.pack_start(mac_frame, True, True, 0)

        mac_box = Gtk.VBox(spacing=10)
        mac_box.set_margin_start(10)
        mac_box.set_margin_end(10)
        mac_box.set_margin_top(10)
        mac_box.set_margin_bottom(10)
        mac_frame.add(mac_box)

        # MAC filter list
        mac_store = Gtk.ListStore(str, str, str)  # MAC, PHY, Action
        if client:
            try:
                filters = client.get_filters()
                # Parse filter data if available
            except Exception:
                pass

        mac_tree = Gtk.TreeView(model=mac_store)
        mac_tree.append_column(Gtk.TreeViewColumn("MAC Address", Gtk.CellRendererText(), text=0))
        mac_tree.append_column(Gtk.TreeViewColumn("PHY", Gtk.CellRendererText(), text=1))
        mac_tree.append_column(Gtk.TreeViewColumn("Action", Gtk.CellRendererText(), text=2))
        self._mac_filter_tree = mac_tree
        self._mac_filter_store = mac_store

        mac_scroll = Gtk.ScrolledWindow()
        mac_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        mac_scroll.add(mac_tree)
        mac_scroll.set_min_content_height(150)
        mac_box.pack_start(mac_scroll, True, True, 0)

        # Add MAC filter controls
        add_mac_box = Gtk.HBox(spacing=10)
        mac_box.pack_start(add_mac_box, False, False, 0)

        add_mac_box.pack_start(Gtk.Label(label="MAC:"), False, False, 0)
        mac_entry = Gtk.Entry()
        mac_entry.set_placeholder_text("AA:BB:CC:DD:EE:FF")
        mac_entry.set_width_chars(20)
        add_mac_box.pack_start(mac_entry, False, False, 0)
        self._mac_entry = mac_entry

        add_mac_box.pack_start(Gtk.Label(label="Action:"), False, False, 0)
        action_combo = Gtk.ComboBoxText()
        action_combo.append("block", "Block")
        action_combo.append("allow", "Allow")
        action_combo.set_active(0)
        add_mac_box.pack_start(action_combo, False, False, 0)
        self._mac_action_combo = action_combo

        add_mac_btn = Gtk.Button(label="Add Filter")
        add_mac_btn.connect("clicked", self._on_add_mac_filter, mac_store)
        add_mac_box.pack_start(add_mac_btn, False, False, 0)

        remove_mac_btn = Gtk.Button(label="Remove Selected")
        remove_mac_btn.connect("clicked", self._on_remove_mac_filter, mac_tree)
        add_mac_box.pack_start(remove_mac_btn, False, False, 0)

        dialog.add_button("Close", Gtk.ResponseType.CLOSE)
        dialog.show_all()
        dialog.run()
        dialog.destroy()

    def _get_active_client(self):
        """Get the first connected server's client"""
        for server_id in self.server_tabs:
            if server_id in self.client_threads and self.client_threads[server_id].is_running:
                return self.client_threads[server_id].client
        return None

    def _on_define_alert(self, widget, alert_store):
        """Show dialog to define a new alert"""
        dialog = Gtk.Dialog(title="Define Alert")
        dialog.set_transient_for(self.gtkwin)
        dialog.set_default_size(400, 250)

        box = dialog.get_content_area()
        box.set_spacing(10)
        box.set_margin_start(15)
        box.set_margin_end(15)
        box.set_margin_top(15)
        box.set_margin_bottom(10)

        # Name
        name_box = Gtk.HBox(spacing=10)
        box.pack_start(name_box, False, False, 0)
        name_label = Gtk.Label(label="Name:")
        name_label.set_size_request(100, -1)
        name_label.set_property("xalign", 0)
        name_box.pack_start(name_label, False, False, 0)
        name_entry = Gtk.Entry()
        name_entry.set_placeholder_text("CUSTOM_ALERT")
        name_box.pack_start(name_entry, True, True, 0)

        # Description
        desc_box = Gtk.HBox(spacing=10)
        box.pack_start(desc_box, False, False, 0)
        desc_label = Gtk.Label(label="Description:")
        desc_label.set_size_request(100, -1)
        desc_label.set_property("xalign", 0)
        desc_box.pack_start(desc_label, False, False, 0)
        desc_entry = Gtk.Entry()
        desc_entry.set_placeholder_text("Custom alert description")
        desc_box.pack_start(desc_entry, True, True, 0)

        # Throttle
        throttle_box = Gtk.HBox(spacing=10)
        box.pack_start(throttle_box, False, False, 0)
        throttle_label = Gtk.Label(label="Throttle:")
        throttle_label.set_size_request(100, -1)
        throttle_label.set_property("xalign", 0)
        throttle_box.pack_start(throttle_label, False, False, 0)
        throttle_spin = Gtk.SpinButton()
        throttle_spin.set_range(1, 3600)
        throttle_spin.set_increments(1, 10)
        throttle_spin.set_value(10)
        throttle_box.pack_start(throttle_spin, False, False, 0)
        throttle_box.pack_start(Gtk.Label(label="seconds"), False, False, 0)

        # Burst
        burst_box = Gtk.HBox(spacing=10)
        box.pack_start(burst_box, False, False, 0)
        burst_label = Gtk.Label(label="Burst:")
        burst_label.set_size_request(100, -1)
        burst_label.set_property("xalign", 0)
        burst_box.pack_start(burst_label, False, False, 0)
        burst_spin = Gtk.SpinButton()
        burst_spin.set_range(1, 100)
        burst_spin.set_increments(1, 5)
        burst_spin.set_value(1)
        burst_box.pack_start(burst_spin, False, False, 0)
        burst_box.pack_start(Gtk.Label(label="alerts"), False, False, 0)

        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        dialog.add_button("Define", Gtk.ResponseType.OK)

        dialog.show_all()
        response = dialog.run()

        if response == Gtk.ResponseType.OK:
            name = name_entry.get_text().strip()
            desc = desc_entry.get_text().strip()
            throttle = int(throttle_spin.get_value())
            burst = int(burst_spin.get_value())

            if name:
                client = self._get_active_client()
                if client:
                    if client.define_alert(name, desc, throttle, burst):
                        alert_store.append([name, desc[:50], throttle, burst])

        dialog.destroy()

    def _on_test_alert(self, widget, alert_tree):
        """Test the selected alert"""
        selection = alert_tree.get_selection()
        model, tree_iter = selection.get_selected()
        if tree_iter:
            name = model.get_value(tree_iter, 0)
            client = self._get_active_client()
            if client:
                client.raise_alert(name, "Test alert triggered from Kismon")
                self._show_info_dialog("Alert Triggered", "Test alert '%s' has been triggered." % name)

    def _on_add_device_alert(self, widget, store, alert_type):
        """Add a device (MAC or OUI) to the alert list"""
        dialog = Gtk.Dialog(title="Add Device Alert")
        dialog.set_transient_for(self.gtkwin)
        dialog.set_default_size(400, -1)

        box = dialog.get_content_area()
        box.set_spacing(10)
        box.set_margin_start(15)
        box.set_margin_end(15)
        box.set_margin_top(15)
        box.set_margin_bottom(10)

        # Type selection (MAC vs OUI)
        type_box = Gtk.HBox(spacing=15)
        box.pack_start(type_box, False, False, 0)
        type_label = Gtk.Label(label="Alert Type:")
        type_box.pack_start(type_label, False, False, 0)

        mac_radio = Gtk.RadioButton.new_with_label(None, "Full MAC Address")
        type_box.pack_start(mac_radio, False, False, 0)

        oui_radio = Gtk.RadioButton.new_with_label_from_widget(mac_radio, "OUI (Manufacturer)")
        type_box.pack_start(oui_radio, False, False, 0)

        # Entry field
        entry_box = Gtk.HBox(spacing=10)
        box.pack_start(entry_box, False, False, 0)
        entry_label = Gtk.Label(label="Value:")
        entry_label.set_width_chars(12)
        entry_label.set_xalign(0)
        entry_box.pack_start(entry_label, False, False, 0)
        entry = Gtk.Entry()
        entry.set_placeholder_text("AA:BB:CC:DD:EE:FF")
        entry_box.pack_start(entry, True, True, 0)

        # Info label
        info_label = Gtk.Label()
        info_label.set_markup("<small><i>MAC: Alert on specific device (AA:BB:CC:DD:EE:FF)\n"
                              "OUI: Alert on any device from manufacturer (AA:BB:CC)</i></small>")
        info_label.set_xalign(0)
        box.pack_start(info_label, False, False, 0)

        # Update placeholder based on radio selection
        def on_type_changed(radio):
            if oui_radio.get_active():
                entry.set_placeholder_text("AA:BB:CC")
                entry_label.set_text("OUI:")
            else:
                entry.set_placeholder_text("AA:BB:CC:DD:EE:FF")
                entry_label.set_text("MAC Address:")

        mac_radio.connect("toggled", on_type_changed)
        oui_radio.connect("toggled", on_type_changed)

        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        dialog.add_button("Add", Gtk.ResponseType.OK)

        dialog.show_all()
        response = dialog.run()

        if response == Gtk.ResponseType.OK:
            value = entry.get_text().strip().upper()
            if value:
                # Validate format
                is_oui = oui_radio.get_active()
                if is_oui:
                    # OUI should be 3 octets: AA:BB:CC
                    if len(value.replace(":", "").replace("-", "")) == 6:
                        # Normalize to colon format
                        value = value.replace("-", ":")
                        if ":" not in value:
                            value = ":".join([value[i:i+2] for i in range(0, 6, 2)])
                else:
                    # MAC should be 6 octets: AA:BB:CC:DD:EE:FF
                    if len(value.replace(":", "").replace("-", "")) == 12:
                        # Normalize to colon format
                        value = value.replace("-", ":")
                        if ":" not in value:
                            value = ":".join([value[i:i+2] for i in range(0, 12, 2)])

                client = self._get_active_client()
                if client:
                    if client.add_device_alert(value, alert_type):
                        store.append([value])

        dialog.destroy()

    def _on_remove_device_alert(self, widget, tree, alert_type):
        """Remove a device from the alert list"""
        selection = tree.get_selection()
        model, tree_iter = selection.get_selected()
        if tree_iter:
            mac = model.get_value(tree_iter, 0)
            client = self._get_active_client()
            if client:
                if client.remove_device_alert(mac, alert_type):
                    model.remove(tree_iter)

    def _on_apply_filter_default(self, widget):
        """Apply the filter default setting"""
        phy = self._filter_phy_combo.get_active_id()
        block = self._filter_block_radio.get_active()

        client = self._get_active_client()
        if client:
            if client.set_filter_default(phy, block):
                self._show_info_dialog("Filter Updated", "Filter default for %s set to %s" % (phy, "Block" if block else "Allow"))

    def _on_add_mac_filter(self, widget, store):
        """Add a MAC filter"""
        mac = self._mac_entry.get_text().strip().upper()
        phy = self._filter_phy_combo.get_active_id()
        action = self._mac_action_combo.get_active_id()

        if mac:
            client = self._get_active_client()
            if client:
                block = (action == "block")
                if client.add_mac_filter(phy, mac, block):
                    store.append([mac, phy, "Block" if block else "Allow"])
                    self._mac_entry.set_text("")

    def _on_remove_mac_filter(self, widget, tree):
        """Remove a MAC filter"""
        selection = tree.get_selection()
        model, tree_iter = selection.get_selected()
        if tree_iter:
            mac = model.get_value(tree_iter, 0)
            phy = model.get_value(tree_iter, 1)

            client = self._get_active_client()
            if client:
                if client.remove_mac_filter(phy, mac):
                    model.remove(tree_iter)

    def _show_info_dialog(self, title, message):
        """Show an info dialog"""
        dialog = Gtk.MessageDialog(
            transient_for=self.gtkwin,
            flags=0,
            message_type=Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.OK,
            text=title
        )
        dialog.format_secondary_text(message)
        dialog.run()
        dialog.destroy()

    def _on_statusbar_servers_click(self):
        """Handle click on Servers label in statusbar - opens Connections dialog"""
        self.on_connections_settings(None, initial_tab=0)

    def _on_statusbar_sources_click(self):
        """Handle click on Sources label in statusbar - opens Connections dialog on Datasources tab"""
        self.on_connections_settings(None, initial_tab=1)

    def _on_statusbar_server_toggle(self, server_id, is_connected):
        """Handle click on server indicator in statusbar - toggles connection"""
        if server_id not in self.server_tabs:
            return

        if is_connected:
            # Disconnect
            self.client_stop(server_id)
        else:
            # Connect
            self.client_start(server_id)

    def update_statusbar(self):
        if self.map is not None:
            on_map = len(self.map.markers)
        else:
            on_map = 0

        text = "Networks: %s in the current session, %s total, %s in the network list, %s on the map" % \
               (len(self.networks.recent_networks), len(self.networks.networks), len(self.network_list.network_iter),
                on_map)
        self.statusbar.push(self.statusbar_context, text)


if __name__ == "__main__":
    import kismet.core as core

    core.main()
