from gi.repository import Gtk


class DatasourcesWindow:
    def __init__(self, client_thread, parent, sources=None):
        self.gtkwin = Gtk.Window()
        self.gtkwin.set_transient_for(parent)
        self.gtkwin.set_modal(True)
        self.gtkwin.set_position(Gtk.WindowPosition.CENTER)
        self.gtkwin.set_title("Manage Datasources")
        self.gtkwin.set_default_size(700, 500)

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
        active_datasources = {}
        try:
            active_datasources = self.client_thread.client.queue.get('datasources', {})
            if not active_datasources:
                active_datasources = self.client_thread.client.connector.datasources() or {}
        except Exception:
            pass

        if active_datasources:
            # Create table for active datasources
            active_table = Gtk.Grid()
            active_table.set_column_spacing(15)
            active_table.set_row_spacing(8)

            # Headers
            headers = ['Name', 'Interface', 'Type', 'Packets', 'Status', 'Actions']
            for col, title in enumerate(headers):
                label = Gtk.Label()
                label.set_markup('<b>%s</b>' % title)
                label.set_property("xalign", 0)
                active_table.attach(label, col, 0, 1, 1)

            row = 1
            for uuid, source in active_datasources.items():
                # Name
                name = source.get('kismet.datasource.name', source.get('name', 'Unknown'))
                name_label = Gtk.Label(label=name)
                name_label.set_property("xalign", 0)
                active_table.attach(name_label, 0, row, 1, 1)

                # Interface
                interface = source.get('kismet.datasource.interface', source.get('interface', ''))
                interface_label = Gtk.Label(label=interface)
                interface_label.set_property("xalign", 0)
                active_table.attach(interface_label, 1, row, 1, 1)

                # Type
                source_type = source.get('kismet.datasource.type_driver', {})
                if isinstance(source_type, dict):
                    source_type = source_type.get('kismet.datasource.driver.type', 'unknown')
                type_label = Gtk.Label(label=str(source_type)[:15])
                type_label.set_property("xalign", 0)
                active_table.attach(type_label, 2, row, 1, 1)

                # Packets
                packets = source.get('kismet.datasource.packets', source.get('packets', 0))
                packets_label = Gtk.Label(label=str(packets))
                packets_label.set_property("xalign", 0)
                active_table.attach(packets_label, 3, row, 1, 1)

                # Status
                paused = source.get('kismet.datasource.paused', False)
                running = source.get('kismet.datasource.running', True)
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
            scroll.set_min_content_height(150)
            active_vbox.pack_start(scroll, True, True, 0)
        else:
            no_active_label = Gtk.Label(label="No active datasources")
            no_active_label.set_property("xalign", 0)
            active_vbox.pack_start(no_active_label, False, False, 0)

        # === Available Interfaces Section ===
        available_frame = Gtk.Frame(label="Available Interfaces")
        main_vbox.pack_start(available_frame, True, True, 0)

        available_vbox = Gtk.VBox(spacing=5)
        available_vbox.set_margin_start(10)
        available_vbox.set_margin_end(10)
        available_vbox.set_margin_top(10)
        available_vbox.set_margin_bottom(10)
        available_frame.add(available_vbox)

        available_datasources = self.client_thread.client.get_available_datasources()
        if available_datasources:
            interfaces = [i['kismet.datasource.probed.interface'] for i in available_datasources]

            available_table = Gtk.Grid()
            available_table.set_column_spacing(15)
            available_table.set_row_spacing(8)

            # Headers
            headers = ['Interface', 'Hardware', 'Type', 'Status', 'Action']
            for col, title in enumerate(headers):
                label = Gtk.Label()
                label.set_markup('<b>%s</b>' % title)
                label.set_property("xalign", 0)
                available_table.attach(label, col, 0, 1, 1)

            row = 1
            for interface in available_datasources:
                name = interface['kismet.datasource.probed.interface']
                if name.endswith('mon') and name[:-3] in interfaces:
                    continue

                unsupported = False
                if interface['kismet.datasource.probed.in_use_uuid'] == '00000000-0000-0000-0000-000000000000':
                    in_use = False
                else:
                    in_use = True

                # Interface name
                interface_label = Gtk.Label(label=name)
                interface_label.set_property("xalign", 0)
                available_table.attach(interface_label, 0, row, 1, 1)

                # Hardware
                hardware = interface.get('kismet.datasource.probed.hardware', 'Unknown')
                hardware_label = Gtk.Label(label=hardware[:30])
                hardware_label.set_property("xalign", 0)
                available_table.attach(hardware_label, 1, row, 1, 1)

                # Type
                driver_type = interface.get('kismet.datasource.type_driver', {})
                if isinstance(driver_type, dict):
                    driver_type = driver_type.get('kismet.datasource.driver.type', 'unknown')
                type_label = Gtk.Label(label=str(driver_type))
                type_label.set_property("xalign", 0)
                available_table.attach(type_label, 2, row, 1, 1)

                # Status
                if in_use:
                    status_text = 'In Use'
                elif interface['kismet.datasource.type_driver']['kismet.datasource.driver.type'] != 'linuxwifi':
                    status_text = 'Unsupported'
                    unsupported = True
                else:
                    status_text = 'Available'

                status_label = Gtk.Label(label=status_text)
                status_label.set_property("xalign", 0)
                available_table.attach(status_label, 3, row, 1, 1)

                # Action
                if not in_use and not unsupported:
                    activate_button = Gtk.Button(label="Activate")
                    activate_button.connect("clicked", self.on_activate, interface)
                    available_table.attach(activate_button, 4, row, 1, 1)
                elif in_use:
                    # Re-open button for closed datasources
                    reopen_button = Gtk.Button(label="Re-open")
                    reopen_button.connect("clicked", self.on_reopen, interface['kismet.datasource.probed.in_use_uuid'])
                    available_table.attach(reopen_button, 4, row, 1, 1)

                row += 1

            scroll = Gtk.ScrolledWindow()
            scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
            scroll.add(available_table)
            scroll.set_min_content_height(150)
            available_vbox.pack_start(scroll, True, True, 0)
        else:
            no_available_label = Gtk.Label(label="No available interfaces found")
            no_available_label.set_property("xalign", 0)
            available_vbox.pack_start(no_available_label, False, False, 0)

        # Refresh button at bottom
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

    def on_activate(self, widget, interface):
        """Activate a new datasource"""
        self.client_thread.client.add_datasource(interface['kismet.datasource.probed.interface'])
        self.on_refresh()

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

    def on_reopen(self, widget, uuid):
        """Re-open a closed datasource"""
        self.client_thread.client.open_datasource(uuid)
        self.on_refresh()

    def on_destroy(self, window=None):
        self.gtkwin = None

    def on_refresh(self, widget=None):
        self.init_box()
