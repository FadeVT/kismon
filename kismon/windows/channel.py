from gi.repository import Gtk


class ChannelWindow:
    # Common channel presets
    CHANNELS_2GHZ = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11"]
    CHANNELS_2GHZ_NONOVERLAP = ["1", "6", "11"]
    CHANNELS_5GHZ = ["36", "40", "44", "48", "52", "56", "60", "64",
                    "100", "104", "108", "112", "116", "120", "124", "128",
                    "132", "136", "140", "144", "149", "153", "157", "161", "165"]
    CHANNELS_5GHZ_COMMON = ["36", "40", "44", "48", "149", "153", "157", "161", "165"]

    def __init__(self, sources, client_thread, parent):
        self.sources = sources
        self.client_thread = client_thread
        self.changes = {}
        self.widgets = {}

        self.gtkwin = Gtk.Window()
        self.gtkwin.set_transient_for(parent)
        self.gtkwin.set_position(Gtk.WindowPosition.CENTER)
        self.gtkwin.set_default_size(600, 500)
        self.gtkwin.set_title("Configure Channels")

        self.vbox = None
        self.sources_list = None
        self.init_box()

    def init_box(self):
        vbox = Gtk.VBox(spacing=10)
        vbox.set_property('margin', 10)

        self.sources_list = Gtk.VBox(spacing=10)
        sources_list_scroll = Gtk.ScrolledWindow()
        sources_list_scroll.add(self.sources_list)
        sources_list_scroll.get_children()[0].set_shadow_type(Gtk.ShadowType.NONE)
        sources_list_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        vbox.pack_start(sources_list_scroll, True, True, 0)

        for uuid in self.sources:
            self.widgets[uuid] = {}
            source = self.sources[uuid]
            frame = Gtk.Frame()
            frame.set_label(source['name'])
            self.sources_list.pack_start(frame, False, False, 0)

            main_box = Gtk.VBox(spacing=10)
            main_box.set_margin_start(10)
            main_box.set_margin_end(10)
            main_box.set_margin_top(10)
            main_box.set_margin_bottom(10)
            frame.add(main_box)

            # === Mode Selection ===
            mode_box = Gtk.HBox(spacing=20)
            main_box.pack_start(mode_box, False, False, 0)

            hop_radio = Gtk.RadioButton.new_with_label_from_widget(None, 'Channel Hopping')
            lock_radio = Gtk.RadioButton.new_with_label_from_widget(hop_radio, 'Lock to Channel')

            if source["hop"] > 0:
                hop_radio.set_active(True)
            else:
                lock_radio.set_active(True)

            mode_box.pack_start(hop_radio, False, False, 0)
            mode_box.pack_start(lock_radio, False, False, 0)

            # === Hop Settings Frame ===
            hop_frame = Gtk.Frame(label="Hopping Settings")
            main_box.pack_start(hop_frame, False, False, 0)
            hop_box = Gtk.VBox(spacing=8)
            hop_box.set_margin_start(10)
            hop_box.set_margin_end(10)
            hop_box.set_margin_top(10)
            hop_box.set_margin_bottom(10)
            hop_frame.add(hop_box)
            self.widgets[uuid]["hop_frame"] = hop_frame

            # Hop Rate
            rate_box = Gtk.HBox(spacing=10)
            hop_box.pack_start(rate_box, False, False, 0)

            rate_label = Gtk.Label(label="Hop Rate:")
            rate_label.set_property("xalign", 0)
            rate_label.set_size_request(120, -1)
            rate_box.pack_start(rate_label, False, False, 0)

            rate_spin = Gtk.SpinButton()
            rate_spin.set_numeric(True)
            rate_spin.set_increments(1, 10)
            rate_spin.set_range(1, 100)
            rate_spin.set_value(source.get("hop_rate", 5))
            rate_box.pack_start(rate_spin, False, False, 0)
            self.widgets[uuid]["hop_rate"] = rate_spin

            rate_unit = Gtk.Label(label="channels/second")
            rate_box.pack_start(rate_unit, False, False, 0)

            # Shuffle
            shuffle_box = Gtk.HBox(spacing=10)
            hop_box.pack_start(shuffle_box, False, False, 0)

            shuffle_check = Gtk.CheckButton(label="Shuffle channels (randomize hop order)")
            shuffle_check.set_active(source.get("shuffle", False))
            shuffle_box.pack_start(shuffle_check, False, False, 0)
            self.widgets[uuid]["shuffle"] = shuffle_check

            # Channel Selection Mode
            channel_mode_box = Gtk.HBox(spacing=10)
            hop_box.pack_start(channel_mode_box, False, False, 0)

            channel_mode_label = Gtk.Label(label="Channel Selection:")
            channel_mode_label.set_property("xalign", 0)
            channel_mode_label.set_size_request(120, -1)
            channel_mode_box.pack_start(channel_mode_label, False, False, 0)

            quick_radio = Gtk.RadioButton.new_with_label_from_widget(None, 'Quick Select')
            custom_radio = Gtk.RadioButton.new_with_label_from_widget(quick_radio, 'Custom')
            channel_mode_box.pack_start(quick_radio, False, False, 0)
            channel_mode_box.pack_start(custom_radio, False, False, 0)
            self.widgets[uuid]["quick_radio"] = quick_radio
            self.widgets[uuid]["custom_radio"] = custom_radio

            # Quick Select Channels
            quick_frame = Gtk.Frame()
            hop_box.pack_start(quick_frame, False, False, 0)
            quick_box = Gtk.VBox(spacing=5)
            quick_box.set_margin_start(10)
            quick_box.set_margin_end(10)
            quick_box.set_margin_top(5)
            quick_box.set_margin_bottom(5)
            quick_frame.add(quick_box)
            self.widgets[uuid]["quick_frame"] = quick_frame

            # 2.4 GHz channels
            ghz24_label = Gtk.Label()
            ghz24_label.set_markup("<b>2.4 GHz:</b>")
            ghz24_label.set_property("xalign", 0)
            quick_box.pack_start(ghz24_label, False, False, 0)

            ghz24_box = Gtk.HBox(spacing=5)
            quick_box.pack_start(ghz24_box, False, False, 0)

            self.widgets[uuid]["quick_channels"] = {}
            for ch in self.CHANNELS_2GHZ_NONOVERLAP + ["2", "3", "4", "5", "7", "8", "9", "10"]:
                if ch in self.CHANNELS_2GHZ_NONOVERLAP:
                    check = Gtk.CheckButton(label=ch)
                    check.set_active(True)  # Default non-overlapping channels
                    ghz24_box.pack_start(check, False, False, 0)
                    self.widgets[uuid]["quick_channels"][ch] = check

            # Add remaining 2.4GHz channels as secondary row
            ghz24_box2 = Gtk.HBox(spacing=5)
            quick_box.pack_start(ghz24_box2, False, False, 0)
            for ch in ["2", "3", "4", "5", "7", "8", "9", "10"]:
                check = Gtk.CheckButton(label=ch)
                ghz24_box2.pack_start(check, False, False, 0)
                self.widgets[uuid]["quick_channels"][ch] = check

            # 5 GHz channels
            ghz5_label = Gtk.Label()
            ghz5_label.set_markup("<b>5 GHz:</b>")
            ghz5_label.set_property("xalign", 0)
            quick_box.pack_start(ghz5_label, False, False, 0)

            ghz5_box = Gtk.HBox(spacing=5)
            quick_box.pack_start(ghz5_box, False, False, 0)
            for ch in self.CHANNELS_5GHZ_COMMON:
                check = Gtk.CheckButton(label=ch)
                ghz5_box.pack_start(check, False, False, 0)
                self.widgets[uuid]["quick_channels"][ch] = check

            # Preset buttons
            preset_box = Gtk.HBox(spacing=10)
            quick_box.pack_start(preset_box, False, False, 0)

            all_24_btn = Gtk.Button(label="All 2.4 GHz")
            all_24_btn.connect("clicked", self.on_preset_all_24, uuid)
            preset_box.pack_start(all_24_btn, False, False, 0)

            all_5_btn = Gtk.Button(label="All 5 GHz")
            all_5_btn.connect("clicked", self.on_preset_all_5, uuid)
            preset_box.pack_start(all_5_btn, False, False, 0)

            clear_btn = Gtk.Button(label="Clear All")
            clear_btn.connect("clicked", self.on_preset_clear, uuid)
            preset_box.pack_start(clear_btn, False, False, 0)

            # Custom Channel Entry
            custom_frame = Gtk.Frame()
            hop_box.pack_start(custom_frame, False, False, 0)
            custom_box = Gtk.VBox(spacing=5)
            custom_box.set_margin_start(10)
            custom_box.set_margin_end(10)
            custom_box.set_margin_top(5)
            custom_box.set_margin_bottom(5)
            custom_frame.add(custom_box)
            self.widgets[uuid]["custom_frame"] = custom_frame

            custom_label = Gtk.Label(label="Enter channels (comma-separated, e.g., '1,6,11,36HT40,149W80'):")
            custom_label.set_property("xalign", 0)
            custom_box.pack_start(custom_label, False, False, 0)

            custom_entry = Gtk.Entry()
            custom_entry.set_placeholder_text("1,6,11,36,40,44,48,149,153,157,161,165")
            custom_box.pack_start(custom_entry, False, False, 0)
            self.widgets[uuid]["custom_entry"] = custom_entry

            # Initially hide custom frame
            custom_frame.hide()

            # === Lock Settings Frame ===
            lock_frame = Gtk.Frame(label="Lock Settings")
            main_box.pack_start(lock_frame, False, False, 0)
            lock_box = Gtk.VBox(spacing=8)
            lock_box.set_margin_start(10)
            lock_box.set_margin_end(10)
            lock_box.set_margin_top(10)
            lock_box.set_margin_bottom(10)
            lock_frame.add(lock_box)
            self.widgets[uuid]["lock_frame"] = lock_frame

            lock_entry_box = Gtk.HBox(spacing=10)
            lock_box.pack_start(lock_entry_box, False, False, 0)

            lock_label = Gtk.Label(label="Channel:")
            lock_label.set_property("xalign", 0)
            lock_label.set_size_request(120, -1)
            lock_entry_box.pack_start(lock_label, False, False, 0)

            lock_entry = Gtk.Entry()
            lock_entry.set_width_chars(15)
            if source["hop"] == 0:
                lock_entry.set_text(str(source.get("channel", "6")))
            else:
                lock_entry.set_text("6")
            lock_entry_box.pack_start(lock_entry, False, False, 0)
            self.widgets[uuid]["lock_channel"] = lock_entry

            lock_help = Gtk.Label(label="(e.g., 6, 6HT40, 36W80)")
            lock_entry_box.pack_start(lock_help, False, False, 0)

            # Connect mode radio buttons
            hop_radio.connect("toggled", self.on_mode_changed, uuid, "hop")
            lock_radio.connect("toggled", self.on_mode_changed, uuid, "lock")
            quick_radio.connect("toggled", self.on_channel_mode_changed, uuid)
            custom_radio.connect("toggled", self.on_channel_mode_changed, uuid)

            # Set initial state
            if source["hop"] > 0:
                lock_frame.set_sensitive(False)
            else:
                hop_frame.set_sensitive(False)

        # Button box
        button_box = Gtk.HBox(spacing=10)
        vbox.pack_end(button_box, False, False, 0)

        close_button = Gtk.Button(label="Close")
        close_button.connect("clicked", self.on_cancel)
        button_box.pack_end(close_button, False, False, 0)

        apply_button = Gtk.Button(label="Apply")
        apply_button.connect("clicked", self.on_apply)
        button_box.pack_end(apply_button, False, False, 0)

        refresh_button = Gtk.Button(label="Refresh")
        refresh_button.connect("clicked", self.on_refresh)
        button_box.pack_end(refresh_button, False, False, 0)

        if self.vbox:
            self.gtkwin.remove(self.vbox)
        self.vbox = vbox

        self.gtkwin.add(vbox)
        self.gtkwin.show_all()

        # Hide custom frames initially (after show_all)
        for uuid in self.widgets:
            self.widgets[uuid]["custom_frame"].hide()

    def on_mode_changed(self, widget, uuid, mode):
        if not widget.get_active():
            return

        self.changes[uuid] = {"mode": mode}

        if mode == "hop":
            self.widgets[uuid]["hop_frame"].set_sensitive(True)
            self.widgets[uuid]["lock_frame"].set_sensitive(False)
        else:
            self.widgets[uuid]["hop_frame"].set_sensitive(False)
            self.widgets[uuid]["lock_frame"].set_sensitive(True)

    def on_channel_mode_changed(self, widget, uuid):
        if self.widgets[uuid]["quick_radio"].get_active():
            self.widgets[uuid]["quick_frame"].show()
            self.widgets[uuid]["custom_frame"].hide()
        else:
            self.widgets[uuid]["quick_frame"].hide()
            self.widgets[uuid]["custom_frame"].show()

    def on_preset_all_24(self, widget, uuid):
        for ch in self.CHANNELS_2GHZ:
            if ch in self.widgets[uuid]["quick_channels"]:
                self.widgets[uuid]["quick_channels"][ch].set_active(True)

    def on_preset_all_5(self, widget, uuid):
        for ch in self.CHANNELS_5GHZ_COMMON:
            if ch in self.widgets[uuid]["quick_channels"]:
                self.widgets[uuid]["quick_channels"][ch].set_active(True)

    def on_preset_clear(self, widget, uuid):
        for ch, check in self.widgets[uuid]["quick_channels"].items():
            check.set_active(False)

    def get_selected_channels(self, uuid):
        """Get list of selected channels based on mode"""
        if self.widgets[uuid]["quick_radio"].get_active():
            channels = []
            for ch, check in self.widgets[uuid]["quick_channels"].items():
                if check.get_active():
                    channels.append(ch)
            # Sort channels numerically
            channels.sort(key=lambda x: int(''.join(filter(str.isdigit, x)) or 0))
            return channels
        else:
            text = self.widgets[uuid]["custom_entry"].get_text()
            if text:
                return [ch.strip() for ch in text.split(",") if ch.strip()]
            return []

    def on_apply(self, widget):
        client = self.client_thread.client

        for uuid in self.sources:
            widgets = self.widgets[uuid]

            # Check if we're in hop or lock mode
            if widgets["hop_frame"].get_sensitive():
                # Hop mode
                # Apply hop rate
                rate = int(widgets["hop_rate"].get_value())
                client.set_hop_rate(uuid, rate)

                # Apply shuffle setting
                shuffle = widgets["shuffle"].get_active()
                client.set_channel_shuffle(uuid, shuffle)

                # Apply channel list
                channels = self.get_selected_channels(uuid)
                if channels:
                    client.set_channel_list(uuid, channels)

                # Enable hopping
                client.enable_hopping(uuid)
            else:
                # Lock mode
                channel = widgets["lock_channel"].get_text().strip()
                if channel:
                    client.set_channel_lock(uuid, channel)

        self.gtkwin.destroy()

    def on_cancel(self, widget):
        self.gtkwin.destroy()

    def on_refresh(self, widget):
        self.init_box()
