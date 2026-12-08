# Mounted Filesystems

**Expose. Explore. Explain.**

Mounted Filesystems is a read-only mounted-filesystem inventory and capacity inspector built around `/proc/self/mountinfo`, with selected-mount capacity, filesystem limits, namespace context and reported mount relationships.

Current release: **0.0.12**

Repository: <https://github.com/linspectacles/mounted-filesystems>

<p align="center">
  <a href="https://github.com/linspectacles/linspectacles/blob/main/screenshots/applets/mounted-filesystems.png">
    <img
      src="https://raw.githubusercontent.com/linspectacles/linspectacles/main/screenshots/applets/mounted-filesystems.png"
      alt="Mounted Filesystems screenshot"
      width="900"
    >
  </a>
</p>

## Overview

Mounted Filesystems answers a focused question: **what is mounted in this process's mount namespace, what topology and access state is reported, and what capacity and filesystem limits are available for the selected mount?**

The applet reports information available from its documented Linux sources. Data that is unavailable, restricted, or not reported by those sources remains explicitly unavailable rather than being inferred.

## Highlights

- Primary mount inventory and topology from `/proc/self/mountinfo`.
- Capacity and filesystem limits from Python `os.statvfs()` for the selected mount.
- Mount namespace identity from `/proc/self/ns/mnt`.
- Conservative parent/child, same-source and same-major:minor relationships from mountinfo.
- Btrfs `subvol=` / `subvolid=` shown only when mountinfo explicitly reports them.
- Selected-mount capacity distinguishes free space from space available to an ordinary user, with block/fragment counts, inode/file counts and maximum filename length where reported.

## Data sources and acquisition

- `/proc/self/mountinfo` and `/proc/self/ns/mnt`.
- Python `os.statvfs(mount_point)`.
- Mount relationships derived from mountinfo; Btrfs subvolume values are reported only when explicitly present in mount options.

## Interface

Mounted Filesystems follows the LinSpectacles inventory + **Metadata Details** pattern where applicable: an acquired inventory remains separate from the details for the selected record, and search/filter controls operate on the data the applet has actually collected.

**Options** provides **Appearance**, **Sources**, **Export**, and **About**.

## Read-only and scope boundaries

Mounted Filesystems does not mount, unmount or remount filesystems, parse raw `/dev/*`, inspect block-device topology, walk file trees for ownership, or perform filesystem repair/scrub/balance/resize/defragment/trim operations. Unrecognised filesystem types remain in the mount inventory. Filesystem structural inspection and physical mapping are outside this applet’s scope.

## Useful keyboard shortcuts

| Command | Shortcut |
| --- | --- |
| Show / hide Metadata Details | `F3` |
| Toggle Horizontal / Vertical details | `Ctrl+L` |
| Refresh | `Shift+F5` |
| Options | `Ctrl+/` |

## Running from source

The supplied source is directly runnable on Linux. The Python-side requirements are:

- Python 3.
- PyQt6 for the graphical interface.

Create a local virtual environment if you do not already have the required Python packages in the environment you want to use:

The standalone launcher imports the `linspectacles_mounted_filesystems` package. If your extracted source folder has a different name (for example, `mounted-filesystems-main` after downloading from GitHub), rename it to `linspectacles_mounted_filesystems` first. Run the following commands from its parent directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install PyQt6
python3 linspectacles_mounted_filesystems/standalone.py
```

## LinSpectacles Hub

This applet can run independently, but it can also be installed and used inside **[LinSpectacles Hub](https://github.com/linspectacles/linspectacles-hub)**.

LinSpectacles Hub is the optional workbench for the LinSpectacles applet family. It provides shared applet discovery, navigation and management while each inspector remains independently runnable.

To install a portable or user applet through the Hub, open **Configuration... → Applets** and add the applet ZIP. Once discovered, the applet can be enabled and opened from the Hub navigation.

System-installed applets are discovered by the Hub from its system applet store and remain managed by the system package manager.

## Source layout and LinSpectacles integration

The applet source is contained in:

```text
linspectacles_mounted_filesystems/
├── __init__.py
├── applet.json
├── LICENSE
├── README.md
├── standalone.py
└── mounted_filesystems/
    ├── __init__.py
    ├── _support.py
    ├── applet.py
    ├── icon.png
    └── mountinfo.py
```

`applet.json` defines the applet's LinSpectacles identity and integration metadata. `standalone.py` provides direct standalone launching, while the applet entrypoint allows the same inspector to run inside LinSpectacles Hub.

## Configuration

The applet saves Metadata Details layout.

Persisted UI state does not grant the applet permission to modify the inspected Linux subsystem.

## License

GNU General Public License v3.0 or later. See [`LICENSE`](LICENSE).

## Links

- LinSpectacles organisation: <https://github.com/linspectacles/>
- LinSpectacles Hub: <https://github.com/linspectacles/linspectacles-hub>
- LinSpectacles Fedora COPR: <https://copr.fedorainfracloud.org/coprs/brunonlinespace/linspectacles/>
- Repository: <https://github.com/linspectacles/mounted-filesystems>
- Issues: <https://github.com/linspectacles/mounted-filesystems/issues>

<p align="center">
  <a href="https://github.com/linspectacles/mounted-filesystems">
    <img
      src="mounted_filesystems/icon.png"
      alt="Mounted Filesystems"
      width="256"
    >
  </a>
</p>
