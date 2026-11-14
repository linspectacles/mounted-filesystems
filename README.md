# Mounted Filesystems

**Expose. Explore. Explain.**

Mounted Filesystems is a read-only mounted-filesystem inventory and capacity inspector built around `/proc/self/mountinfo`, with lazy selected-filesystem structural details for supported filesystems.

Current release: **0.0.12**

Repository: <https://github.com/linspectacles/mounted-filesystems>

<p align="center">
  <a href="https://github.com/brunonlinespace/brunonlinespace/blob/main/linspectacles/mounted-filesystems.png">
    <img
      src="https://raw.githubusercontent.com/brunonlinespace/brunonlinespace/main/linspectacles/mounted-filesystems.png"
      alt="Mounted Filesystems screenshot"
      width="900"
    >
  </a>
</p>

## What Mounted Filesystems is

Mounted Filesystems answers a focused question: **what is mounted in this process's mount namespace, what topology and access state is reported, and what deeper filesystem structure is available for the selected mount?**

The applet reports information available from its documented Linux sources. Data that is unavailable, restricted, or not reported by those sources remains explicitly unavailable rather than being inferred.

## Highlights

- Primary mount inventory and topology from `/proc/self/mountinfo`.
- Capacity and filesystem limits from Python `os.statvfs()` for the selected mount.
- Mount namespace identity from `/proc/self/ns/mnt`.
- Conservative parent/child, same-source and same-major:minor relationships from mountinfo.
- Btrfs `subvol=` / `subvolid=` shown only when mountinfo explicitly reports them.
- Lazy selected-filesystem structural details for **ext4, XFS and Btrfs**.
- Explicit **Map...** action using `FS_IOC_GETFSMAP`; it is not part of ordinary Refresh.

## Data sources and acquisition

- `/proc/self/mountinfo` and `/proc/self/ns/mnt`.
- Python `os.statvfs(mount_point)`.
- ext4: `/proc/fs/ext4/<device>/mb_groups` plus selected `/sys/fs/ext4/<device>/` fields.
- XFS: `XFS_IOC_FSGEOMETRY` and `XFS_IOC_AG_GEOMETRY`.
- Btrfs: `BTRFS_IOC_FS_INFO`, `BTRFS_IOC_DEV_INFO` and `BTRFS_IOC_SPACE_INFO`.
- `FS_IOC_GETFSMAP` only for explicit physical-map acquisition.

The applet uses those sources according to the acquisition paths implemented in this release. Optional tools or privileged helpers only affect the views/actions that explicitly use them; they are not treated as silent substitutes for unrelated sources.

## Interface

Mounted Filesystems follows the LinSpectacles inventory + **Metadata Details** pattern where applicable: an acquired inventory remains separate from the details for the selected record, and search/filter controls operate on the data the applet has actually collected.

The applet's **Options** surface provides the presentation/source/about controls implemented by this release, together with export controls where present in the source. Applet-specific actions remain explicit rather than being folded into background collection.

## Read-only and scope boundaries

Mounted Filesystems does not mount, unmount or remount filesystems, parse raw `/dev/*`, inspect block-device topology, walk file trees for ownership, or perform filesystem repair/scrub/balance/resize/defragment/trim operations. Unsupported filesystem types remain valid mount rows without fabricated deep details.

## Useful keyboard shortcuts

| Command | Shortcut |
| --- | --- |
| Show / hide Metadata Details | `F3` |
| Filesystem Details | `F4` |
| Toggle Horizontal / Vertical details | `Ctrl+L` |
| Refresh | `Shift+F5` |
| Options | `Ctrl+/` |

## Running from source

The supplied source is directly runnable on Linux. The Python-side requirements are:

- Python 3.
- PyQt6 for the graphical interface.

Create a local virtual environment if you do not already have the required Python packages in the environment you want to use:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install PyQt6
python3 linspectacles_mounted_filesystems/standalone.py
```

Linux commands, procfs/sysfs interfaces, system services, or optional helpers mentioned in **Data sources and acquisition** are applet-specific runtime inputs. Data that is unavailable, restricted, or not reported by those sources remains explicitly unavailable rather than being inferred.

No RPM installation instructions are included in this README.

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
├── standalone.py
├── README.md
├── LICENSE
└── mounted_filesystems/
    ├── __init__.py
    ├── _support.py
    ├── applet.py
    ├── icon.png
    └── mountinfo.py
```

`applet.json` defines the applet's LinSpectacles identity and integration metadata. `standalone.py` provides direct standalone launching, while the applet entrypoint allows the same inspector to run inside LinSpectacles Hub.

## Configuration

Presentation and inspection preferences are persisted only through the settings mechanisms already implemented by the applet. Persisted UI state does not grant the applet permission to modify the inspected Linux subsystem.

## Scope

Mounted Filesystems is intentionally specialist. Related Linux information that belongs to another LinSpectacles subsystem remains outside this applet rather than being inferred or duplicated here.

## License

GNU General Public License v3.0 or later. See [`LICENSE`](LICENSE).

## Links

- LinSpectacles organisation: <https://github.com/linspectacles/>
- LinSpectacles Hub: <https://github.com/linspectacles/linspectacles-hub>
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
