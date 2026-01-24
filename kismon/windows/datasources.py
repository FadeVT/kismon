from gi.repository import Gtk
from kismon.windows.channel import ChannelWindow


class DatasourcesWindow:
    def __init__(self, client_thread, parent, sources=None):
        self.gtkwin = Gtk.Window()
        self.gtkwin.set_transient_for(parent)
        self.gtkwin.set_modal(True)
        self.gtkwin.set_position(Gtk.WindowPosition.CENTER)
        self.gtkwin.set_title("Manage Datasources")
        self.gtkwin.set_default_size(800, 400)

        self.client_thread = client_thread
        self.sources = sources or {}
        self.parent = parent

        self.widget = None
        self.init_box()

    def init_box(self):
        main_vbox = Gtk.VBox(spacing=10)
        main_vbox.set_property('margin', 10)

        # === Active Datasources Section ===
        active_frame = Gtk.Frame(label="Active Datasources")
        main_vbox.pack_start(active_frame, True, True, 0)

        active_vbox = Gtk.VBox(spacing=5)
        active_vbox.set_margin_start(10)
        active_vbox.set_margin_end(10)
        active_vbox.set_margin_top(10)
        active_vbox.set_margin_bottom(10)
        active_frame.add(active_vbox)

        # Get active datasources from the client
        # Note: datasources is a LIST from Kismet, not a dict
        active_datasources = []
        self.datasources_by_uuid = {}  # Store for channel window access
        try:
            ds_queue = self.client_thread.client.queue.get('datasources', [])
            if isinstance(ds_queue, list) and ds_queue:
                active_datasources = ds_queue
            elif not active_datasources:
                ds_fetch = self.client_thread.client.connector.datasources()
                if isinstance(ds_fetch, list):
                    active_datasources = ds_fetch
        except Exception:
            pass

        if active_datasources:
            # Create table for active datasources
            active_table = Gtk.Grid()
            active_table.set_column_spacing(15)
            active_table.set_row_spacing(8)

            # Headers
            headers = ['Name', 'Channel', 'Mode', 'Packets', 'Status', 'Actions']
            for col, title in enumerate(headers):
                label = Gtk.Label()
                label.set_markup('<b>%s</b>' % title)
                label.set_property("xalign", 0)
                active_table.attach(label, col, 0, 1, 1)

            row = 1
            for source in active_datasources:
                uuid = source.get('kismet.datasource.uuid', '')

                # Store source data for channel window
                source_data = {
                    'name': source.get('kismet.datasource.name', 'Unknown'),
                    'type': source.get('kismet.datasource.hardware', 'Unknown'),
                    'packets': source.get('kismet.datasource.num_packets', 0),
                    'channel': source.get('kismet.datasource.channel', '-'),
                    'hop': source.get('kismet.datasource.hopping', 0),
                    'hop_rate': source.get('kismet.datasource.hop_rate', 5),
                    'hop_channels': source.get('kismet.datasource.hop_channels', []),
                    'running': source.get('kismet.datasource.running', True),
                    'uuid': uuid,
                }
                self.datasources_by_uuid[uuid] = source_data

                # Name
                name = source_data['name']
                name_label = Gtk.Label(label=name)
                name_label.set_property("xalign", 0)
                active_table.attach(name_label, 0, row, 1, 1)

                # Channel
                channel = source_data['channel']
                channel_label = Gtk.Label(label=str(channel))
                channel_label.set_property("xalign", 0)
                active_table.attach(channel_label, 1, row, 1, 1)

                # Mode (Hopping or Locked)
                if source_data['hop'] > 0:
                    mode_text = "Hopping (%d ch/s)" % source_data['hop_rate']
                else:
                    mode_text = "Locked"
                mode_label = Gtk.Label(label=mode_text)
                mode_label.set_property("xalign", 0)
                active_table.attach(mode_label, 2, row, 1, 1)

                # Packets
                packets = source_data['packets']
                packets_label = Gtk.Label(label=str(packets))
                packets_label.set_property("xalign", 0)
                active_table.attach(packets_label, 3, row, 1, 1)

                # Status
                paused = source.get('kismet.datasource.paused', False)
                running = source_data['running']
                if paused:
                    status_text = "Paused"
                elif running:
                    status_text = "Running"
                else:
                    status_text = "Stopped"
                status_label = Gtk.Label(label=status_text)
                status_label.set_property("xalign", 0)
                active_table.attach(status_label, 4, row, 1, 1)

                # Actions
                actions_box = Gtk.HBox(spacing=5)

                # Channels button (opens channel configuration for this datasource)
                channels_btn = Gtk.Button(label="Channels")
                channels_btn.connect("clicked", self.on_configure_channels, uuid)
                actions_box.pack_start(channels_btn, False, False, 0)

                # Pause/Resume button
                if paused:
                    pause_btn = Gtk.Button(label="Resume")
                    pause_btn.connect("clicked", self.on_resume, uuid)
                else:
                    pause_btn = Gtk.Button(label="Pause")
                    pause_btn.connect("clicked", self.on_pause, uuid)
                actions_box.pack_start(pause_btn, False, False, 0)

                # Close button
                close_btn = Gtk.Button(label="Close")
                close_btn.connect("clicked", self.on_close_datasource, uuid)
                actions_box.pack_start(close_btn, False, False, 0)

                active_table.attach(actions_box, 5, row, 1, 1)
                row += 1

            scroll = Gtk.ScrolledWindow()
            scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
            scroll.add(active_table)
            scroll.set_min_content_height(200)
            active_vbox.pack_start(scroll, True, True, 0)
        else:
            no_active_label = Gtk.Label(label="No active datasources")
            no_active_label.set_property("xalign", 0)
            active_vbox.pack_start(no_active_label, False, False, 0)

        # Button box at bottom
        button_box = Gtk.HBox(spacing=10)
        main_vbox.pack_start(button_box, False, False, 0)

        refresh_button = Gtk.Button(label="Refresh")
        refresh_button.connect("clicked", self.on_refresh)
        button_box.pack_end(refresh_button, False, False, 0)

        close_button = Gtk.Button(label="Close")
        close_button.connect("clicked", lambda w: self.gtkwin.destroy())
        button_box.pack_end(close_button, False, False, 0)

        if self.widget:
            self.gtkwin.remove(self.widget)

        self.gtkwin.add(main_vbox)
        self.gtkwin.show_all()
        self.widget = main_vbox

    def on_configure_channels(self, widget, uuid):
        """Open channel configuration for a specific datasource"""
        if uuid in self.datasources_by_uuid:
            # Create a sources dict with just this datasource
            single_source = {uuid: self.datasources_by_uuid[uuid]}
            ChannelWindow(
                sources=single_source,
                client_thread=self.client_thread,
                parent=self.gtkwin
            )

    def on_pause(self, widget, uuid):
        """Pause a datasource"""
        self.client_thread.client.pause_datasource(uuid)
        self.on_refresh()

    def on_resume(self, widget, uuid):
        """Resume a datasource"""
        self.client_thread.client.resume_datasource(uuid)
        self.on_refresh()

    def on_close_datasource(self, widget, uuid):
        """Close a datasource"""
        dialog = Gtk.MessageDialog(
            transient_for=self.gtkwin,
            flags=0,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.YES_NO,
            text="Close Datasource?"
        )
        dialog.format_secondary_text("Are you sure you want to close this datasource?")
        response = dialog.run()
        dialog.destroy()

        if response == Gtk.ResponseType.YES:
            self.client_thread.client.close_datasource(uuid)
            self.on_refresh()

    def on_destroy(self, window=None):
        self.gtkwin = None

    def on_refresh(self, widget=None):
        self.init_box()
