from gi.repository import Gtk


# Predefined regions with bounding boxes
REGIONS = {
    "United States": {
        "Alabama": (35.0, -88.5, 30.2, -84.9),
        "Alaska": (71.4, -168.0, 51.2, -130.0),
        "Arizona": (37.0, -114.8, 31.3, -109.0),
        "Arkansas": (36.5, -94.6, 33.0, -89.6),
        "California": (42.0, -124.5, 32.5, -114.1),
        "Colorado": (41.0, -109.1, 37.0, -102.0),
        "Connecticut": (42.1, -73.7, 40.9, -71.8),
        "Delaware": (39.8, -75.8, 38.5, -75.0),
        "Florida": (31.0, -87.6, 24.5, -80.0),
        "Georgia": (35.0, -85.6, 30.4, -80.8),
        "Hawaii": (22.2, -160.3, 18.9, -154.8),
        "Idaho": (49.0, -117.2, 42.0, -111.0),
        "Illinois": (42.5, -91.5, 37.0, -87.5),
        "Indiana": (41.8, -88.1, 37.8, -84.8),
        "Iowa": (43.5, -96.6, 40.4, -90.1),
        "Kansas": (40.0, -102.1, 37.0, -94.6),
        "Kentucky": (39.1, -89.6, 36.5, -81.9),
        "Louisiana": (33.0, -94.0, 29.0, -88.8),
        "Maine": (47.5, -71.1, 43.0, -66.9),
        "Maryland": (39.7, -79.5, 37.9, -75.0),
        "Massachusetts": (42.9, -73.5, 41.2, -69.9),
        "Michigan": (48.3, -90.4, 41.7, -82.4),
        "Minnesota": (49.4, -97.2, 43.5, -89.5),
        "Mississippi": (35.0, -91.7, 30.2, -88.1),
        "Missouri": (40.6, -95.8, 36.0, -89.1),
        "Montana": (49.0, -116.1, 44.4, -104.0),
        "Nebraska": (43.0, -104.1, 40.0, -95.3),
        "Nevada": (42.0, -120.0, 35.0, -114.0),
        "New Hampshire": (45.3, -72.6, 42.7, -70.6),
        "New Jersey": (41.4, -75.6, 38.9, -73.9),
        "New Mexico": (37.0, -109.1, 31.3, -103.0),
        "New York": (45.0, -79.8, 40.5, -71.8),
        "North Carolina": (36.6, -84.3, 33.8, -75.4),
        "North Dakota": (49.0, -104.1, 45.9, -96.6),
        "Ohio": (42.3, -84.8, 38.4, -80.5),
        "Oklahoma": (37.0, -103.0, 33.6, -94.4),
        "Oregon": (46.3, -124.6, 42.0, -116.5),
        "Pennsylvania": (42.3, -80.5, 39.7, -74.7),
        "Rhode Island": (42.0, -71.9, 41.1, -71.1),
        "South Carolina": (35.2, -83.4, 32.0, -78.5),
        "South Dakota": (45.9, -104.1, 42.5, -96.4),
        "Tennessee": (36.7, -90.3, 35.0, -81.6),
        "Texas": (36.5, -106.6, 25.8, -93.5),
        "Utah": (42.0, -114.1, 37.0, -109.0),
        "Vermont": (45.0, -73.4, 42.7, -71.5),
        "Virginia": (39.5, -83.7, 36.5, -75.2),
        "Washington": (49.0, -124.8, 45.5, -116.9),
        "West Virginia": (40.6, -82.6, 37.2, -77.7),
        "Wisconsin": (47.1, -92.9, 42.5, -86.2),
        "Wyoming": (45.0, -111.1, 41.0, -104.0),
    },
    "Canada": {
        "Alberta": (60.0, -120.0, 49.0, -110.0),
        "British Columbia": (60.0, -139.1, 48.3, -114.0),
        "Manitoba": (60.0, -102.0, 49.0, -88.9),
        "New Brunswick": (48.1, -69.1, 44.6, -63.7),
        "Newfoundland and Labrador": (60.4, -67.8, 46.6, -52.6),
        "Nova Scotia": (47.0, -66.3, 43.4, -59.7),
        "Ontario": (56.9, -95.2, 41.7, -74.3),
        "Prince Edward Island": (47.1, -64.4, 45.9, -61.9),
        "Quebec": (62.6, -79.8, 44.9, -57.1),
        "Saskatchewan": (60.0, -110.0, 49.0, -101.4),
    },
    "United Kingdom": {
        "England": (55.8, -6.4, 49.9, 1.8),
        "Scotland": (60.9, -7.7, 54.6, -0.7),
        "Wales": (53.4, -5.3, 51.4, -2.6),
        "Northern Ireland": (55.3, -8.2, 54.0, -5.4),
    },
    "Europe": {
        "France": (51.1, -5.2, 42.3, 8.2),
        "Germany": (55.1, 5.9, 47.3, 15.0),
        "Spain": (43.8, -9.3, 36.0, 3.3),
        "Italy": (47.1, 6.6, 36.6, 18.5),
        "Netherlands": (53.6, 3.4, 50.8, 7.2),
        "Belgium": (51.5, 2.5, 49.5, 6.4),
        "Switzerland": (47.8, 6.0, 45.8, 10.5),
        "Austria": (49.0, 9.5, 46.4, 17.2),
        "Poland": (54.8, 14.1, 49.0, 24.2),
        "Sweden": (69.1, 11.1, 55.3, 24.2),
    },
}


