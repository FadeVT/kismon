#!/usr/bin/env python3
"""
Reverse geocoding service using Nominatim (OpenStreetMap) API.
Provides address lookup from GPS coordinates with caching and rate limiting.
"""

import threading
import time
import json
import os
import requests

from gi.repository import GLib


class GeocodingService:
    """Reverse geocoding service with Nominatim API, caching, and rate limiting."""

    NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"
    USER_AGENT = "kismon/1.0.5 (https://github.com/Kismon/kismon)"
    RATE_LIMIT = 1.0  # Nominatim requires max 1 request per second
    CACHE_PRECISION = 4  # Decimal places for coordinate rounding (~11m accuracy)

    def __init__(self, cache_file, logger):
        self.cache_file = cache_file
        self.logger = logger
        self.cache = {}  # {cache_key: address_string}
        self.queue = []  # [(mac, lat, lon), ...]
        self.queue_lock = threading.Lock()
        self.last_request_time = 0
        self.is_running = False
        self.thread = None
        self.callbacks = []  # Functions to call when geocoding completes
        self.pending_macs = set()  # Track MACs already in queue

    def add_callback(self, callback):
        """Add a callback function to be called when geocoding completes.

        Callback signature: callback(mac, address)
        """
        self.callbacks.append(callback)

    def _get_cache_key(self, lat, lon):
        """Generate cache key from rounded coordinates."""
        return f"{round(lat, self.CACHE_PRECISION)},{round(lon, self.CACHE_PRECISION)}"

    def get_cached_address(self, lat, lon):
        """Get address from cache if available."""
        if lat == 0 and lon == 0:
            return None
        key = self._get_cache_key(lat, lon)
        return self.cache.get(key)

    def queue_geocode(self, mac, lat, lon):
        """Queue a geocoding request for a network.

        Returns True if queued, False if already cached or invalid coordinates.
        """
        # Skip invalid coordinates
        if lat == 0 and lon == 0:
            return False

        # Check cache first
        key = self._get_cache_key(lat, lon)
        if key in self.cache:
            # Already cached - notify immediately
            address = self.cache[key]
            for callback in self.callbacks:
                GLib.idle_add(callback, mac, address)
            return False

        # Add to queue if not already pending
        with self.queue_lock:
            if mac in self.pending_macs:
                return False
            self.pending_macs.add(mac)
            self.queue.append((mac, lat, lon))

        return True

    def load_cache(self):
        """Load cache from disk."""
        if not os.path.isfile(self.cache_file):
            return

        try:
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                self.cache = json.load(f)
            self.logger.info(f"Geocoding: Loaded {len(self.cache)} cached addresses")
        except (json.JSONDecodeError, IOError) as e:
            self.logger.warning(f"Geocoding: Failed to load cache: {e}")
            self.cache = {}

    def save_cache(self):
        """Save cache to disk atomically."""
        if not self.cache:
            return

        try:
            # Ensure directory exists
            cache_dir = os.path.dirname(self.cache_file)
            if cache_dir and not os.path.exists(cache_dir):
                os.makedirs(cache_dir)

            # Write atomically
            new_file = f"{self.cache_file}.new"
            with open(new_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f)
            os.replace(new_file, self.cache_file)
            self.logger.info(f"Geocoding: Saved {len(self.cache)} cached addresses")
        except IOError as e:
            self.logger.warning(f"Geocoding: Failed to save cache: {e}")

    def start(self):
        """Start the background geocoding thread."""
        if self.is_running:
            return

        self.is_running = True
        self.thread = threading.Thread(target=self._process_queue, daemon=True)
        self.thread.start()
        self.logger.info("Geocoding: Background thread started")

    def stop(self):
        """Stop the background geocoding thread."""
        self.is_running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2.0)
        self.logger.info("Geocoding: Background thread stopped")

    def _process_queue(self):
        """Background thread: process geocoding queue with rate limiting."""
        while self.is_running:
            # Get next item from queue
            item = None
            with self.queue_lock:
                if self.queue:
                    item = self.queue.pop(0)

            if item is None:
                time.sleep(0.1)
                continue

            mac, lat, lon = item

            # Check cache again (might have been filled by another request)
            key = self._get_cache_key(lat, lon)
            if key in self.cache:
                address = self.cache[key]
                with self.queue_lock:
                    self.pending_macs.discard(mac)
                for callback in self.callbacks:
                    GLib.idle_add(callback, mac, address)
                continue

            # Rate limiting
            self._wait_for_rate_limit()

            # Make API request
            address = self._reverse_geocode(lat, lon)

            if address:
                # Cache the result
                self.cache[key] = address

                # Notify callbacks
                for callback in self.callbacks:
                    GLib.idle_add(callback, mac, address)

            with self.queue_lock:
                self.pending_macs.discard(mac)

    def _wait_for_rate_limit(self):
        """Wait to respect Nominatim rate limit."""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.RATE_LIMIT:
            time.sleep(self.RATE_LIMIT - elapsed)
        self.last_request_time = time.time()

    def _reverse_geocode(self, lat, lon):
        """Make reverse geocoding API request to Nominatim."""
        try:
            params = {
                'lat': lat,
                'lon': lon,
                'format': 'json',
                'zoom': 18,
                'addressdetails': 1,
            }
            headers = {
                'User-Agent': self.USER_AGENT,
            }

            response = requests.get(
                self.NOMINATIM_URL,
                params=params,
                headers=headers,
                timeout=10
            )

            if response.status_code == 429:
                # Rate limited - back off
                self.logger.warning("Geocoding: Rate limited by Nominatim, backing off")
                time.sleep(5)
                return None

            response.raise_for_status()
            data = response.json()

            return self._format_address(data)

        except requests.exceptions.RequestException as e:
            self.logger.warning(f"Geocoding: API request failed: {e}")
            return None
        except (json.JSONDecodeError, KeyError) as e:
            self.logger.warning(f"Geocoding: Failed to parse response: {e}")
            return None

    def _format_address(self, data):
        """Format Nominatim response into a concise address string."""
        if 'error' in data:
            return None

        addr = data.get('address', {})
        parts = []

        # Try to get road/street name
        road = addr.get('road') or addr.get('pedestrian') or addr.get('path')
        if road:
            parts.append(road)

        # Try to get city/town/village
        city = (addr.get('city') or addr.get('town') or
                addr.get('village') or addr.get('suburb') or
                addr.get('municipality'))
        if city:
            parts.append(city)

        if parts:
            return ', '.join(parts)

        # Fallback to truncated display_name
        display = data.get('display_name', '')
        if len(display) > 50:
            return display[:47] + '...'
        return display if display else None
