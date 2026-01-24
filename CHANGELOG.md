# Changelog

All notable changes from the original Kismon fork (https://github.com/Kismon/kismon).

## [1.0.5] - 2026-01-24

### Added

#### Device Details Dialog
- New detailed device information dialog (double-click any device in Devices tab)
  - Two-column layout displaying: MAC, SSID, Type, Manufacturer, Encryption, Channel, Signal, First/Last Seen, Packets, Location, Uptime, and more
  - **Probed SSIDs section**: Shows all networks a client device has probed for, with first/last seen timestamps
  - **Associated Devices section**: Combined view of connected clients and other devices sharing the same SSID
  - Sortable columns with proper fixed widths and horizontal padding
  - Selectable text for easy copying of MAC addresses and other values

#### SSID Details Dialog
- New SSID information dialog (double-click any SSID in SSIDs tab)
  - Two-column layout for SSID information
  - **Advertising APs section**: Lists all access points broadcasting this SSID
  - **Probing Devices section**: Lists all devices probing for this SSID
  - Sortable columns with proper fixed widths and horizontal padding

#### Kismet API Enhancements
- Probing device detection via `dot11.device.probed_ssid_map` extraction
- Associated clients extraction from `dot11.device.associated_client_map`

### Changed

#### Windows Installer Improvements
- Installer filename now includes version number (e.g., `Install-Kismon-1.0.5.exe`)
- Portable ZIP filename includes version (e.g., `Kismon-1.0.5-Portable.zip`)
- Dynamic version management from single source (`kismon/utils.py`)

### Fixed

- **Default Devices Tab Columns**: Fresh installs and config migrations now properly default to Kismet WebUI-style columns (Name, Type, Encryption, Last Seen, Packets, Signal, Channel, Manufacturer, Clients, Uptime, QBSS Channel Usage)
- Improved column migration logic to detect outdated configs missing key columns

---

## [1.0.3-fork] - 2026-01-23

### Added

#### Windows Support
- Native Windows installer using Inno Setup
- Portable ZIP distribution
- PyInstaller build system with MSYS2
- Build scripts and documentation for Windows compilation

#### New Widgets
- **Channel Coverage Tab**: Real-time visualization of which adapters are scanning which channels
  - Color-coded channel boxes (2.4 GHz and 5 GHz bands)
  - Support for up to 40 simultaneous adapters with distinct colors
  - Active datasources table with name, type, mode, channels, hop rate, packets
  - 500ms update interval

- **Enhanced Status Bar**: Replaces simple statusbar with rich information display
  - Clickable server indicators (connect/disconnect on click)
  - Server connection status with colored indicators (green/yellow/red/gray)
  - GPS status display (Fix/No Fix/No GPS)
  - Active datasource count
  - Alert bell indicator with notification list

#### Network List Enhancements
- PHY column showing device type (Wi-Fi, Bluetooth, RTL433, etc.)
- Network type color customization
- Error handling for config/code version mismatches (gracefully skips unknown columns)

#### Filtering System
- PHY-based filtering (Wi-Fi, Bluetooth, RTL433, ADSB, Z-Wave, Meter, 802.15.4)
- Custom OUI-based device highlighting with configurable colors
- Pre-configured OUI groups for body cameras and Motorola police devices (disabled by default)

#### Datasource Management
- Enhanced datasources window with:
  - Available interfaces list with activation
  - Active datasources table with status and controls
  - Pause/Resume/Close buttons for each datasource
  - Channel configuration access

- Enhanced channel configuration window with:
  - Channel hopping mode with rate control (channels/second)
  - Shuffle option for randomized hop order
  - Quick-select checkboxes for common channels (1, 6, 11 for 2.4 GHz; common 5 GHz channels)
  - Custom channel entry for advanced configurations (supports HT40, W80 notation)
  - Lock mode for single-channel monitoring
  - Preset buttons (All 2.4 GHz, All 5 GHz, Clear All)

#### REST API Enhancements
- Datasource control methods:
  - `pause_datasource(uuid)` - Pause a datasource
  - `resume_datasource(uuid)` - Resume a paused datasource
  - `close_datasource(uuid)` - Close/deactivate a datasource
  - `open_datasource(uuid)` - Open/activate a datasource

- Channel configuration methods:
  - `set_hop_rate(uuid, rate)` - Set channel hop rate
  - `set_channel_shuffle(uuid, enable)` - Enable/disable channel shuffle
  - `set_channel_list(uuid, channels)` - Set list of channels to hop
  - `set_channel_lock(uuid, channel)` - Lock to a specific channel
  - `enable_hopping(uuid)` - Enable channel hopping mode

- Alert management methods:
  - `define_alert(name, description, throttle, burst)` - Define custom alerts
  - `raise_alert(name, text)` - Trigger an alert
  - `get_alerts()` - Get recent alerts

- Filter management methods:
  - `set_filter_defaults(phy, default_block)` - Set filter defaults per PHY
  - `add_mac_filter(phy, mac, block)` - Add MAC to filter list
  - `remove_mac_filter(phy, mac)` - Remove MAC from filter list

- Added `hop_channels` field to datasource data for channel coverage display

#### UI/UX Improvements
- Light/Dark theme toggle in settings
- Resizable windows throughout the application
- Map zoom level indicator
- Automatic chunked tile downloads for map
- Clickable statusbar elements for quick access to settings

#### Configuration Options
- `filter_phy`: Per-PHY type filtering toggles
- `network_type_colors`: Customizable colors for network types
- `device_type_colors`: Customizable colors for device types
- `device_group_colors`: Customizable colors for device groups
- `device_group_enabled`: Toggle device group coloring
- `custom_oui_highlights`: User-defined OUI-based highlighting rules

### Changed

- Renamed "Adapters" tab to "Datasources" for consistency with Kismet terminology
- Simplified dependencies - removed requirement for external kismet Python module
- Updated README with current features and correct repository links
- Modernized menu structure with uniform dropdown widths

### Fixed

- **Windows network save crash**: Changed `os.rename()` to `os.replace()` for cross-platform compatibility
- **Double temp file issue**: Fixed `save_networks()` creating unnecessary `.new.new` files
- **Column mismatch errors**: Added graceful handling when config contains columns not in current code version
- **Map download**: Fixed tile download progress and chunked download support

### Documentation

- Complete README rewrite with:
  - Windows-first Quick Start guide
  - Updated feature list
  - Simplified dependencies section
  - Proper attribution (original author + contributors)
- Build documentation for Windows (BUILD_INSTALLER.md)
- Quick start guide (QUICK_START.md)
- Installer documentation (INSTALLER_README.md)

---

## Original Kismon History

For changes prior to this fork, see the original repository:
https://github.com/Kismon/kismon