class MapDownloadWindow:
    def __init__(self, map_obj, config=None):
        self.map = map_obj
        self.config = config
        self.gtkwin = Gtk.Window()
        self.gtkwin.set_position(Gtk.WindowPosition.CENTER)
        self.gtkwin.connect("destroy", self.on_destroy)
        self.gtkwin.set_default_size(960, 540)  # 16:9 aspect ratio
        self.gtkwin.set_title("Download Map Tiles")

        # Initialize config section for map downloads if not exists
        if self.config is not None:
            if 'map_downloads' not in self.config:
                self.config['map_downloads'] = {
                    'last_country': '',
                    'last_region': '',
                    'history': []
                }

        vbox = Gtk.VBox(spacing=10)
        vbox.set_property('margin', 10)
        self.gtkwin.add(vbox)

        # Instructions
        label = Gtk.Label()
        label.set_markup("<b>Download Map Tiles for Offline Use</b>\n\n"
                        "Select a predefined region or use the current visible map area.")
        label.set_line_wrap(True)
        vbox.pack_start(label, False, False, 0)

        # Notebook for different selection methods
        notebook = Gtk.Notebook()
        vbox.pack_start(notebook, True, True, 0)

        # Tab 1: Predefined Regions
        region_page = self.create_region_page()
        notebook.append_page(region_page)
        notebook.set_tab_label_text(region_page, "Predefined Regions")

        # Tab 2: Current View
        current_page = self.create_current_view_page()
        notebook.append_page(current_page)
        notebook.set_tab_label_text(current_page, "Current View")

        # Tab 3: Download History
        history_page = self.create_history_page()
        notebook.append_page(history_page)
        notebook.set_tab_label_text(history_page, "Downloaded Regions")

        # Zoom levels (common to both)
        zoom_frame = Gtk.Frame()
        zoom_frame.set_label("Zoom Levels")
        vbox.pack_start(zoom_frame, False, False, 0)

        zoom_grid = Gtk.Grid()
        zoom_grid.set_row_spacing(5)
        zoom_grid.set_column_spacing(10)
        zoom_grid.set_property('margin', 10)
        zoom_frame.add(zoom_grid)

        current_zoom = self.map.osm.get_property("zoom")

        label = Gtk.Label(label="From Zoom Level:")
        label.set_property("xalign", 0)
        zoom_grid.attach(label, 0, 0, 1, 1)
        self.zoom_start_spin = Gtk.SpinButton()
        self.zoom_start_spin.set_range(1, 18)
        self.zoom_start_spin.set_increments(1, 1)
        self.zoom_start_spin.set_value(max(1, current_zoom - 1))
        zoom_grid.attach(self.zoom_start_spin, 1, 0, 1, 1)

        label = Gtk.Label(label="To Zoom Level:")
        label.set_property("xalign", 0)
        zoom_grid.attach(label, 0, 1, 1, 1)
        self.zoom_end_spin = Gtk.SpinButton()
        self.zoom_end_spin.set_range(1, 18)
        self.zoom_end_spin.set_increments(1, 1)
        self.zoom_end_spin.set_value(min(18, current_zoom + 1))
        zoom_grid.attach(self.zoom_end_spin, 1, 1, 1, 1)

        # Info label
        info_label = Gtk.Label()
        info_label.set_markup("<i>Note: Large regions will be automatically split into smaller chunks to stay within download limits.\n"
                             "Downloads may take several minutes depending on area size and zoom levels.</i>")
        info_label.set_line_wrap(True)
        vbox.pack_start(info_label, False, False, 0)

        # Progress bar
        self.progress_bar = Gtk.ProgressBar()
        self.progress_bar.set_text("Ready")
        self.progress_bar.set_show_text(True)
        self.progress_bar.set_no_show_all(True)
        vbox.pack_start(self.progress_bar, False, False, 0)

        # Buttons
        button_box = Gtk.HBox(spacing=5)
        vbox.pack_start(button_box, False, False, 0)

        self.download_btn = Gtk.Button(label="Download Tiles")
        self.download_btn.connect("clicked", self.on_download)
        button_box.pack_start(self.download_btn, True, True, 0)

        close_btn = Gtk.Button(label="Close")
        close_btn.connect("clicked", lambda w: self.gtkwin.destroy())
        button_box.pack_start(close_btn, True, True, 0)

        self.gtkwin.show_all()

    def create_region_page(self):
        """Create the predefined regions selection page"""
        vbox = Gtk.VBox(spacing=10)
        vbox.set_property('margin', 10)

        label = Gtk.Label(label="Select a country and region:")
        label.set_property("xalign", 0)
        vbox.pack_start(label, False, False, 0)

        hbox = Gtk.HBox(spacing=10)
        vbox.pack_start(hbox, False, False, 0)

        # Country dropdown
        label = Gtk.Label(label="Country:")
        hbox.pack_start(label, False, False, 0)

        self.country_combo = Gtk.ComboBoxText()
        countries = sorted(REGIONS.keys())
        for country in countries:
            self.country_combo.append_text(country)

        # Restore last selected country or default to first
        last_country = ''
        if self.config and 'map_downloads' in self.config:
            last_country = self.config['map_downloads'].get('last_country', '')

        if last_country and last_country in countries:
            self.country_combo.set_active(countries.index(last_country))
        else:
            self.country_combo.set_active(0)

        self.country_combo.connect("changed", self.on_country_changed)
        hbox.pack_start(self.country_combo, True, True, 0)

        # Region dropdown
        label = Gtk.Label(label="Region:")
        hbox.pack_start(label, False, False, 0)

        self.region_combo = Gtk.ComboBoxText()
        hbox.pack_start(self.region_combo, True, True, 0)

        # Show selected area info
        self.region_info_label = Gtk.Label()
        self.region_info_label.set_line_wrap(True)
        self.region_info_label.set_property("xalign", 0)
        vbox.pack_start(self.region_info_label, False, False, 0)

        # Now connect the signal and populate regions
        self.region_combo.connect("changed", self.on_region_changed)
        self.on_country_changed(self.country_combo)

        # Restore last selected region after populating
        if self.config and 'map_downloads' in self.config:
            last_region = self.config['map_downloads'].get('last_region', '')
            country = self.country_combo.get_active_text()
            if country and last_region and last_region in REGIONS.get(country, {}):
                regions = sorted(REGIONS[country].keys())
                if last_region in regions:
                    self.region_combo.set_active(regions.index(last_region))

        return vbox

    def create_current_view_page(self):
        """Create the current view selection page"""
        vbox = Gtk.VBox(spacing=10)
        vbox.set_property('margin', 10)

        label = Gtk.Label()
        label.set_markup("Download tiles for the area currently visible on the map.\n\n"
                        "Zoom and pan the main map to the desired area, then click the button below.")
        label.set_line_wrap(True)
        label.set_property("xalign", 0)
        vbox.pack_start(label, False, False, 0)

        # Show current bounds
        self.current_bounds_label = Gtk.Label()
        self.current_bounds_label.set_line_wrap(True)
        self.current_bounds_label.set_property("xalign", 0)
        vbox.pack_start(self.current_bounds_label, False, False, 0)

        refresh_btn = Gtk.Button(label="Refresh from Current Map View")
        refresh_btn.connect("clicked", self.on_refresh_current_view)
        vbox.pack_start(refresh_btn, False, False, 0)

        # Initialize with current view
        self.on_refresh_current_view(None)

        return vbox

    def create_history_page(self):
        """Create the download history page"""
        vbox = Gtk.VBox(spacing=10)
        vbox.set_property('margin', 10)

        label = Gtk.Label()
        label.set_markup("<b>Previously Downloaded Regions</b>\n"
                        "This list shows regions you've downloaded for offline use.")
        label.set_line_wrap(True)
        label.set_property("xalign", 0)
        vbox.pack_start(label, False, False, 0)

        # Create list store for history: Region, Country, Zoom Range, Date
        self.history_store = Gtk.ListStore(str, str, str, str)
        self._populate_history()

        # TreeView
        tree = Gtk.TreeView(model=self.history_store)
        tree.set_headers_visible(True)

        renderer = Gtk.CellRendererText()
        col_region = Gtk.TreeViewColumn("Region", renderer, text=0)
        col_region.set_expand(True)
        tree.append_column(col_region)

        col_country = Gtk.TreeViewColumn("Country", renderer, text=1)
        tree.append_column(col_country)

        col_zoom = Gtk.TreeViewColumn("Zoom Levels", renderer, text=2)
        tree.append_column(col_zoom)

        col_date = Gtk.TreeViewColumn("Downloaded", renderer, text=3)
        tree.append_column(col_date)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.add(tree)
        vbox.pack_start(scroll, True, True, 0)

        # Buttons
        btn_box = Gtk.HBox(spacing=5)
        vbox.pack_start(btn_box, False, False, 0)

        clear_btn = Gtk.Button(label="Clear History")
        clear_btn.connect("clicked", self.on_clear_history)
        btn_box.pack_start(clear_btn, False, False, 0)

        return vbox

    def _populate_history(self):
        """Populate the history list from config"""
        self.history_store.clear()
        if self.config and 'map_downloads' in self.config:
            history = self.config['map_downloads'].get('history', [])
            for entry in history:
                self.history_store.append([
                    entry.get('region', 'Custom Area'),
                    entry.get('country', ''),
                    entry.get('zoom', ''),
                    entry.get('date', '')
                ])

    def on_clear_history(self, widget):
        """Clear the download history"""
        if self.config and 'map_downloads' in self.config:
            self.config['map_downloads']['history'] = []
        self.history_store.clear()

    def _add_to_history(self, region, country, zoom_start, zoom_end):
        """Add a download to history"""
        if self.config is None:
            return

        import datetime
        entry = {
            'region': region,
            'country': country,
            'zoom': f"{zoom_start}-{zoom_end}",
            'date': datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        }

        # Add to config
        if 'map_downloads' not in self.config:
            self.config['map_downloads'] = {'last_country': '', 'last_region': '', 'history': []}

        # Check if this region already exists in history, update it instead of adding duplicate
        history = self.config['map_downloads']['history']
        for i, h in enumerate(history):
            if h.get('region') == region and h.get('country') == country:
                history[i] = entry
                self._populate_history()
                return

        # Add new entry (keep last 20)
        history.insert(0, entry)
        if len(history) > 20:
            history.pop()

        self._populate_history()

    def on_country_changed(self, combo):
        """Update region list when country changes"""
        country = combo.get_active_text()
        if not country:
            return

        # Clear and repopulate region combo
        self.region_combo.remove_all()
        regions = sorted(REGIONS[country].keys())
        for region in regions:
            self.region_combo.append_text(region)

        if regions:
            self.region_combo.set_active(0)

    def on_region_changed(self, combo):
        """Update info label when region changes"""
        country = self.country_combo.get_active_text()
        region = combo.get_active_text()

        if country and region:
            bounds = REGIONS[country][region]
            self.region_info_label.set_markup(
                f"<b>Selected:</b> {region}, {country}\n"
                f"<b>Bounds:</b> N:{bounds[0]:.2f}° S:{bounds[2]:.2f}° W:{bounds[1]:.2f}° E:{bounds[3]:.2f}°"
            )

    def on_refresh_current_view(self, widget):
        """Refresh the current view bounds"""
        # get_bbox() returns two points: (point1, point2)
        # Each point is an OsmGpsMapPoint with .rlat and .rlon in radians
        bbox = self.map.osm.get_bbox()
        import math
        pt1, pt2 = bbox
        # Convert radians to degrees
        lat1 = math.degrees(pt1.rlat)
        lon1 = math.degrees(pt1.rlon)
        lat2 = math.degrees(pt2.rlat)
        lon2 = math.degrees(pt2.rlon)

        # Determine which is north/south
        lat_max = max(lat1, lat2)
        lat_min = min(lat1, lat2)
        lon_max = max(lon1, lon2)
        lon_min = min(lon1, lon2)

        self.current_bounds_label.set_markup(
            f"<b>Current Map View:</b>\n"
            f"North: {lat_max:.4f}°  South: {lat_min:.4f}°\n"
            f"West: {lon_min:.4f}°  East: {lon_max:.4f}°"
        )

    def on_download(self, widget):
        """Start downloading tiles"""
        try:
            # Determine which tab is active
            notebook = widget.get_parent().get_parent().get_children()[1]
            current_page = notebook.get_current_page()

            country = ''
            region = ''

            if current_page == 0:  # Predefined region
                country = self.country_combo.get_active_text()
                region = self.region_combo.get_active_text()

                if not country or not region:
                    self.show_error("Please select a country and region")
                    return

                # Save last selection to config
                if self.config and 'map_downloads' in self.config:
                    self.config['map_downloads']['last_country'] = country
                    self.config['map_downloads']['last_region'] = region

                bounds = REGIONS[country][region]
                lat1, lon1, lat2, lon2 = bounds

            elif current_page == 1:  # Current view
                # get_bbox() returns two points: (point1, point2)
                import math
                bbox = self.map.osm.get_bbox()
                pt1, pt2 = bbox
                # Convert radians to degrees
                lat_pt1 = math.degrees(pt1.rlat)
                lon_pt1 = math.degrees(pt1.rlon)
                lat_pt2 = math.degrees(pt2.rlat)
                lon_pt2 = math.degrees(pt2.rlon)

                # Determine bounds
                lat1 = max(lat_pt1, lat_pt2)  # north
                lat2 = min(lat_pt1, lat_pt2)  # south
                lon1 = min(lon_pt1, lon_pt2)  # west
                lon2 = max(lon_pt1, lon_pt2)  # east

                region = "Current View"
                country = ""

            else:  # History tab - don't download from here
                self.show_error("Please select the 'Predefined Regions' or 'Current View' tab to download.")
                return

            zoom_start = int(self.zoom_start_spin.get_value())
            zoom_end = int(self.zoom_end_spin.get_value())

            if zoom_start > zoom_end:
                self.show_error("Start zoom must be less than or equal to end zoom")
                return

            # Disable button and show progress
            self.download_btn.set_sensitive(False)
            self.progress_bar.show()
            self.progress_bar.set_text("Calculating tiles...")
            self.progress_bar.pulse()

            # Progress callback to update UI
            def update_progress(message):
                self.progress_bar.set_text(message)
                self.progress_bar.pulse()
                # Process pending GTK events to update UI
                while Gtk.events_pending():
                    Gtk.main_iteration()

            # Start download
            success = self.map.download_region(lat1, lon1, lat2, lon2, zoom_start, zoom_end,
                                              progress_callback=update_progress)

            if success:
                self.progress_bar.set_text("Download complete!")
                self.progress_bar.set_fraction(1.0)
                self.show_info("Map tiles downloaded successfully!")
                # Add to download history
                self._add_to_history(region, country, zoom_start, zoom_end)
            else:
                self.progress_bar.set_text("Download failed")
                self.show_error("Failed to download map tiles. Check the logs for details.")

            self.download_btn.set_sensitive(True)

        except Exception as e:
            self.show_error("Error: %s" % str(e))
            self.download_btn.set_sensitive(True)

    def show_error(self, message):
        """Show error dialog"""
        dialog = Gtk.MessageDialog(
            transient_for=self.gtkwin,
            flags=0,
            message_type=Gtk.MessageType.ERROR,
            buttons=Gtk.ButtonsType.OK,
            text="Error"
        )
        dialog.format_secondary_text(message)
        dialog.run()
        dialog.destroy()

    def show_info(self, message):
        """Show info dialog"""
        dialog = Gtk.MessageDialog(
            transient_for=self.gtkwin,
            flags=0,
            message_type=Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.OK,
            text="Success"
        )
        dialog.format_secondary_text(message)
        dialog.run()
        dialog.destroy()

    def on_destroy(self, window):
        self.gtkwin = None
