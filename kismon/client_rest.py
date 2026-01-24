#!/usr/bin/env python3
"""
Copyright (c) 2018, Patrick Salecker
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

import threading
import time
import os
import requests

from kismon import utils

try:
    # since Kismet 2019-05-R1
    import kismet_rest as KismetRest
except ModuleNotFoundError:
    # up to Kismet 2019-04-R1
    import KismetRest

class RestClient:
    def __init__(self, logger):
        self.logger = logger
        self.debug = False
        self.uri = "http://127.0.0.1:2501"
        self.connector = None
        self.connected = False
        self.authenticated = False
        self.credentials = None
        self.timestamp = {
            'devices': 0,
            'messages': 0,
            'alerts': 0,
        }
        self.queue = {}
        self.empty_queue()
        self.error = []

    def empty_queue(self):
        self.queue = {
            'dot11': [],
            'status': None,
            'location': [],
            'messages': [],
            'datasources': {},
            'alerts': [],
        }

    def start(self):
        """Open connection to the server
        """
        self.logger.info("Client: start %s" % self.uri)

        if not self._simple_server_check():
            self.connected = False
            return False

        config_dir = utils.get_config_dir()
        # Ensure config directory exists for session cache
        if not os.path.exists(config_dir):
            try:
                os.makedirs(config_dir)
            except OSError:
                pass  # Directory may already exist or creation failed
        session_filename = "kismet-session-%s" % ''.join(e if e.isalnum() else '-' for e in self.uri)
        sessioncache_path = os.path.join(config_dir, session_filename)
        self.connector = KismetRest.KismetConnector(self.uri, sessioncache_path=sessioncache_path)
        self.authenticate()
        if not self.update_system_status():
            return False
        self.connected = True

    def stop(self):
        """Close connection to the server
        """
        self.logger.info("Client: stop %s" % self.uri)
        self.connected = False

    def _simple_server_check(self):
        error_str = '%s is not reachable or not a valid Kismet HTTP endpoint\nError: %s'
        try:
            response = requests.get("%s/system/timestamp.json" % (self.uri))
        except requests.exceptions.RequestException as e:
            if 'reason' in dir(e.args[0]):
                message = error_str % (self.uri, e.args[0].reason)
            else:
                message = error_str % (self.uri, e.args[0])
            self.logger.error(message)
            self.error.append(message)
            return False
        if response.status_code == 200:
            return True
        elif response.status_code == 401:
            return True
        else:
            self.logger.error(error_str % (self.uri, response.text))
            self.error.append(error_str % (self.uri, response.text))
            return False

    def _callback(self, device):
        # print(device['dot11.device']['dot11.device.last_beaconed_ssid'])
        self.queue['dot11'].append(device)

    def get_updated_devices(self, queue_list=None):
        fields = [
            'dot11.device',
            'kismet.device.base.channel',
            'kismet.device.base.crypt',
            'kismet.device.base.first_time',
            'kismet.device.base.key',
            'kismet.device.base.last_time',
            'kismet.device.base.location',
            'kismet.device.base.macaddr',
            'kismet.device.base.manuf',
            'kismet.device.base.phyname',
            'kismet.device.base.seenby',
            'kismet.device.base.signal/kismet.common.signal.last_signal',
            'kismet.device.base.signal/kismet.common.signal.min_signal',
            'kismet.device.base.signal/kismet.common.signal.max_signal',
            'kismet.device.base.signal/kismet.common.signal.type',
        ]
        if queue_list:
            self.queue = queue_list

        new_timestamp = time.time()
        time_diff = int(self.timestamp['devices'] - new_timestamp - 1)
        self.connector.smart_device_list(callback=self._callback, fields=fields, ts=time_diff)
        self.timestamp['devices'] = new_timestamp

    def loop(self):
        while self.connected is True:
            self.get_updated_devices()
            self.update_system_status()
            self.update_location()
            self.queue_new_messages()
            self.update_datasources()
            self.queue_alerts()
            for name in self.queue:
                print("'%s': " % name, self.queue[name])
            self.empty_queue()
            time.sleep(1)

    def update_system_status(self):
        try:
            status = self.connector.system_status()
        except Exception as e:
            self.connected = False
            self.logger.error("Client: failed to connect")
            self.logger.error(e)
            self.error.append("failed to connect: %s" % e)
            return False
        self.queue['status'] = status
        return True

    def update_location(self):
        if not self.authenticated:
            return False
        self.queue['location'].append(self.connector.location())

    def queue_new_messages(self):
        messages = self.connector.messages(ts_sec=self.timestamp['messages'])
        self.timestamp['messages'] = int(time.time())
        self.queue['messages'].extend(messages['kismet.messagebus.list'])

    def queue_alerts(self):
        """Fetch alerts from Kismet server"""
        try:
            alerts_connector = KismetRest.Alerts(host_uri=self.uri)
            if self.credentials:
                alerts_connector.set_login(self.credentials[0], self.credentials[1])
            for alert in alerts_connector.all(ts_sec=self.timestamp['alerts']):
                self.queue['alerts'].append(alert)
            self.timestamp['alerts'] = int(time.time())
        except Exception as e:
            self.logger.debug("Failed to fetch alerts: %s" % e)

    def update_datasources(self):
        self.queue['datasources'] = self.connector.datasources()

    def get_available_datasources(self):
        if not self.authenticated:
            if not self.authenticate():
                return False

        datasources = self.connector.datasource_list_interfaces()
        return datasources

    def add_datasource(self, interface):
        response = self.connector.add_datasource(interface)
        self.logger.debug(response)

    def authenticate(self):
        self.logger.info("authenticating...")
        if not self.credentials:
            self.logger.debug('no credentials')
            return False

        self.connector.set_login(self.credentials[0], self.credentials[1])
        response = self.connector.login()
        if response == False:
            self.authenticated = False
            self.logger.info("login failed")
            return False
        self.authenticated = True
        self.logger.info("authenticated")
        return True

    def set_channel(self, uuid, mode, value):
        self.logger.debug('set_channel %s %s %s' % (uuid, mode, value))
        if not self.connected:
            self.logger.debug('not connected')
            return False

        if not self.authenticated:
            if not self.authenticate():
                return False

        if mode == 'lock':
            self.connector.config_datasource_set_channel(uuid=uuid, channel=str(value))
        elif mode == 'hop':
            self.connector.config_datasource_set_hop_rate(uuid=uuid, rate=value)

    # ========== Datasource Management ==========

    def close_datasource(self, uuid):
        """Close a datasource - POST /datasource/by-uuid/{UUID}/close_source.cmd"""
        self.logger.debug('close_datasource %s' % uuid)
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/datasource/by-uuid/%s/close_source.cmd" % (self.uri, uuid),
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to close datasource: %s" % e)
            return False

    def open_datasource(self, uuid):
        """Re-open a datasource - POST /datasource/by-uuid/{UUID}/open_source.cmd"""
        self.logger.debug('open_datasource %s' % uuid)
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/datasource/by-uuid/%s/open_source.cmd" % (self.uri, uuid),
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to open datasource: %s" % e)
            return False

    def pause_datasource(self, uuid):
        """Pause a datasource - POST /datasource/by-uuid/{UUID}/pause_source.cmd"""
        self.logger.debug('pause_datasource %s' % uuid)
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/datasource/by-uuid/%s/pause_source.cmd" % (self.uri, uuid),
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to pause datasource: %s" % e)
            return False

    def resume_datasource(self, uuid):
        """Resume a datasource - POST /datasource/by-uuid/{UUID}/resume_source.cmd"""
        self.logger.debug('resume_datasource %s' % uuid)
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/datasource/by-uuid/%s/resume_source.cmd" % (self.uri, uuid),
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to resume datasource: %s" % e)
            return False

    # ========== Enhanced Channel Control ==========

    def set_channel_lock(self, uuid, channel):
        """Lock to a single channel - POST /datasource/by-uuid/{UUID}/set_channel.cmd
        Channel can be simple (e.g., "6") or with width (e.g., "6HT40")
        """
        self.logger.debug('set_channel_lock %s %s' % (uuid, channel))
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/datasource/by-uuid/%s/set_channel.cmd" % (self.uri, uuid),
                json={"channel": str(channel)},
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to set channel lock: %s" % e)
            return False

    def set_channel_list(self, uuid, channels):
        """Set channel hop list - POST /datasource/by-uuid/{UUID}/set_channel.cmd
        channels: list of channel strings, e.g., ["1", "6", "11"]
        """
        self.logger.debug('set_channel_list %s %s' % (uuid, channels))
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/datasource/by-uuid/%s/set_channel.cmd" % (self.uri, uuid),
                json={"channels": channels},
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to set channel list: %s" % e)
            return False

    def set_hop_rate(self, uuid, rate):
        """Set channel hop rate - POST /datasource/by-uuid/{UUID}/set_channel.cmd
        rate: channels per second
        """
        self.logger.debug('set_hop_rate %s %s' % (uuid, rate))
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/datasource/by-uuid/%s/set_channel.cmd" % (self.uri, uuid),
                json={"rate": rate},
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to set hop rate: %s" % e)
            return False

    def set_channel_shuffle(self, uuid, enable):
        """Enable/disable channel shuffle - POST /datasource/by-uuid/{UUID}/set_channel.cmd"""
        self.logger.debug('set_channel_shuffle %s %s' % (uuid, enable))
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/datasource/by-uuid/%s/set_channel.cmd" % (self.uri, uuid),
                json={"shuffle": 1 if enable else 0},
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to set channel shuffle: %s" % e)
            return False

    def enable_hopping(self, uuid):
        """Enable channel hopping - POST /datasource/by-uuid/{UUID}/set_hop.cmd"""
        self.logger.debug('enable_hopping %s' % uuid)
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/datasource/by-uuid/%s/set_hop.cmd" % (self.uri, uuid),
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to enable hopping: %s" % e)
            return False

    # ========== Alerts ==========

    def get_alert_definitions(self):
        """Get list of alert definitions"""
        self.logger.debug('get_alert_definitions')
        if not self.connected:
            return []
        try:
            response = requests.get(
                "%s/alerts/definitions.json" % self.uri,
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            if response.status_code == 200:
                return response.json()
            return []
        except Exception as e:
            self.logger.error("Failed to get alert definitions: %s" % e)
            return []

    def define_alert(self, name, description, throttle=10, burst=1):
        """Define a custom alert - POST /alerts/definitions/define_alert.cmd"""
        self.logger.debug('define_alert %s' % name)
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/alerts/definitions/define_alert.cmd" % self.uri,
                json={
                    "name": name,
                    "description": description,
                    "throttle": throttle,
                    "burst": burst
                },
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to define alert: %s" % e)
            return False

    def raise_alert(self, name, text):
        """Raise/trigger an alert - POST /alerts/raise_alert.cmd"""
        self.logger.debug('raise_alert %s' % name)
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/alerts/raise_alert.cmd" % self.uri,
                json={
                    "name": name,
                    "text": text
                },
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to raise alert: %s" % e)
            return False

    def add_device_alert(self, mac, alert_type="found"):
        """Add device to alert list - POST /devices/alerts/mac/{type}/add.cmd
        alert_type: "found" or "lost"
        """
        self.logger.debug('add_device_alert %s %s' % (mac, alert_type))
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/devices/alerts/mac/%s/add.cmd" % (self.uri, alert_type),
                json={"mac": mac},
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to add device alert: %s" % e)
            return False

    def remove_device_alert(self, mac, alert_type="found"):
        """Remove device from alert list - POST /devices/alerts/mac/{type}/remove.cmd
        alert_type: "found" or "lost"
        """
        self.logger.debug('remove_device_alert %s %s' % (mac, alert_type))
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/devices/alerts/mac/%s/remove.cmd" % (self.uri, alert_type),
                json={"mac": mac},
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to remove device alert: %s" % e)
            return False

    def get_device_alerts(self, alert_type="found"):
        """Get device alert list"""
        self.logger.debug('get_device_alerts %s' % alert_type)
        if not self.connected:
            return []
        try:
            response = requests.get(
                "%s/devices/alerts/mac/%s.json" % (self.uri, alert_type),
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            if response.status_code == 200:
                return response.json()
            return []
        except Exception as e:
            self.logger.error("Failed to get device alerts: %s" % e)
            return []

    # ========== Packet Filters ==========

    def get_filters(self):
        """Get current filter configuration"""
        self.logger.debug('get_filters')
        if not self.connected:
            return {}
        try:
            response = requests.get(
                "%s/filters/packet/phy.json" % self.uri,
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            if response.status_code == 200:
                return response.json()
            return {}
        except Exception as e:
            self.logger.error("Failed to get filters: %s" % e)
            return {}

    def set_filter_default(self, phy, default_block=False):
        """Set filter default for a PHY"""
        self.logger.debug('set_filter_default %s %s' % (phy, default_block))
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/filters/packet/phy/%s/set_default.cmd" % (self.uri, phy),
                json={"default": "reject" if default_block else "pass"},
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to set filter default: %s" % e)
            return False

    def add_mac_filter(self, phy, mac, block=True):
        """Add MAC to filter list"""
        self.logger.debug('add_mac_filter %s %s %s' % (phy, mac, block))
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            action = "reject" if block else "pass"
            response = requests.post(
                "%s/filters/packet/phy/%s/source/%s.cmd" % (self.uri, phy, action),
                json={"mac": mac},
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to add MAC filter: %s" % e)
            return False

    def remove_mac_filter(self, phy, mac):
        """Remove MAC from filter list"""
        self.logger.debug('remove_mac_filter %s %s' % (phy, mac))
        if not self.connected or not self.authenticated:
            if not self.authenticate():
                return False
        try:
            response = requests.post(
                "%s/filters/packet/phy/%s/source/remove.cmd" % (self.uri, phy),
                json={"mac": mac},
                auth=(self.credentials[0], self.credentials[1]) if self.credentials else None
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error("Failed to remove MAC filter: %s" % e)
            return False


class RestClientThread(threading.Thread):
    def __init__(self, logger, uri=None):
        threading.Thread.__init__(self)
        self.logger = logger
        self.debug = False
        self.client = RestClient(logger=logger)
        self.is_running = False
        if uri is not None:
            self.client.uri = uri

    def stop(self):
        self.is_running = None
        if self.client.connected is True:
            self.client.stop()

    def get_queue(self, name):
        try:
            return self.client.queue[name]
        except KeyError:
            self.logger.debug("queue %s absent" % name)
            return False

    def run(self):
        self.is_running = True
        self.client.error = []
        if self.client.start() is False:
            self.stop()
        while self.is_running is True and (self.client.connected is True):
            # try:
            self.client.get_updated_devices()
            self.client.update_system_status()
            self.client.update_location()
            self.client.queue_new_messages()
            self.client.update_datasources()
            self.client.queue_alerts()
            # print(self.client.queue)
            time.sleep(1)
        self.stop()


def get_crypt_list():
    """see packet_ieee80211.h from kismet-newcore
    """
    cryptsets = ["none", "unknown", "wep", "layer3 ", "wep40", "wep104",
                 "tkip", "wpa", "psk", "aes_ocb", "aes_ccm", "leap", "ttls",
                 "peap", "pptp", "fortress", "keyguard", "unknown_nonwep",
                 "wpa_migmode", "version_wpa", "version_wpa2"]

    return cryptsets


def encode_cryptset(crypts):
    cryptsets = get_crypt_list()
    bin_cryptset = []
    for crypt in cryptsets:
        if crypt in crypts:
            bit = "1"
        else:
            bit = "0"
        bin_cryptset.insert(0, bit)
    cryptset = int("".join(bin_cryptset[:-1]), 2)
    return cryptset


def decode_cryptset(cryptset, return_str=False):
    cryptsets = get_crypt_list()
    if cryptset == 0:
        if return_str is True:
            return cryptsets[cryptset]
        else:
            return [cryptsets[cryptset]]

    crypts = []
    pos = 1
    bin_cryptset = bin(cryptset)[2:][::-1]
    for bit in bin_cryptset:
        if bit == "1":
            try:
                crypts.append(cryptsets[pos])
            except IndexError:
                pass
        pos += 1

    if return_str is True:
        return ",".join(crypts).upper()
    else:
        return crypts


def decode_network_typeset(num):
    """see phy_80211.h from kismet
    """
    bits = "{0:b}".format(int(num + 1))
    type_bits = ['unknown', 'beakon_ap', 'adhoc', 'client', 'wds', 'turbocell', 'inferred_wireless', 'inferred_wired',
                 'probe_ap']

    flags = []
    position = len(bits) - 1
    for bit in bits:
        if bit == "1":
            flags.append(type_bits[position])
        position -= 1

    if 'beakon_ap' in flags or 'probe_ap' in flags:
        return 'infrastructure'
    elif 'client' in flags:
        return 'client'
    elif 'adhoc' in flags:
        return 'ad-hoc'
    elif 'unknown' in flags and len(flags) == 1:
        return 'unknown'
    else:
        print("fixme: unknown type")
        print(num, "vs.", bits)
        print(flags)
        return 'unknown'


if __name__ == "__main__":
    client = RestClient()
    client.debug = True
    client.start()
    try:
        client.loop()
    except KeyboardInterrupt:
        client.stop()
    print("end")
