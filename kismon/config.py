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

import json
import os


class Config:
    def __init__(self, config_file, logger):
        self.config_file = config_file
        self.logger = logger

        self.default_config = {
            "servers": [
                {
                    'uri': 'http://127.0.0.1:2501',
                    'username': '',
                    'password': '',
                    'connect': True
                },
            ],
            "window": {
                "maximized": False,
                "width": 800,
                "height": 600,
                "map_position": "hide",
                "log_list_max": 200,
                "signal_window_seconds": 120,
                "theme": "dark",  # light or dark
            },
            "map": {
                "source": "openstreetmap",
                "update_marker_positions": True,
                "last_position": "0/0",
                "last_zoom": 12,
                "custom_source_url": "http://localhost:8080/#Z/#X/#Y.png",
                "custom_source_min": 12,
                "custom_source_max": 17,
            },
            "networks": {
                "autosave": 5,
                "num_backups": 5,
            },
            "tracks": {
                "store": False,
            },
            "filter_networks": {
                "network_list": "current",
                "ssid_list": "current",
                "map": "current",
                "export": "all"
            },
            "filter_type": {
                "unknown": True,
                "client": False,
                "infrastructure": True,
                "ad-hoc": False,
            },
            "filter_crypt": {
                "none": True,
                "wep": True,
                "wpa": True,
                "wpa2": True,
                "other": True,
            },
            "filter_phy": {
                "wifi": True,
                "bluetooth": True,
                "rtl433": True,
                "adsb": True,
                "zwave": True,
                "meter": True,
                "802154": True,
            },
            "filter_regexpr": {
                "ssid": "",
                "bssid": "",
            },
            "network_list_columns": [
                "Name", "Type", "Encryption", "Last Seen", "Packets",
                "Signal", "Channel", "Manufacturer", "Clients", "Uptime", "QBSS Channel Usage"
            ],
            "network_type_colors": {
                "infrastructure": "#90EE90",  # Light green
                "ad-hoc": "#FFB6C1",          # Light pink
                "probe": "#87CEEB",           # Sky blue
                "data": "#DDA0DD",            # Plum
                "unknown": "#D3D3D3",         # Light gray
                "client": "#FFDAB9"           # Peach
            },
            "device_type_colors": {
                # WiFi types
                "wifi_ap": "#90EE90",           # Light green
                "wifi_adhoc": "#98FB98",        # Pale green
                "wifi_client": "#FFDAB9",       # Peach
                "wifi_bridged": "#87CEEB",      # Sky blue
                "wifi_wds": "#B0C4DE",          # Light steel blue
                "wpa_handshake": "#FFD700",     # Gold
                # Bluetooth types
                "bluetooth": "#DDA0DD",         # Plum
                "bluetooth_bredr": "#DA70D6",   # Orchid
                "bluetooth_ble": "#EE82EE",     # Violet
                # Other device types
                "rtl433": "#F0E68C",            # Khaki
                "zwave": "#20B2AA",             # Light sea green
                "rtladsb": "#87CEFA",           # Light sky blue
                "rtlamr": "#FFA07A",            # Light salmon
                "meter": "#FFE4B5",             # Moccasin
                "sensor": "#E6E6FA",            # Lavender
                "switch": "#F5DEB3",            # Wheat
                "802.15.4": "#98D8C8",          # Mint
                # Status-based
                "active": "#00FF7F",            # Spring green
                "unknown": "#D3D3D3"            # Light gray
            },
            "device_group_colors": {
                "wifi": "#90EE90",
                "bluetooth": "#DDA0DD",
                "rtlsdr": "#F0E68C",
                "other": "#20B2AA",
                "status": "#00FF7F"
            },
            "device_group_enabled": {
                "wifi": False,
                "bluetooth": False,
                "rtlsdr": False,
                "other": False,
                "status": False
            },
            "custom_oui_highlights": {
                # Custom OUI-based device highlighting
                # Each entry: "id": {"name": "Display Name", "ouis": ["XX:XX:XX"], "color": "#RRGGBB", "enabled": True}
                "body_cameras": {
                    "name": "Body Worn Cameras",
                    "ouis": ["00:40:8C", "AC:CC:8E", "B8:A4:4F", "E8:27:25"],  # Axis Communications
                    "color": "#FFB3B3",
                    "enabled": False
                },
                "motorola_police": {
                    "name": "Motorola Police Devices",
                    "ouis": ["00:14:9A", "00:19:2C", "00:1A:77", "00:1C:53"],  # Motorola Solutions
                    "color": "#FFCCCC",
                    "enabled": False
                }
            }
        }

    def read(self):
        self.config = self.default_config
        if not os.path.isfile(self.config_file):
            self.logger.info("config file %s not found, continuing with default settings" % self.config_file)
            return

        with open(self.config_file, 'r') as f:
            first_line = f.readline()
        if first_line.startswith('['):
            self.logger.info('skipping old ini config, using default')
            return
        elif first_line.startswith('{'):
            # new json config
            self.logger.info('loading json config')
            with open(self.config_file, 'r') as f:
                loaded_config = json.load(f)
            for key in self.config:
                if key not in loaded_config:
                    # doesn't exist before
                    continue
                if type(self.config[key]) != type(loaded_config[key]):
                    # type has changed
                    continue
                if type(self.config[key]) == dict:
                    self.config[key].update(loaded_config[key])
                elif type(self.config[key]) == list:
                    self.config[key] = loaded_config[key]
        else:
            self.logger.warning('unknown config format, using default')
            return

    def write(self):
        self.logger.info('writing json config')
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)


if __name__ == "__main__":
    from test import TestKismon

    TestKismon.test_config(True)
