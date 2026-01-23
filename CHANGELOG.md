# Changelog

All notable changes from the original Kismon fork (https://github.com/Kismon/kismon).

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
