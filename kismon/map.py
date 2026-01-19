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
from gi.repository import Gtk
from gi.repository import Gdk, GdkPixbuf
from gi.repository import OsmGpsMap
import cairo
import io

import os


class Map:
    def __init__(self, config, logger, user_agent=None):
        self.config = config
        self.logger = logger
        self.generator_is_running = False
        self.toggle_moving_button = None
        self.markers = {}
        self.networks_label_count = 0
        self.coordinates = {}
        self.tracks = {}
        self.user_agent = user_agent

        self.init_osm()

        # Platform-agnostic resource path discovery
        # Try system installation path (Linux/BSD)
        if os.path.isdir("/usr/share/kismon"):
            self.share_folder = "/usr/share/kismon/"
        else:
            # Use relative path from package location (works on all platforms)
            dir = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
            self.share_folder = os.path.join(dir, "files") + os.sep
        self.images = {
            "position": "%sposition.png" % self.share_folder
        }
        self.textures = {}
        self.create_dots()
        self.apply_config()

    def init_osm(self):
        # Get user's cache directory for map tiles
        if os.name == 'nt':  # Windows
            cache_base = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'Kismon', 'tiles')
        else:  # Linux/BSD/macOS
            cache_base = os.path.join(os.path.expanduser('~'), '.cache', 'kismon', 'tiles')

        os.makedirs(cache_base, exist_ok=True)
        self.logger.info(f"Map tile cache directory: {cache_base}")

        if self.config["source"] != "custom":
            self.osm = OsmGpsMap.Map(tile_cache_base=cache_base)
            self.set_source(self.config["source"])
        else:
            self.osm = OsmGpsMap.Map(repo_uri=self.config["custom_source_url"],
                                     min_zoom=self.config["custom_source_min"],
                                     max_zoom=self.config["custom_source_max"],
                                     tile_cache_base=cache_base)

        # Log actual cache location being used
        actual_cache = self.osm.get_property('tile-cache')
        self.logger.info(f"OsmGpsMap using tile cache: {actual_cache}")

        self.osd = OsmGpsMap.MapOsd(show_zoom=True, show_coordinates=False, show_scale=False, show_dpad=True,
                                    show_gps_in_dpad=True)
        self.osm.layer_add(self.osd)

        self.osm.connect('button-press-event', self.on_map_pressed)
        self.osm.set_keyboard_shortcut(OsmGpsMap.MapKey_t.UP, Gdk.keyval_from_name("Up"))
        self.osm.set_keyboard_shortcut(OsmGpsMap.MapKey_t.DOWN, Gdk.keyval_from_name("Down"))
        self.osm.set_keyboard_shortcut(OsmGpsMap.MapKey_t.LEFT, Gdk.keyval_from_name("Left"))
        self.osm.set_keyboard_shortcut(OsmGpsMap.MapKey_t.RIGHT, Gdk.keyval_from_name("Right"))
        self.osm.set_keyboard_shortcut(OsmGpsMap.MapKey_t.ZOOMIN, Gdk.keyval_from_name("Page_Up"))

        # Create zoom level indicator label
        self.zoom_label = Gtk.Label()
        self.zoom_label.set_markup("<b>Zoom: %d</b>" % self.osm.get_property("zoom"))
        self.zoom_label.set_margin_start(5)
        self.zoom_label.set_margin_end(5)
        self.zoom_label.set_margin_top(2)
        self.zoom_label.set_margin_bottom(2)

        # Connect to zoom change signal to update label
        self.osm.connect('notify::zoom', self.on_zoom_changed)
        self.osm.set_keyboard_shortcut(OsmGpsMap.MapKey_t.ZOOMOUT, Gdk.keyval_from_name("Page_Down"))
        self.osm.connect('changed', self.on_changed)

        try:
            self.osm.set_property('user-agent', self.user_agent)
        except TypeError:
            # osm-gps-map <= 1.1.0
            pass

        self.coordinates = {}
        for mac in list(self.markers.keys()):
            marker = self.markers[mac]
            del self.markers[mac]
            self.add_marker(marker.key, marker.color, marker.lat, marker.lon)

        # Create container for map and zoom label
        self.widget = Gtk.VBox()
        self.widget.pack_start(self.osm, True, True, 0)

        # Add zoom label at the bottom with a subtle background
        zoom_box = Gtk.EventBox()
        zoom_box.add(self.zoom_label)

        # Use CSS for background styling (GTK3 way)
        css_provider = Gtk.CssProvider()
        css_provider.load_from_data(b"""
            #zoom-indicator {
                background-color: rgba(220, 220, 220, 0.9);
                border-top: 1px solid rgba(128, 128, 128, 0.5);
            }
        """)
        zoom_box.set_name("zoom-indicator")
        zoom_box.get_style_context().add_provider(
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self.widget.pack_end(zoom_box, False, False, 0)

    def reinit_osm(self):
        # Create a new map widget with the config settings
        latitude = self.osm.get_property("latitude")
        longitude = self.osm.get_property("longitude")
        zoom = self.osm.get_property("zoom")

        # Store parent widget reference
        parent = self.widget.get_parent()

        # Remove old widget from parent if it has one
        if parent:
            parent.remove(self.widget)

        # Reinitialize the map
        self.init_osm()
        self.set_center_and_zoom(latitude, longitude, zoom)

        # Re-add to parent if there was one
        if parent:
            parent.add(self.widget)
            self.widget.show_all()

    def apply_config(self):
        pass

    def create_dot(self, name, color=None, size=16, number=None):
        if color is None:
            color = name
        drawable = cairo.ImageSurface(cairo.FORMAT_RGB24, size, size)
        ctx = cairo.Context(drawable)
        ctx.set_source_rgba(1, 1, 1, 1)
        ctx.set_antialias(True)
        ctx.rectangle(0, 0, size, size)
        ctx.fill()
        ctx.stroke()

        if color == "red":
            ctx.set_source_rgb(1, 0, 0)
        elif color == "orange":
            ctx.set_source_rgb(1, 0.5, 0)
        elif color == "yellow":
            ctx.set_source_rgb(1, 1, 0)
        elif color == "gray":
            num = 1 / 255 * 190
            ctx.set_source_rgb(num, num, num)
        elif color == "black":
            ctx.set_source_rgb(0, 0, 0)
        else:
            ctx.set_source_rgb(0, 1, 0)

        if name == "crosshair":
            ctx.set_line_width(2)
            ctx.arc(size / 2, size / 2, size / 4, 0, 3.14 * 2)
            ctx.move_to(3, size / 2)
            ctx.line_to(size - 3, size / 2)
            ctx.move_to(size / 2, 3)
            ctx.line_to(size / 2, size - 3)
        else:
            ctx.arc(size / 2, size / 2, size / 2 - 1, 0, 3.14 * 2)
            ctx.fill()

        if number is not None:
            # draw a black arc
            ctx.set_source_rgb(0, 0, 0)
            ctx.arc(size / 2, size / 2, size / 2 - 1, 0, 3.14 * 2)
            # draw the number in the center
            ctx.set_font_size(14)
            ctx.move_to(size / 3, size / 3 * 2)
            ctx.show_text(str(number))

        ctx.stroke()

        buffer = io.BytesIO()
        drawable.write_to_png(buffer)
        loader = GdkPixbuf.PixbufLoader.new_with_type('png')
        loader.write(buffer.getvalue())
        buffer.close()
        pixbuf = loader.get_pixbuf()
        loader.close()
        self.textures[name] = pixbuf.add_alpha(True, 255, 255, 255)

    def create_dots(self):
        self.create_dot("red")
        self.create_dot("orange")
        self.create_dot("yellow")
        self.create_dot("green")
        self.create_dot("crosshair", color='black', size=32)
        for number in range(1, 9):
            self.create_dot("server%s" % number, color='gray', number=number, size=24)

    def set_zoom(self, zoom):
        self.osm.set_zoom(zoom)
        self.save_zoom()

    def zoom_in(self, actor=None, event=None, view=None):
        self.osm.zoom_in()
        self.save_zoom()

    def zoom_out(self, actor=None, event=None, view=None):
        self.osm.zoom_out()
        self.save_zoom()

    def save_zoom(self):
        zoom = self.osm.get_property('zoom')
        self.config["last_zoom"] = zoom

    @staticmethod
    def is_position_invalid(lat, lon):
        if lat == 0.0 and lon == 0.0:
            return True
        return False

    def set_position(self, lat, lon, force=False):
        if self.is_position_invalid(lat, lon):
            return
        self.osm.gps_clear()
        self.osm.gps_add(lat, lon, heading=OsmGpsMap.MAP_INVALID)

        self.config["last_position"] = "%s/%s" % (lat, lon)

    def set_center_and_zoom(self, lat, lon, zoom):
        self.osm.set_center_and_zoom(lat, lon, zoom)
        self.start_moving()

    def set_last_from_config(self):
        lat, lon = self.config["last_position"].split("/")
        zoom = self.config["last_zoom"]
        self.set_center_and_zoom(float(lat), float(lon), zoom)

    def add_marker(self, key, color, lat, lon):
        """add a new marker to the marker_layer

        key: a unique key
        color: a color from self.colors
        lat: latitude
        lon: longitude
        """
        if self.is_position_invalid(lat, lon):
            return
        try:
            marker = self.markers[key]
            self.update_marker(marker, key, lat, lon)
            return
        except KeyError:
            pass

        self.add_image(lat, lon, key, color)
        self.markers[key] = Marker(key, lat, lon, color)

    def add_image(self, lat, lon, key, color):
        if not self.occupy_position(lat, lon, key):
            return

        image = self.osm.image_add(lat, lon, self.textures[color])
        self.coordinates[lat][lon]["image"] = image

    def add_track(self, lat, lon, key, color=None):
        if key not in self.tracks:
            track = OsmGpsMap.MapTrack()
            self.tracks[key] = track
            self.show_track(key)
        else:
            track = self.tracks[key]

        point = OsmGpsMap.MapPoint.new_degrees(lat, lon)
        track.add_point(point)
        if color is not None:
            self.set_track_color(key, color)

    def set_track_color(self, key, rgb):
        r, g, b = rgb
        track = self.tracks[key]
        color = Gdk.Color(r, g, b)
        try:
            track.set_property('color', color)
        except TypeError:
            """ osm-gps-map >= 1.1.0
            https://github.com/nzjrs/osm-gps-map/commit/0e91be935ecf6b737354bd58a9a99ba801e8f9a9
            """
            color = Gdk.RGBA(r / 65535, g / 65535, b / 65535, 1)
            track.set_property('color', color)

    def clear_position(self, lat, lon, key):
        self.coordinates[lat][lon]["markers"].remove(key)
        renew = False
        if len(self.coordinates[lat][lon]["markers"]) != 0:
            next = self.coordinates[lat][lon]["markers"][0]
            if self.markers[key].color != self.markers[next].color:
                renew = True
        else:
            next = None

        if next is None or renew is True:
            self.osm.image_remove(self.coordinates[lat][lon]["image"])
            del self.coordinates[lat][lon]["image"]

        if renew is True:
            next = self.coordinates[lat][lon]["markers"][0]
            self.add_image(lat, lon, next, self.markers[next].color)

    def update_marker(self, marker, key, lat, lon):
        if self.config["update_marker_positions"] is False:
            return
        old_lat = marker.lat
        old_lon = marker.lon
        if old_lat != lat or old_lon != lon:
            new = False
            try:
                if len(self.coordinates[lat][lon]["markers"]) > 0:
                    self.coordinates[lat][lon]["markers"].append(key)
                else:
                    new = True
            except KeyError:
                new = True

            if new:
                self.add_image(lat, lon, key, marker.color)

            marker.lat = lat
            marker.lon = lon
            self.clear_position(old_lat, old_lon, key)

    def occupy_position(self, lat, lon, key):
        try:
            if key in self.coordinates[lat][lon]["markers"]:
                return True
            self.coordinates[lat][lon]["markers"].append(key)
            if len(self.coordinates[lat][lon]["markers"]) == 1:
                return True
            else:
                return False
        except KeyError:
            if lat not in self.coordinates:
                self.coordinates[lat] = {lon: {"markers": [key, ]}}
                return True
            else:
                self.coordinates[lat][lon] = {"markers": [key, ]}
                return True

    def remove_marker(self, key):
        try:
            marker = self.markers[key]
        except KeyError:
            return

        self.clear_position(marker.lat, marker.lon, key)
        del self.markers[key]

    def remove_track(self, key):
        if key in self.tracks:
            self.hide_track(key)
            del self.tracks[key]

    def hide_track(self, key):
        if key not in self.tracks:
            return
        self.osm.track_remove(self.tracks[key])

    def show_track(self, key):
        if key not in self.tracks:
            return
        self.osm.track_add(self.tracks[key])

    def stop_moving(self):
        self.osm.set_property("auto-center", False)

    def start_moving(self):
        self.osm.set_property("auto-center", True)
        lat, lon = self.config["last_position"].split("/")
        if self.is_position_invalid(lat, lon):
            return
        self.set_position(float(lat), float(lon))

    def on_map_pressed(self, actor, event):
        if event is not None:
            self.osm.grab_focus()
            if 32 <= event.x < 48 and 32 <= event.y < 48:
                self.start_moving()

    def on_zoom_changed(self, widget, param):
        """Update zoom level label when map zoom changes"""
        zoom = self.osm.get_property("zoom")
        self.zoom_label.set_markup("<b>Zoom: %d</b>" % zoom)

    def locate_marker(self, key):
        if key not in self.markers:
            self.logger.debug("marker %s not found" % key)
            return

        marker = self.markers[key]
        self.osm.set_center(marker.lat, marker.lon)
        crosshair_key = "locate"
        if crosshair_key in self.markers:
            self.osm.image_remove(self.markers[crosshair_key].image)
            del self.markers[crosshair_key]
        self.markers[crosshair_key] = Marker(key, marker.lat, marker.lon, "crosshair")
        self.markers[crosshair_key].image = self.osm.image_add(marker.lat, marker.lon, self.textures["crosshair"])

    def change_source(self, id):
        self.osm.download_cancel_all()
        old_id = self.config["source"]
        self.config["source"] = id
        if self.widget.get_parent():
            self.widget.get_parent().remove(self.widget)
        if old_id == "custom" and id != "custom":
            self.reinit_osm()

        self.set_source(id)

    def set_source(self, id):
        self.logger.debug("set source %s" % id)
        if id == "opencyclemap":
            self.osm.set_property("map-source", OsmGpsMap.MapSource_t.OPENCYCLEMAP)
        elif id == "custom":
            self.reinit_osm()
        else:
            id = "openstreetmap"
            self.osm.set_property("map-source", OsmGpsMap.MapSource_t.OPENSTREETMAP)
            self.config["source"] = id

    def on_changed(self, osm):
        self.save_zoom()

    def download_region(self, lat1, lon1, lat2, lon2, zoom_start, zoom_end, progress_callback=None):
        """Download map tiles for a rectangular region, automatically chunking to stay under 10k tile limit

        lat1, lon1: coordinates of first corner (north, west)
        lat2, lon2: coordinates of second corner (south, east)
        zoom_start: minimum zoom level to download
        zoom_end: maximum zoom level to download
        progress_callback: optional function(message) to show progress
        """
        try:
            from gi.repository import OsmGpsMap
            import math

            # Ensure proper bounds (lat1 should be north, lat2 south)
            if lat1 < lat2:
                lat1, lat2 = lat2, lat1
            if lon1 > lon2:
                lon1, lon2 = lon2, lon1

            # Calculate total tiles needed across all zoom levels
            def tiles_in_region(lat_n, lon_w, lat_s, lon_e, zoom):
                """Calculate number of tiles in a region at a given zoom level"""
                # Convert lat/lon to tile coordinates
                def lat_to_tile_y(lat, zoom):
                    lat_rad = math.radians(lat)
                    n = 2.0 ** zoom
                    return int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)

                def lon_to_tile_x(lon, zoom):
                    n = 2.0 ** zoom
                    return int((lon + 180.0) / 360.0 * n)

                x1 = lon_to_tile_x(lon_w, zoom)
                x2 = lon_to_tile_x(lon_e, zoom)
                y1 = lat_to_tile_y(lat_n, zoom)
                y2 = lat_to_tile_y(lat_s, zoom)

                return (abs(x2 - x1) + 1) * (abs(y2 - y1) + 1)

            # Calculate total tiles across all zoom levels
            total_tiles = sum(tiles_in_region(lat1, lon1, lat2, lon2, z)
                            for z in range(zoom_start, zoom_end + 1))

            self.logger.info("Total tiles to download: %d across zoom levels %d-%d" %
                           (total_tiles, zoom_start, zoom_end))

            MAX_TILES = 9000  # Stay under 10k limit with some buffer

            if total_tiles <= MAX_TILES:
                # Can download in one go
                if progress_callback:
                    progress_callback("Downloading %d tiles (zoom %d-%d)..." %
                                    (total_tiles, zoom_start, zoom_end))

                pt1 = OsmGpsMap.MapPoint.new_degrees(lat1, lon1)
                pt2 = OsmGpsMap.MapPoint.new_degrees(lat2, lon2)

                self.logger.info("Calling download_maps for region: lat %.4f,%.4f lon %.4f,%.4f zoom %d-%d" %
                               (lat1, lat2, lon1, lon2, zoom_start, zoom_end))
                self.logger.info("Tile cache: %s" % self.osm.get_property('tile-cache'))

                self.osm.download_maps(pt1, pt2, zoom_start, zoom_end)
                self.logger.info("download_maps() call completed (downloads happen asynchronously)")
                return True
            else:
                # Need to chunk the download - split into latitude chunks
                lat_range = lat1 - lat2
                num_chunks = math.ceil(total_tiles / MAX_TILES)
                chunk_lat_size = lat_range / num_chunks

                self.logger.info("Splitting download into %d chunks" % num_chunks)

                for i in range(num_chunks):
                    chunk_lat_n = lat1 - (i * chunk_lat_size)
                    chunk_lat_s = lat1 - ((i + 1) * chunk_lat_size)

                    chunk_tiles = sum(tiles_in_region(chunk_lat_n, lon1, chunk_lat_s, lon2, z)
                                    for z in range(zoom_start, zoom_end + 1))

                    if progress_callback:
                        progress_callback("Downloading chunk %d/%d (%d tiles)..." %
                                        (i + 1, num_chunks, chunk_tiles))

                    self.logger.info("Chunk %d/%d: %d tiles (lat %.4f to %.4f)" %
                                   (i + 1, num_chunks, chunk_tiles, chunk_lat_n, chunk_lat_s))

                    pt1 = OsmGpsMap.MapPoint.new_degrees(chunk_lat_n, lon1)
                    pt2 = OsmGpsMap.MapPoint.new_degrees(chunk_lat_s, lon2)
                    self.osm.download_maps(pt1, pt2, zoom_start, zoom_end)

                return True

        except Exception as e:
            self.logger.error("Failed to download map tiles: %s" % e)
            import traceback
            self.logger.error(traceback.format_exc())
            return False


class Marker:
    def __init__(self, key, lat, lon, color):
        self.key = key
        self.lat = lat
        self.lon = lon
        self.color = color


if __name__ == "__main__":
    from test import TestKismon

    bla = TestKismon()
    bla.test_map()
    Gtk.main()
