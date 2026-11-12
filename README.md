<p align="center">
  <a href="https://github.com/brunonlinespace/brunonlinespace/blob/main/linspectacles/mounted-filesystems.png">
    <img
      src="https://raw.githubusercontent.com/brunonlinespace/brunonlinespace/main/linspectacles/mounted-filesystems.png"
      alt="Mounted Filesystems screenshot"
      width="900"
    >
  </a>
</p>

# Mounted Filesystems

**Expose. Explore. Explain.**

Mounted Filesystems is a read-only mounted-filesystem inventory and capacity inspector built around `/proc/self/mountinfo`.

Current release: **0.0.12**

Repository: <https://github.com/linspectacles/mounted-filesystems>

## What Mounted Filesystems is

Mounted Filesystems answers a focused question: **what is mounted in this process's mount namespace, and what topology and access state is reported?**

It keeps acquisition and interpretation close to the Linux interfaces actually used by the applet. When a source is unavailable, restricted, or does not report a field, the README does not imply that the applet can manufacture the missing information.

## Highlights

- Primary mount inventory and topology from `/proc/self/mountinfo`.
- Capacity and filesystem limits from Python `os.statvfs()` for the selected mount.
- Mount namespace identity from `/proc/self/ns/mnt`.
- Conservative parent/child, same-source and same-major:minor relationships from mountinfo.
- Btrfs `subvol=` / `subvolid=` shown only when mountinfo explicitly reports them.

## Data sources and acquisition

- `/proc/self/mountinfo` and `/proc/self/ns/mnt`.
- Python `os.statvfs(mount_point)`.

The applet uses those sources according to the acquisition paths implemented in this release.

## Interface

Mounted Filesystems follows the LinSpectacles inventory + **Metadata Details** pattern where applicable: an acquired inventory remains separate from the details for the selected record, and search/filter controls operate on the data the applet has actually collected.

The applet's **Options** surface provides the presentation/source/about controls implemented by this release, together with export controls where present in the source. Applet-specific actions remain explicit rather than being folded into background collection.

## Read-only and scope boundaries

Mounted Filesystems does not mount, unmount or remount filesystems, parse raw `/dev/*`, inspect block-device topology, walk file trees for ownership, or perform filesystem repair/scrub/balance/resize/defragment/trim operations. Unsupported filesystem types remain valid mount rows.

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

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install PyQt6
python3 linspectacles_mounted_filesystems/standalone.py
```

Linux procfs interfaces mentioned in **Data sources and acquisition** are applet-specific runtime inputs. A missing source is handled by the applet's existing availability/error path; it is not replaced here with an invented dependency or capability.

No RPM installation instructions are included in this README.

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

`applet.json` supplies the LinSpectacles applet identity and entrypoint metadata. `standalone.py` launches the applet directly, while the package's applet factory provides the host-loadable LinSpectacles integration used by the source.

## Configuration

Presentation and inspection preferences are persisted only through the settings mechanisms already implemented by the applet. Persisted UI state does not grant the applet permission to modify the inspected Linux subsystem.

## Scope

Mounted Filesystems is intentionally specialist. Related Linux information that belongs to another LinSpectacles subsystem remains outside this applet rather than being inferred or duplicated here.

## License

GNU General Public License v3.0 or later. See [`LICENSE`](LICENSE).

## Links

- LinSpectacles organisation: <https://github.com/linspectacles/>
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
