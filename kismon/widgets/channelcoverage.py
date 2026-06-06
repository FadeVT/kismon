from gi.repository import Gtk, Gdk, GLib, Pango


class ChannelCoverage:
    """Widget displaying channel coverage by datasources with color-coded channel boxes."""

    # Channel definitions
    CHANNELS_2GHZ = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13"]
    CHANNELS_5GHZ = ["36", "40", "44", "48", "52", "56", "60", "64",
                    "100", "104", "108", "112", "116", "120", "124", "128",
                    "132", "136", "140", "144", "149", "153", "157", "161", "165"]

    # Color palette for datasources (40 distinct, easily distinguishable colors)
    # Supports up to 40 adapters (one per channel scenario)
    DATASOURCE_COLORS = [
        # Primary colors (high saturation)
        "#F44336",  # Red
        "#4CAF50",  # Green
        "#2196F3",  # Blue
        "#FF9800",  # Orange
        "#9C27B0",  # Purple
        "#00BCD4",  # Cyan
        "#FFEB3B",  # Yellow
        "#E91E63",  # Pink
        # Secondary colors
        "#8BC34A",  # Light Green
        "#3F51B5",  # Indigo
        "#FF5722",  # Deep Orange
        "#009688",  # Teal
        "#673AB7",  # Deep Purple
        "#03A9F4",  # Light Blue
        "#CDDC39",  # Lime
        "#795548",  # Brown
        # Tertiary variations
        "#00E676",  # Green A400
        "#FF4081",  # Pink A200
        "#40C4FF",  # Light Blue A200
        "#FFD740",  # Amber A200
        "#7C4DFF",  # Deep Purple A200
        "#64FFDA",  # Teal A200
        "#FF6E40",  # Deep Orange A200
        "#B388FF",  # Deep Purple A100
        # More variations
        "#69F0AE",  # Green A200
        "#FFAB40",  # Orange A200
        "#536DFE",  # Indigo A200
        "#F06292",  # Pink 300
        "#4DD0E1",  # Cyan 300
        "#AED581",  # Light Green 300
        "#FFB74D",  # Orange 300
        "#BA68C8",  # Purple 300
        # Additional distinct colors
        "#81D4FA",  # Light Blue 200
        "#CE93D8",  # Purple 200
        "#80CBC4",  # Teal 200
        "#FFCC80",  # Orange 200
        "#EF9A9A",  # Red 200
        "#A5D6A7",  # Green 200
        "#90CAF9",  # Blue 200
        "#FFF59D",  # Yellow 200
    ]

    def __init__(self, sources_getter, logger):
        """
        Args:
            sources_getter: Callable that returns dict of {server_id: {uuid: source_data}}
            logger: Logger instance
        """
        self.sources_getter = sources_getter
        self.logger = logger
        self.datasource_colors = {}  # uuid -> color mapping
        self.color_index = 0
        self.channel_boxes = {}  # channel -> Gtk.EventBox
        self.update_timeout_id = None

        self._build_widget()

    def _build_widget(self):
        """Build the main widget layout."""
        main_box = Gtk.VBox(spacing=10)
        main_box.set_margin_start(10)
        main_box.set_margin_end(10)
        main_box.set_margin_top(10)
        main_box.set_margin_bottom(10)

        # Channel coverage grids
        coverage_frame = Gtk.Frame(label="Channel Coverage")
        main_box.pack_start(coverage_frame, False, False, 0)

        coverage_box = Gtk.VBox(spacing=10)
        coverage_box.set_margin_start(10)
        coverage_box.set_margin_end(10)
        coverage_box.set_margin_top(10)
        coverage_box.set_margin_bottom(10)
        coverage_frame.add(coverage_box)

        # 2.4 GHz channels
        ghz24_box = Gtk.VBox(spacing=5)
        coverage_box.pack_start(ghz24_box, False, False, 0)

        ghz24_label = Gtk.Label()
        ghz24_label.set_markup("<b>2.4 GHz</b>")
        ghz24_label.set_property("xalign", 0)
        ghz24_box.pack_start(ghz24_label, False, False, 0)

        ghz24_grid = Gtk.FlowBox()
        ghz24_grid.set_selection_mode(Gtk.SelectionMode.NONE)
        ghz24_grid.set_max_children_per_line(14)
        ghz24_grid.set_min_children_per_line(14)
        ghz24_grid.set_homogeneous(True)
        ghz24_box.pack_start(ghz24_grid, False, False, 0)

        for ch in self.CHANNELS_2GHZ:
            box = self._create_channel_box(ch)
            ghz24_grid.add(box)
            self.channel_boxes[ch] = box

        # 5 GHz channels
        ghz5_box = Gtk.VBox(spacing=5)
        coverage_box.pack_start(ghz5_box, False, False, 0)

        ghz5_label = Gtk.Label()
        ghz5_label.set_markup("<b>5 GHz</b>")
        ghz5_label.set_property("xalign", 0)
        ghz5_box.pack_start(ghz5_label, False, False, 0)

        ghz5_grid = Gtk.FlowBox()
        ghz5_grid.set_selection_mode(Gtk.SelectionMode.NONE)
        ghz5_grid.set_max_children_per_line(17)
        ghz5_grid.set_min_children_per_line(9)
        ghz5_grid.set_homogeneous(True)
        ghz5_box.pack_start(ghz5_grid, False, False, 0)

        for ch in self.CHANNELS_5GHZ:
            box = self._create_channel_box(ch)
            ghz5_grid.add(box)
            self.channel_boxes[ch] = box

        # Legend / Datasources table
        sources_frame = Gtk.Frame(label="Active Datasources")
        main_box.pack_start(sources_frame, True, True, 0)

        sources_scroll = Gtk.ScrolledWindow()
        sources_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        sources_frame.add(sources_scroll)

        # TreeView for datasources
        self.sources_store = Gtk.ListStore(
            str,  # Color (for display)
            str,  # Name
            str,  # Type
            str,  # Mode (Hopping/Locked)
            str,  # Channel(s)
            str,  # Hop Rate
            int,  # Packets
            str,  # Server
        )

        self.sources_treeview = Gtk.TreeView(model=self.sources_store)
        self.sources_treeview.set_headers_visible(True)

        # Color column with colored cell
        color_renderer = Gtk.CellRendererText()
        color_column = Gtk.TreeViewColumn("", color_renderer)
        color_column.set_cell_data_func(color_renderer, self._render_color_cell)
        color_column.set_fixed_width(30)
        color_column.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
        self.sources_treeview.append_column(color_column)

        columns = [
            ("Name", 1, 120),
            ("Type", 2, 100),
            ("Mode", 3, 70),
            ("Channel(s)", 4, 150),
            ("Rate", 5, 60),
            ("Packets", 6, 80),
            ("Server", 7, 60),
        ]

        for title, col_idx, width in columns:
            renderer = Gtk.CellRendererText()
            if title == "Channel(s)":
                renderer.set_property("ellipsize", Pango.EllipsizeMode.END)
            column = Gtk.TreeViewColumn(title, renderer, text=col_idx)
            column.set_resizable(True)
            column.set_min_width(width)
            self.sources_treeview.append_column(column)

        sources_scroll.add(self.sources_treeview)

        # Wrap in scrolled window for the whole widget
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.add(main_box)

        self.widget = scrolled

    def _create_channel_box(self, channel):
        """Create a channel display box."""
        event_box = Gtk.EventBox()
        event_box.set_size_request(40, 30)

        frame = Gtk.Frame()
        frame.set_shadow_type(Gtk.ShadowType.ETCHED_IN)
        event_box.add(frame)

        label = Gtk.Label(label=channel)
        label.set_margin_start(5)
        label.set_margin_end(5)
        label.set_margin_top(3)
        label.set_margin_bottom(3)
        frame.add(label)

        # Store reference to label for color updates
        event_box.channel_label = label
        event_box.channel_frame = frame

        # Default styling (inactive)
        self._set_channel_inactive(event_box)

        return event_box

    def _set_channel_active(self, event_box, color):
        """Set channel box as active with given color."""
        css_provider = Gtk.CssProvider()
        css = """
            frame {{
                background-color: {color};
                border-radius: 3px;
            }}
            label {{
                color: #000000;
                font-weight: bold;
            }}
        """.format(color=color)
        css_provider.load_from_data(css.encode())

        style_context = event_box.channel_frame.get_style_context()
        style_context.add_provider(css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        label_style = event_box.channel_label.get_style_context()
        label_style.add_provider(css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        # Store provider for later removal
        event_box.css_provider = css_provider

    def _set_channel_inactive(self, event_box):
        """Set channel box as inactive (no coverage)."""
        # Remove any existing provider
        if hasattr(event_box, 'css_provider'):
            event_box.channel_frame.get_style_context().remove_provider(event_box.css_provider)
            event_box.channel_label.get_style_context().remove_provider(event_box.css_provider)

        css_provider = Gtk.CssProvider()
        css = """
            frame {
                background-color: #444444;
                border-radius: 3px;
            }
            label {
                color: #888888;
            }
        """
        css_provider.load_from_data(css.encode())

        style_context = event_box.channel_frame.get_style_context()
        style_context.add_provider(css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        label_style = event_box.channel_label.get_style_context()
        label_style.add_provider(css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        event_box.css_provider = css_provider

    def _render_color_cell(self, column, cell, model, iter, data):
        """Render the color cell with background color."""
        color = model.get_value(iter, 0)
        cell.set_property("background", color)
        cell.set_property("text", "  ")

    def _get_datasource_color(self, uuid):
        """Get or assign a color for a datasource."""
        if uuid not in self.datasource_colors:
            self.datasource_colors[uuid] = self.DATASOURCE_COLORS[self.color_index % len(self.DATASOURCE_COLORS)]
            self.color_index += 1
        return self.datasource_colors[uuid]

    def _normalize_channel(self, channel_str):
        """Extract base channel number from channel string like '6HT40' or '36W80'."""
        if not channel_str:
            return None
        # Extract numeric part
        channel = ''.join(filter(str.isdigit, str(channel_str).split('W')[0].split('HT')[0]))
        return channel if channel else None

    def update(self):
        """Update the channel coverage display."""
        all_sources = self.sources_getter()

        # Reset all channels to inactive
        for ch, box in self.channel_boxes.items():
            self._set_channel_inactive(box)

        # Track which channels are covered by which datasource
        channel_coverage = {}  # channel -> (uuid, color)

        # Clear and rebuild sources list
        self.sources_store.clear()

        for server_id, sources in all_sources.items():
            for uuid, source in sources.items():
                if not source.get('running', False):
                    continue

                color = self._get_datasource_color(uuid)

                # Determine mode and channels
                if source.get('hop', 0) > 0:
                    mode = "Hopping"
                    hop_rate = "%d ch/s" % source.get('hop_rate', 5)
                    # Get channels being hopped
                    # If hop_channels is available, use it; otherwise show current channel
                    hop_channels = source.get('hop_channels', [])
                    if hop_channels:
                        channels_str = ", ".join(hop_channels[:10])
                        if len(hop_channels) > 10:
                            channels_str += "..."
                        covered_channels = hop_channels
                    else:
                        # Fallback: assume standard channels based on current channel
                        current = self._normalize_channel(source.get('channel', ''))
                        if current:
                            channels_str = source.get('channel', '-')
                            # For hopping without explicit list, show current but mark as covering typical set
                            if int(current) <= 14:
                                # Assume 2.4 GHz hopping covers 1, 6, 11 at minimum
                                covered_channels = self.CHANNELS_2GHZ
                            else:
                                # Assume 5 GHz hopping
                                covered_channels = self.CHANNELS_5GHZ
                        else:
                            channels_str = "-"
                            covered_channels = []
                else:
                    mode = "Locked"
                    hop_rate = "-"
                    current = source.get('channel', '-')
                    channels_str = str(current)
                    norm_ch = self._normalize_channel(current)
                    covered_channels = [norm_ch] if norm_ch else []

                # Mark covered channels
                for ch in covered_channels:
                    norm_ch = self._normalize_channel(ch)
                    if norm_ch and norm_ch in self.channel_boxes:
                        channel_coverage[norm_ch] = (uuid, color)

                # Add to sources list
                self.sources_store.append([
                    color,
                    source.get('name', 'Unknown'),
                    source.get('type', 'Unknown'),
                    mode,
                    channels_str,
                    hop_rate,
                    source.get('packets', 0),
                    "S%d" % (server_id + 1),
                ])

        # Apply colors to covered channels
        for ch, (uuid, color) in channel_coverage.items():
            if ch in self.channel_boxes:
                self._set_channel_active(self.channel_boxes[ch], color)

        return True  # Continue timer

    def start_updates(self, interval_ms=500):
        """Start periodic updates."""
        if self.update_timeout_id is not None:
            GLib.source_remove(self.update_timeout_id)

        # Initial update
        self.update()

        # Schedule periodic updates
        self.update_timeout_id = GLib.timeout_add(interval_ms, self.update)

    def stop_updates(self):
        """Stop periodic updates."""
        if self.update_timeout_id is not None:
            GLib.source_remove(self.update_timeout_id)
            self.update_timeout_id = None

    def destroy(self):
        """Clean up resources."""
        self.stop_updates()
