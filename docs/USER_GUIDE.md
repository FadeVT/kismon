# Kismon User Guide

Complete documentation for all Kismon settings, features, and configuration options.

---

## Table of Contents

1. [Getting Started](#getting-started)
2. [Main Interface](#main-interface)
3. [Server Connections](#server-connections)
4. [Network List](#network-list)
5. [Channel Coverage](#channel-coverage)
6. [Map](#map)
7. [Filtering](#filtering)
8. [Datasource Management](#datasource-management)
9. [Settings Reference](#settings-reference)
10. [Configuration File](#configuration-file)
11. [Keyboard Shortcuts](#keyboard-shortcuts)

---

## Getting Started

### First Launch

When you first launch Kismon, it will:
1. Create a configuration directory at `%LOCALAPPDATA%\Kismon` (Windows) or `~/.kismon` (Linux/macOS)
2. Initialize with default settings
3. Attempt to connect to the default Kismet server at `http://127.0.0.1:2501`

### Connecting to Kismet

1. Ensure Kismet is running on your server
2. In Kismon, go to **Settings > Connections**
3. Configure the server URI (e.g., `http://192.168.1.100:2501`)
4. Enter username and password if required
5. Check "Connect on startup" if desired
6. Click the server indicator in the status bar to connect

---

## Main Interface

### Layout

The main window is divided into sections:

```
┌─────────────────────────────────────────────┐
│ Menu Bar                                     │
├─────────────────────────────────────────────┤
│ Status Bar (Servers | GPS | Sources | Alerts)│
├─────────────────────────────────────────────┤
│                                             │
│           Network List                       │
│                                             │
├─────────────────────────────────────────────┤
│  Log  │ Channel Coverage │ Map │            │
│       │                  │     │            │
│           Notebook Tabs                      │
└─────────────────────────────────────────────┘
```

### Status Bar

Located at the top, showing:

| Element | Description |
|---------|-------------|
| **Servers** | Click to open connection settings. Shows indicators for each configured server. |
| **S1, S2...** | Server indicators. Green = connected, Yellow = connecting, Red = error, Gray = disconnected. Click to toggle connection. |
| **GPS** | GPS status. Green "Fix" = GPS lock, Yellow "No Fix" = GPS but no lock, Red "No GPS" = no GPS available. |
| **Sources** | Number of active datasources. Click to open datasource management. |
| **Bell Icon** | Alert indicator. Red when alerts are present. Click to view alert list. |

### Menu Bar

| Menu | Options |
|------|---------|
| **File** | Import Networks, Export Networks (JSON, NetXML, KMZ), Quit |
| **Settings** | General, Map, Networks Window, Connections, Kismet |
| **Tools** | Download Map Tiles |
| **Help** | About |

---

## Server Connections

### Accessing Connection Settings

- **Menu**: Settings > Connections
- **Status Bar**: Click "Servers:" label
- **Shortcut**: Click any server indicator

### Server Configuration

| Setting | Description | Default |
|---------|-------------|---------|
| **URI** | Kismet server address | `http://127.0.0.1:2501` |
| **Username** | Kismet authentication username | (empty) |
| **Password** | Kismet authentication password | (empty) |
| **Connect** | Auto-connect on startup | `true` |

### Adding Multiple Servers

Kismon supports connecting to multiple Kismet servers simultaneously:

1. Go to Settings > Connections
2. Click "Add Server"
3. Configure the new server's URI and credentials
4. Each server appears as a separate indicator (S1, S2, etc.)

### Connection Status

| Color | Meaning |
|-------|---------|
| Green | Connected and receiving data |
| Yellow | Connecting or reconnecting |
| Red | Connection error |
| Gray | Disconnected |

---

## Network List

### Columns

The network list displays discovered devices. Available columns:

| Column | Description |
|--------|-------------|
| **SSID** | Network name (for Wi-Fi) or device identifier |
| **BSSID/MAC** | MAC address of the device |
| **Encryption** | Encryption type (None, WEP, WPA, WPA2, etc.) |
| **Channel** | Current channel |
| **Signal** | Last signal strength (dBm) |
| **Min Signal** | Minimum observed signal |
| **Max Signal** | Maximum observed signal |
| **First Seen** | Timestamp of first detection |
| **Last Seen** | Timestamp of most recent detection |
| **Type** | Network type (Infrastructure, Ad-hoc, Client, etc.) |
| **PHY** | Physical layer type (Wi-Fi, Bluetooth, RTL433, etc.) |
| **Manufacturer** | Device manufacturer (from OUI lookup) |
| **GPS** | GPS coordinates (if available) |
| **Comment** | User-added notes |

### Customizing Columns

1. Go to **Settings > Networks Window**
2. In the "Columns" section, check/uncheck columns to show/hide
3. Drag columns in the list to reorder them
4. Click "Apply" to save changes

### Network Actions

Right-click a network for options:
- **Locate on Map**: Center map on network location
- **Signal Graph**: Open real-time signal strength graph
- **Copy MAC**: Copy MAC address to clipboard
- **Add Comment**: Add notes to the network

---

## Channel Coverage

### Overview

The Channel Coverage tab shows which datasources are scanning which channels in real-time.

### Display

```
Channel Coverage
┌─────────────────────────────────────────────┐
│ 2.4 GHz                                     │
│ [1] [2] [3] [4] [5] [6] [7] [8] [9] [10]... │
├─────────────────────────────────────────────┤
│ 5 GHz                                       │
│ [36] [40] [44] [48] [52] [56] [60] [64]...  │
├─────────────────────────────────────────────┤
│ Active Datasources                          │
│ Color | Name | Type | Mode | Channels | ... │
└─────────────────────────────────────────────┘
```

### Color Coding

- Each datasource is assigned a unique color
- Active channels are highlighted with the datasource's color
- Gray channels indicate no coverage
- Supports up to 40 simultaneous adapters

### Datasource Table Columns

| Column | Description |
|--------|-------------|
| **Color** | Datasource's assigned color |
| **Name** | Interface name (e.g., wlan0) |
| **Type** | Datasource type |
| **Mode** | "Hopping" or "Locked" |
| **Channel(s)** | Current channel or hop list |
| **Rate** | Hop rate (channels/second) |
| **Packets** | Packets captured |
| **Server** | Which server (S1, S2, etc.) |

---

## Map

### Map Sources

| Source | Description |
|--------|-------------|
| **OpenStreetMap** | Default, free map tiles |
| **Custom** | User-defined tile server |

### Map Settings

Access via **Settings > Map**:

| Setting | Description | Default |
|---------|-------------|---------|
| **Source** | Map tile provider | `openstreetmap` |
| **Custom Source URL** | URL template for custom tiles | `http://localhost:8080/#Z/#X/#Y.png` |
| **Custom Min Zoom** | Minimum zoom for custom source | `12` |
| **Custom Max Zoom** | Maximum zoom for custom source | `17` |
| **Update Marker Positions** | Move markers as GPS updates | `true` |

### Map Display Options

Access via **Settings > General**:

| Setting | Description | Options |
|---------|-------------|---------|
| **Map Position** | Where to show the map | Hide, Tab, Window |

### Map Controls

| Action | Method |
|--------|--------|
| Pan | Click and drag |
| Zoom In | Scroll up, or Ctrl+I |
| Zoom Out | Scroll down, or Ctrl+O |
| Locate Network | Right-click network > Locate on Map |

### Downloading Map Tiles

For offline use:
1. Go to **Tools > Download Map Tiles**
2. Select the region and zoom levels
3. Click "Download"
4. Tiles are cached locally

---

## Filtering

### Filter Types

Kismon offers multiple filtering mechanisms:

### 1. Network Source Filter

Controls which networks are displayed based on their source.

| Option | Description |
|--------|-------------|
| **Current** | Only networks from current session |
| **All** | All networks (including imported) |

Applied separately for:
- Network List
- Map
- Export

### 2. Network Type Filter

Filter by network classification:

| Type | Description | Default |
|------|-------------|---------|
| **Infrastructure** | Standard access points | Enabled |
| **Ad-hoc** | Peer-to-peer networks | Disabled |
| **Client** | Client devices | Disabled |
| **Unknown** | Unclassified devices | Enabled |

### 3. Encryption Filter

Filter by encryption type:

| Type | Default |
|------|---------|
| **None** | Enabled |
| **WEP** | Enabled |
| **WPA** | Enabled |
| **WPA2** | Enabled |
| **Other** | Enabled |

### 4. PHY Filter

Filter by physical layer type:

| PHY Type | Description | Default |
|----------|-------------|---------|
| **Wi-Fi** | 802.11 wireless | Enabled |
| **Bluetooth** | Bluetooth devices | Enabled |
| **RTL433** | RTL-SDR 433MHz devices | Enabled |
| **ADSB** | Aircraft transponders | Enabled |
| **Z-Wave** | Z-Wave home automation | Enabled |
| **Meter** | Smart meters | Enabled |
| **802.15.4** | Zigbee and similar | Enabled |

### 5. Regex Filters

Filter by pattern matching:

| Field | Description |
|-------|-------------|
| **SSID** | Regular expression for network names |
| **BSSID** | Regular expression for MAC addresses |

**Examples:**
- `^MyNetwork` - Networks starting with "MyNetwork"
- `.*Guest.*` - Networks containing "Guest"
- `^([0-9A-F]{2}:){5}[0-9A-F]{2}$` - Valid MAC format

### Accessing Filters

1. Go to **Settings > Networks Window**
2. Navigate to the "Filters" tab
3. Configure desired filters
4. Click "Apply"

---

## Datasource Management

### Accessing Datasource Settings

- **Menu**: Settings > Connections > Datasources tab
- **Status Bar**: Click "Sources:" label

### Available vs Active Datasources

| Section | Description |
|---------|-------------|
| **Available Interfaces** | Interfaces detected by Kismet that can be activated |
| **Active Datasources** | Currently running datasources |

### Datasource Actions

| Action | Description |
|--------|-------------|
| **Activate** | Start capturing on an interface |
| **Pause** | Temporarily stop capturing (keeps interface open) |
| **Resume** | Resume a paused datasource |
| **Close** | Stop and release the interface |
| **Configure Channels** | Open channel configuration |

### Channel Configuration

Access by clicking "Configure Channels" for a datasource.

#### Hopping Mode

Continuously cycles through multiple channels.

| Setting | Description | Default |
|---------|-------------|---------|
| **Hop Rate** | Channels per second | 5 |
| **Shuffle** | Randomize hop order | Disabled |
| **Channel Selection** | Quick Select or Custom | Quick Select |

**Quick Select Channels:**
- 2.4 GHz: Checkboxes for channels 1-11
- 5 GHz: Checkboxes for common channels (36, 40, 44, 48, 149, 153, 157, 161, 165)

**Custom Channels:**
- Enter comma-separated list
- Supports width notation: `6`, `6HT40`, `36W80`

#### Lock Mode

Monitor a single channel continuously.

| Setting | Description |
|---------|-------------|
| **Channel** | Channel to lock to (e.g., `6`, `36HT40`) |

---

## Settings Reference

### General Settings

**Menu**: Settings > General

| Setting | Description | Default |
|---------|-------------|---------|
| **Theme** | Light or Dark mode | Dark |
| **Map Position** | Hide, Tab (in notebook), or Window | Hide |
| **Log List Max** | Maximum log entries to display | 200 |
| **Signal Window Seconds** | Duration for signal graphs | 120 |

### Network Settings

**Menu**: Settings > Networks Window

| Setting | Description | Default |
|---------|-------------|---------|
| **Autosave Interval** | Minutes between auto-saves (0 = disabled) | 5 |
| **Number of Backups** | Backup files to keep | 5 |

### Color Customization

**Menu**: Settings > Networks Window > Colors tab

#### Network Type Colors

| Type | Default Color |
|------|---------------|
| Infrastructure | Light Green (#90EE90) |
| Ad-hoc | Light Pink (#FFB6C1) |
| Probe | Sky Blue (#87CEEB) |
| Data | Plum (#DDA0DD) |
| Unknown | Light Gray (#D3D3D3) |
| Client | Peach (#FFDAB9) |

#### Custom OUI Highlights

Create rules to highlight devices by manufacturer (OUI):

| Field | Description |
|-------|-------------|
| **Name** | Display name for the rule |
| **OUIs** | List of OUI prefixes (e.g., "00:40:8C") |
| **Color** | Highlight color |
| **Enabled** | Toggle the rule on/off |

**Pre-configured Groups (disabled by default):**
- Body Worn Cameras
- Motorola Police Devices

---

## Configuration File

### Location

| Platform | Path |
|----------|------|
| Windows | `%LOCALAPPDATA%\Kismon\kismon.conf` |
| Linux | `~/.kismon/kismon.conf` |
| macOS | `~/.kismon/kismon.conf` |

### Format

The configuration file is JSON format. Example structure:

```json
{
  "servers": [
    {
      "uri": "http://127.0.0.1:2501",
      "username": "",
      "password": "",
      "connect": true
    }
  ],
  "window": {
    "maximized": false,
    "width": 800,
    "height": 600,
    "map_position": "hide",
    "log_list_max": 200,
    "signal_window_seconds": 120,
    "theme": "dark"
  },
  "filter_type": {
    "unknown": true,
    "client": false,
    "infrastructure": true,
    "ad-hoc": false
  },
  "filter_phy": {
    "wifi": true,
    "bluetooth": true,
    "rtl433": true,
    "adsb": true,
    "zwave": true,
    "meter": true,
    "802154": true
  }
}
```

### Manual Editing

You can edit the configuration file directly:
1. Close Kismon
2. Edit `kismon.conf` with a text editor
3. Save and restart Kismon

**Warning**: Invalid JSON will cause Kismon to reset to defaults.

---

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| **F11** | Toggle fullscreen |
| **Ctrl+I** | Zoom in (map) |
| **Ctrl+O** | Zoom out (map) |
| **Ctrl+Q** | Quit |

---

## Troubleshooting

### Common Issues

#### "Connection refused" error
- Verify Kismet is running
- Check the server URI is correct
- Ensure firewall allows connection on port 2501

#### No networks appearing
- Verify datasources are active in Kismet
- Check filters aren't hiding all networks
- Ensure PHY filters include the device types you want

#### Map not loading
- Check internet connection (for online tiles)
- Try downloading tiles for offline use
- Verify custom tile server URL if using custom source

#### Configuration reset on startup
- Check for JSON syntax errors in kismon.conf
- Ensure the config directory is writable

### Log File

Check the Log tab for detailed error messages and connection status.

---

## Getting Help

- **GitHub Issues**: https://github.com/FadeVT/kismon/issues
- **Kismet Documentation**: https://www.kismetwireless.net/docs/

---

*Last updated: January 2026*
