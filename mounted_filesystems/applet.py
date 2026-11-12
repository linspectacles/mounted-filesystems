#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# LinSpectacles - Linux Inspection Suite
# Copyright (C) 2026 brunonlinespace
# GPL-3.0-or-later

APPLET_ID = "linspectacles-mounted-filesystems"
APPLET_NAME = "Mounted Filesystems"
APPLET_VERSION = "0.0.12"
APPLET_AUTHOR = "brunonlinespace"
APPLET_EDITOR = "brunonlinespace"
APPLET_ORGANIZATION_ID = "linspectacles"
APPLET_ORGANIZATION_URL = "https://github.com/linspectacles/"
APPLET_REPOSITORY = "https://github.com/linspectacles/mounted-filesystems"

import os
from pathlib import Path

from PyQt6.QtCore import QSettings, Qt, QUrl
from PyQt6.QtGui import (
    QBrush, QColor, QFont, QKeySequence, QPixmap, QShortcut, QTextCharFormat,
    QTextCursor,
)
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ._support import BaseInspectorTab, export_records_dialog, metadata_font_qss
from .mountinfo import (
    format_bytes,
    mount_namespace_identity,
    read_mountinfo,
    statvfs_details,
)


def _sources_text(mount_namespace="Unavailable"):
    return f"""/proc/self/mountinfo
--------------------
Primary inventory and mount topology: /proc/self/mountinfo
Reported fields used include mount ID, parent mount ID, kernel major:minor,
root within the filesystem, mount point, mount options, optional propagation
fields, filesystem type, source, and superblock options.

Filesystem capacity and limits
------------------------------
Selected-record capacity and filesystem-limit information is read with Python
os.statvfs(mount_point). Reported values distinguish free space from space
available to an ordinary user, and include block/fragment counts, inode/file
counts, and maximum filename length where reported.

Mount namespace context
-----------------------
The inspected mount namespace is identified from /proc/self/ns/mnt.
Current mount namespace: {mount_namespace}
Relationships are reported conservatively from mountinfo: parent/child mounts,
other mounts with the same reported source, and other mounts with the same
kernel major:minor identifier.

Btrfs
-----
Btrfs subvol= and subvolid= values are shown only when mountinfo options
explicitly report them. No btrfs subprocess is invoked and no subvolume
relationship is inferred.

Category classification
-----------------------
Category is a local LinSpectacles classification based on reported filesystem type,
source, and kernel device identifier. Unknown filesystems remain
Other / Unclassified rather than being guessed as Virtual / Pseudo.

Access model
------------
Read-only. Mounted Filesystems reads /proc/self/mountinfo, /proc/self/ns/mnt,
and filesystem statistics only. It does not mount, unmount, remount, inspect
block-device topology, or modify filesystem configuration.
"""


def _apply_sources_colouring(canvas):
    """Journal Inspector source-canvas treatment: blue bold source headings."""
    heading_format = QTextCharFormat()
    heading_format.setForeground(QColor("#9cdcfe"))
    heading_format.setFontWeight(QFont.Weight.Bold.value)

    block = canvas.document().firstBlock()
    while block.isValid():
        text = block.text().strip()
        next_block = block.next()
        next_text = next_block.text().strip() if next_block.isValid() else ""
        is_heading = bool(
            text
            and next_text
            and set(next_text) == {"-"}
        )
        if is_heading:
            cursor = QTextCursor(block)
            cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
            cursor.mergeCharFormat(heading_format)
        block = block.next()

    canvas.moveCursor(QTextCursor.MoveOperation.Start)


def _reported_list(values):
    values = [str(value) for value in (values or []) if str(value)]
    return ", ".join(values) if values else "None reported"


def _reported_options(values):
    values = [str(value) for value in (values or []) if str(value)]
    return ",".join(values) if values else "None reported"


def _record_detail_pairs(record):
    mount_point = str(record.get("name") or record.get("mount_point") or "")
    pairs = [
        ("Mount Point", mount_point),
        ("Source", record.get("source") or record.get("device") or "-"),
        ("Filesystem Type", record.get("fstype", "-")),
        ("Access", record.get("access", "Not reported")),
        ("Mount ID", record.get("mount_id", "Not reported")),
        ("Parent Mount ID", record.get("parent_id", "Not reported")),
        ("Parent Mount Point", record.get("parent_mount_point") or "Not visible / not reported"),
        ("Kernel Device ID", record.get("major_minor", "Not reported")),
        ("Root within Filesystem", record.get("root", "Not reported")),
        ("Mount Options", _reported_options(record.get("mount_options"))),
        ("Superblock Options", _reported_options(record.get("super_options"))),
        ("Child Mounts", _reported_list(record.get("child_mount_points"))),
    ]

    propagation = record.get("propagation") or {}
    if propagation:
        pairs.extend([
            ("Shared Group", propagation.get("shared", "Not reported")),
            ("Master Group", propagation.get("master", "Not reported")),
            ("Propagate From", propagation.get("propagate_from", "Not reported")),
            ("Unbindable", propagation.get("unbindable", "No")),
        ])
    else:
        pairs.append(("Propagation", "No optional propagation fields reported"))

    if str(record.get("fstype", "")).lower() == "btrfs":
        if record.get("btrfs_subvol"):
            pairs.append(("Btrfs Subvolume", record.get("btrfs_subvol")))
        if record.get("btrfs_subvolid"):
            pairs.append(("Btrfs Subvolume ID", record.get("btrfs_subvolid")))
        if not record.get("btrfs_subvol") and not record.get("btrfs_subvolid"):
            pairs.append(("Btrfs Subvolume Fields", "Not explicitly reported in mount options"))

    try:
        stat = statvfs_details(mount_point)
        pairs.extend([
            ("Total Space", format_bytes(stat["total_bytes"])),
            ("Used Space", f'{format_bytes(stat["used_bytes"])} ({stat["used_percent"]:.1f}%)'),
            ("Free Space", format_bytes(stat["free_bytes"])),
            ("Available Space", format_bytes(stat["available_bytes"])),
        ])
        if stat["unavailable_to_ordinary_bytes"] > 0:
            pairs.append((
                "Free but unavailable to ordinary user",
                format_bytes(stat["unavailable_to_ordinary_bytes"]),
            ))
        pairs.extend([
            ("Block Size", f'{stat["block_size"]:,} bytes'),
            ("Fragment Size", f'{stat["fragment_size"]:,} bytes'),
            ("Blocks Total", f'{stat["blocks_total"]:,}'),
            ("Blocks Free", f'{stat["blocks_free"]:,}'),
            ("Blocks Available", f'{stat["blocks_available"]:,}'),
            ("Inodes / Files Total", f'{stat["inodes_total"]:,}'),
            ("Inodes / Files Free", f'{stat["inodes_free"]:,}'),
            ("Inodes / Files Available", f'{stat["inodes_available"]:,}'),
            ("Maximum Filename Length", f'{stat["max_filename_length"]:,}'),
            ("Filesystem Flags Value", str(stat["flags"])),
        ])
    except Exception as exc:
        pairs.append(("Filesystem statvfs details unavailable", str(exc)))

    pairs.extend([
        ("Other Mounts with Same Source", _reported_list(record.get("same_source_mount_points"))),
        ("Other Mounts with Same Kernel Device ID", _reported_list(record.get("same_device_mount_points"))),
        ("Mount Namespace", record.get("mount_namespace", "Unavailable")),
    ])
    return pairs


def _record_details_plain_text(record):
    return "\n".join(f"{key}: {value}" for key, value in _record_detail_pairs(record))


class MountedFilesystemsOptionsDialog(QDialog):
    """Established LinSpectacles Options treatment for Mounted Filesystems."""

    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.setWindowTitle("Options — Mounted Filesystems")
        self.resize(980, 720)

        root = QVBoxLayout(self)
        tabs = QTabWidget()
        root.addWidget(tabs, 1)

        # Appearance
        appearance_page = QWidget()
        appearance_layout = QVBoxLayout(appearance_page)
        appearance_layout.setContentsMargins(12, 12, 12, 12)
        appearance_layout.setSpacing(10)

        appearance_heading = QLabel("Metadata display")
        heading_font = appearance_heading.font()
        heading_font.setBold(True)
        appearance_heading.setFont(heading_font)
        appearance_layout.addWidget(appearance_heading)

        appearance_note = QLabel(
            "Choose how the inventory and Metadata Details panes are arranged. "
            "This Mounted Filesystems setting is remembered."
        )
        appearance_note.setWordWrap(True)
        appearance_layout.addWidget(appearance_note)

        layout_row = QHBoxLayout()
        layout_row.addWidget(QLabel("Record details layout:"))
        self.layout_combo = QComboBox()
        self.layout_combo.addItems(["Horizontal", "Vertical"])
        self.layout_combo.setCurrentText(
            "Vertical" if owner.details_orientation == "vertical" else "Horizontal"
        )
        self.layout_combo.currentTextChanged.connect(self._layout_changed)
        layout_row.addWidget(self.layout_combo)
        layout_row.addStretch(1)
        appearance_layout.addLayout(layout_row)

        shortcut_note = QLabel(
            "Shortcuts: F3 hides/restores Metadata Details; Shift+F5 refreshes the "
            "mounted-filesystem inventory; Ctrl+L toggles Horizontal/Vertical layout; "
            "Ctrl+/ opens Options."
        )
        shortcut_note.setWordWrap(True)
        appearance_layout.addWidget(shortcut_note)

        appearance_layout.addStretch(1)
        tabs.addTab(appearance_page, "Appearance")

        # Sources
        sources_page = QWidget()
        sources_layout = QVBoxLayout(sources_page)
        sources_layout.setContentsMargins(12, 12, 12, 12)
        sources_layout.setSpacing(10)

        sources_heading = QLabel("Data Sources")
        sources_heading_font = sources_heading.font()
        sources_heading_font.setBold(True)
        sources_heading_font.setPointSize(max(sources_heading_font.pointSize(), 11))
        sources_heading.setFont(sources_heading_font)
        sources_layout.addWidget(sources_heading)

        sources_note = QLabel(
            "Kernel and Python interfaces used by this read-only applet."
        )
        sources_note.setWordWrap(True)
        sources_layout.addWidget(sources_note)

        sources_text = QTextEdit()
        sources_text.setReadOnly(True)
        chosen_font = getattr(owner, "_metadata_font", None)
        if chosen_font is not None:
            sources_text.setFont(chosen_font)
            sources_text.document().setDefaultFont(chosen_font)
            sources_text.setCurrentFont(chosen_font)
            font_rule = metadata_font_qss(chosen_font)
        else:
            font_rule = ""
        sources_text.setStyleSheet(
            "QTextEdit { background: #151719; color: #dcdcdc; border: 1px solid #333333; "
            f"{font_rule} "
            "}"
        )
        sources_text.setPlainText(_sources_text(owner.mount_namespace))
        _apply_sources_colouring(sources_text)
        sources_layout.addWidget(sources_text, 1)
        tabs.addTab(sources_page, "Sources")

        # Export
        export_page = QWidget()
        export_layout = QVBoxLayout(export_page)
        export_layout.setContentsMargins(12, 12, 12, 12)
        export_layout.setSpacing(10)

        export_heading = QLabel("Export details")
        export_heading_font = export_heading.font()
        export_heading_font.setBold(True)
        export_heading.setFont(export_heading_font)
        export_layout.addWidget(export_heading)

        export_note = QLabel(
            "Select the Mounted Filesystems details to include in the export."
        )
        export_note.setWordWrap(True)
        export_layout.addWidget(export_note)

        self.export_mount = QCheckBox("Mount Point")
        self.export_category = QCheckBox("Category")
        self.export_fstype = QCheckBox("FS Type")
        self.export_device = QCheckBox("Source")
        self.export_access = QCheckBox("Access")
        self.export_metadata = QCheckBox("Metadata Details")

        self.export_mount.setChecked(True)
        self.export_category.setChecked(True)
        self.export_fstype.setChecked(True)
        self.export_device.setChecked(True)
        self.export_access.setChecked(True)
        self.export_metadata.setChecked(False)

        for checkbox in (
            self.export_mount,
            self.export_category,
            self.export_fstype,
            self.export_device,
            self.export_access,
            self.export_metadata,
        ):
            export_layout.addWidget(checkbox)

        export_layout.addStretch(1)
        export_row = QHBoxLayout()
        export_row.addStretch(1)
        export_button = QPushButton("Export...")
        export_button.clicked.connect(self._export_selected)
        export_row.addWidget(export_button)
        export_layout.addLayout(export_row)
        tabs.addTab(export_page, "Export")

        # About
        about_page = QWidget()
        about_layout = QVBoxLayout(about_page)
        about_layout.setContentsMargins(24, 20, 24, 18)
        about_layout.setSpacing(8)

        icon_label = QLabel()
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setFixedSize(112, 112)
        icon_path = Path(__file__).resolve().parent / "icon.png"
        if icon_path.is_file():
            pixmap = QPixmap(str(icon_path))
            if not pixmap.isNull():
                icon_label.setPixmap(
                    pixmap.scaled(
                        112,
                        112,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
        about_layout.addWidget(icon_label, alignment=Qt.AlignmentFlag.AlignHCenter)

        name = QLabel("<h2 style='margin:0'>Mounted Filesystems</h2>")
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        about_layout.addWidget(name)

        version = QLabel(f"Version {APPLET_VERSION}")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        about_layout.addWidget(version)

        slogan = QLabel("<b>Expose. Explore. Explain.</b>")
        slogan.setAlignment(Qt.AlignmentFlag.AlignCenter)
        about_layout.addWidget(slogan)

        description = QLabel(
            "A read-only LinSpectacles applet for inspecting mounted filesystems "
            "and their current capacity information."
        )
        description.setWordWrap(True)
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        about_layout.addWidget(description)

        details = QLabel(
            "<b>Build:</b> Standalone LinSpectacles applet<br>"
            "<b>Organisation ID:</b> "
            f"<a href='{APPLET_ORGANIZATION_URL}'>{APPLET_ORGANIZATION_ID}</a><br>"
            f"<b>Applet ID:</b> {APPLET_ID}"
        )
        details.setWordWrap(True)
        details.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextBrowserInteraction
            | Qt.TextInteractionFlag.TextSelectableByMouse
        )
        details.setOpenExternalLinks(True)
        details.setAlignment(Qt.AlignmentFlag.AlignCenter)
        about_layout.addWidget(details)

        copyright_label = QLabel(
            "Copyright © 2026 "
            "<a href='https://github.com/brunonlinespace'>brunonlinespace</a>"
        )
        copyright_label.setOpenExternalLinks(True)
        copyright_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        about_layout.addWidget(copyright_label)

        license_label = QLabel("Licensed under GNU GPLv3 or later.")
        license_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        about_layout.addWidget(license_label)

        readme_url = QUrl.fromLocalFile(
            str(Path(__file__).resolve().parent.parent / "README.md")
        ).toString()
        license_url = QUrl.fromLocalFile(
            str(Path(__file__).resolve().parent.parent / "LICENSE")
        ).toString()
        links = QLabel(
            f"<a href='{readme_url}'>README</a> "
            "&nbsp;·&nbsp; "
            f"<a href='{license_url}'>License</a> "
            "&nbsp;·&nbsp; "
            f"<a href='{APPLET_REPOSITORY}'>Repository</a>"
        )
        links.setOpenExternalLinks(True)
        links.setAlignment(Qt.AlignmentFlag.AlignCenter)
        about_layout.addWidget(links)
        about_layout.addStretch(1)
        tabs.addTab(about_page, "About")

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _layout_changed(self, text):
        self.owner.set_details_orientation(str(text).strip().lower(), persist=True)

    def _export_selected(self):
        selected = []
        if self.export_mount.isChecked():
            selected.append(("name", "Mount Point", 200, "left"))
        if self.export_category.isChecked():
            selected.append(("category", "Category", 150, "left"))
        if self.export_fstype.isChecked():
            selected.append(("fstype", "FS Type", 100, "left"))
        if self.export_device.isChecked():
            selected.append(("device", "Source", 170, "left"))
        if self.export_access.isChecked():
            selected.append(("access", "Access", 75, "left"))
        if self.export_metadata.isChecked():
            selected.append(("metadata_details", "Metadata Details", 520, "left"))

        if not selected:
            QMessageBox.information(
                self, "Export", "Select at least one detail to export."
            )
            return

        records = []
        for record in self.owner.get_export_records():
            item = dict(record)
            if self.export_metadata.isChecked():
                item["metadata_details"] = _record_details_plain_text(record)
            records.append(item)

        if not records:
            QMessageBox.information(
                self, "Export", "There is no collected data to export yet."
            )
            return

        path = export_records_dialog(self, APPLET_NAME, records, columns=selected)
        if path is not None:
            self.owner.set_status(f"Exported data to {path}")


class MountsTab(BaseInspectorTab):
    # Exact colours from the authoritative Kernel Modules category palette.
    CATEGORY_COLORS = {
        "Local / Storage": "#c586c0",
        "Virtual / Pseudo": "#b5cea8",
        "Network / Remote": "#4ec9b0",
        "Other / Unclassified": "#9a9a9a",
    }

    def __init__(self, parent=None):
        columns = [
            ("name", "Mount Point", 200, "left"),
            ("category", "Category", 150, "left"),
            ("fstype", "FS Type", 100, "left"),
            ("device", "Source", 170, "left"),
            ("access", "Access", 75, "left"),
        ]
        categories = [
            "All Categories",
            "Local / Storage",
            "Virtual / Pseudo",
            "Network / Remote",
            "Other / Unclassified",
        ]
        super().__init__("Total Mounted Filesystems", columns, categories, parent)
        self.export_title = APPLET_NAME
        self.mount_namespace = mount_namespace_identity()

        self.details_orientation = "horizontal"
        self._load_details_orientation()
        self._install_view_shortcuts()

        self.export_btn.setText("Options...")
        try:
            self.export_btn.clicked.disconnect()
        except TypeError:
            pass
        self.export_btn.clicked.connect(self.show_options)
        self.export_btn.setEnabled(True)

        self.load_modules()

    def _install_view_shortcuts(self):
        # Current LinSpectacles applet shortcut grammar.
        self.metadata_toggle_shortcut = QShortcut(QKeySequence("F3"), self)
        self.metadata_toggle_shortcut.setContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )
        self.metadata_toggle_shortcut.activated.connect(self.toggle_metadata_details)

        self.layout_toggle_shortcut = QShortcut(QKeySequence("Ctrl+L"), self)
        self.layout_toggle_shortcut.setContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )
        self.layout_toggle_shortcut.activated.connect(self.toggle_details_orientation)

        self.refresh_shortcut = QShortcut(QKeySequence("Shift+F5"), self)
        self.refresh_shortcut.setContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )
        self.refresh_shortcut.activated.connect(self.load_modules)

        self.options_shortcut = QShortcut(QKeySequence("Ctrl+/"), self)
        self.options_shortcut.setContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )
        self.options_shortcut.activated.connect(self.show_options)

    def toggle_details_orientation(self):
        orientation = "vertical" if self.details_orientation == "horizontal" else "horizontal"
        self.set_details_orientation(orientation, persist=True)
        label = "Horizontal" if orientation == "horizontal" else "Vertical"
        self.set_status(f"Metadata Details layout: {label}.")

    def toggle_metadata_details(self):
        details_panel = self.splitter.widget(1)
        if details_panel is None:
            return
        show_details = not details_panel.isVisible()
        details_panel.setVisible(show_details)
        if show_details:
            # Restore the established proportions for the active layout.
            self.set_details_orientation(self.details_orientation, persist=False)
            self.set_status("Metadata Details shown.")
        else:
            self.set_status("Metadata Details hidden.")

    def style_table_item(self, item, column_id, record):
        if column_id != "category":
            return
        color = self.CATEGORY_COLORS.get(record.get("category"))
        if color:
            item.setForeground(QBrush(QColor(color)))

    def show_options(self):
        dialog = MountedFilesystemsOptionsDialog(self)
        dialog.exec()

    def _load_details_orientation(self):
        settings = QSettings("brunonlinespace", "Mounted Filesystems")
        orientation = str(
            settings.value("details_orientation", "horizontal") or "horizontal"
        ).lower()
        if orientation not in {"horizontal", "vertical"}:
            orientation = "horizontal"
        self.set_details_orientation(orientation, persist=False)

    def set_details_orientation(self, orientation, *, persist=True):
        orientation = str(orientation or "horizontal").lower()
        if orientation not in {"horizontal", "vertical"}:
            orientation = "horizontal"
        self.details_orientation = orientation

        details_panel = self.splitter.widget(1)
        details_layout = details_panel.layout() if details_panel is not None else None
        if orientation == "vertical":
            self.splitter.setOrientation(Qt.Orientation.Vertical)
            if details_layout is not None:
                details_layout.setContentsMargins(0, 8, 0, 0)
            self.splitter.setSizes([430, 330])
        else:
            self.splitter.setOrientation(Qt.Orientation.Horizontal)
            if details_layout is not None:
                details_layout.setContentsMargins(8, 0, 0, 0)
            self.splitter.setSizes([480, 700])

        if persist:
            settings = QSettings("brunonlinespace", "Mounted Filesystems")
            settings.setValue("details_orientation", orientation)
            settings.sync()

    def filter_modules(self, *_):
        # Visible inventory is authoritative: a filter/sort rebuild must never
        # leave Metadata Details attached to a row that is no longer visible.
        super().filter_modules()
        self.clear_info()
        self.table.clearSelection()
        if self.table.rowCount() > 0:
            self.table.selectRow(0)
        else:
            self.set_status("No mounted-filesystem records match the current filter.")
        self.export_btn.setEnabled(True)

    def load_modules(self):
        self.modules_data.clear()
        try:
            self.mount_namespace = mount_namespace_identity()
            records = read_mountinfo()
            for record in records:
                # Preserve the authoritative 0.0.2-r1 table/export schema while
                # feeding it richer mountinfo semantics.
                record["name"] = record.get("mount_point", "")
                record["device"] = record.get("source", "")
                record["options"] = ",".join(record.get("mount_options", []))
                record["mount_namespace"] = self.mount_namespace
            self.modules_data.extend(records)

            self.stats_label.setText(
                f"{self.total_label_text}: {len(self.modules_data)}"
            )
            self.filter_modules()
            if self.modules_data:
                self.set_status(
                    f"Current mount namespace: {self.mount_namespace} · "
                    f"{len(self.modules_data)} mounted filesystems"
                )
            else:
                self.set_status("No mounted filesystems were reported in the current namespace.")
        except FileNotFoundError:
            self.modules_data.clear()
            self.stats_label.setText(f"{self.total_label_text}: 0")
            self.filter_modules()
            self.set_status("Warning: /proc/self/mountinfo not found (Linux required).")
        except Exception as exc:
            self.modules_data.clear()
            self.stats_label.setText(f"{self.total_label_text}: 0")
            self.filter_modules()
            self.set_status(f"Error reading mount topology: {exc}")
        finally:
            self.export_btn.setEnabled(True)

    def _scroll_details_to_top(self):
        cursor = self.info_text.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        self.info_text.setTextCursor(cursor)
        self.info_text.ensureCursorVisible()
        scrollbar = self.info_text.verticalScrollBar()
        if scrollbar is not None:
            scrollbar.setValue(scrollbar.minimum())

    def _append_section(self, title):
        # Exact 0.0.3-exp1-r1 Metadata Details section convention.
        self.append_info(f"--- {title} ---\n")

    def on_module_select(self):
        # If there is no genuine selected row, stale details must disappear.
        if not self.table.selectedItems():
            self.clear_info()
            return

        record = self.current_record()
        if not record:
            self.clear_info()
            return

        mount_point = str(record.get("mount_point") or record.get("name") or "")
        self.clear_info()

        self._append_section("Mount")
        self.append_key_value("Mount Point", mount_point)
        self.append_key_value("Source", record.get("source") or record.get("device") or "-")
        self.append_key_value("Filesystem Type", record.get("fstype", "-"))
        self.append_key_value("Category", record.get("category", "-"))
        self.append_key_value("Access", record.get("access", "Not reported"))

        self.append_info("\n")
        self._append_section("Topology")
        self.append_key_value("Mount ID", record.get("mount_id", ""))
        self.append_key_value("Parent Mount ID", record.get("parent_id", ""))
        self.append_key_value(
            "Parent Mount Point",
            record.get("parent_mount_point") or "Not visible / not reported",
        )
        self.append_key_value("Kernel Device ID", record.get("major_minor", ""))
        self.append_key_value("Root within Filesystem", record.get("root", ""))
        self.append_key_value(
            "Child Mounts", _reported_list(record.get("child_mount_points"))
        )

        self.append_info("\n")
        self._append_section("Mount Semantics")
        self.append_key_value(
            "Mount Options", _reported_options(record.get("mount_options"))
        )
        self.append_key_value(
            "Superblock Options", _reported_options(record.get("super_options"))
        )
        propagation = record.get("propagation") or {}
        if propagation:
            self.append_key_value(
                "Shared Group", propagation.get("shared", "Not reported")
            )
            self.append_key_value(
                "Master Group", propagation.get("master", "Not reported")
            )
            self.append_key_value(
                "Propagate From", propagation.get("propagate_from", "Not reported")
            )
            self.append_key_value(
                "Unbindable", propagation.get("unbindable", "No")
            )
        else:
            self.append_key_value(
                "Propagation", "No optional propagation fields reported"
            )

        if str(record.get("fstype", "")).lower() == "btrfs":
            self.append_info("\n")
            self._append_section("Btrfs — Reported Mount Information")
            self.append_key_value("Root within Filesystem", record.get("root", ""))
            if record.get("btrfs_subvol"):
                self.append_key_value("Subvolume", record.get("btrfs_subvol"))
            if record.get("btrfs_subvolid"):
                self.append_key_value("Subvolume ID", record.get("btrfs_subvolid"))
            if not record.get("btrfs_subvol") and not record.get("btrfs_subvolid"):
                self.append_key_value(
                    "Subvolume Fields",
                    "Not explicitly reported in mount options",
                )

        self.append_info("\n")
        self._append_section("Filesystem Capacity")
        try:
            stat = statvfs_details(mount_point)
            self.append_key_value("Total Space", format_bytes(stat["total_bytes"]))
            self.append_key_value(
                "Used Space",
                f'{format_bytes(stat["used_bytes"])} ({stat["used_percent"]:.1f}%)',
            )
            self.append_key_value("Free Space", format_bytes(stat["free_bytes"]))
            self.append_key_value(
                "Available Space", format_bytes(stat["available_bytes"])
            )
            if stat["unavailable_to_ordinary_bytes"] > 0:
                self.append_key_value(
                    "Free but unavailable to ordinary user",
                    format_bytes(stat["unavailable_to_ordinary_bytes"]),
                )

            self.append_info("\n")
            self._append_section("Filesystem Limits")
            self.append_key_value("Block Size", f'{stat["block_size"]:,} bytes')
            self.append_key_value(
                "Fragment Size", f'{stat["fragment_size"]:,} bytes'
            )
            self.append_key_value("Blocks Total", f'{stat["blocks_total"]:,}')
            self.append_key_value("Blocks Free", f'{stat["blocks_free"]:,}')
            self.append_key_value(
                "Blocks Available", f'{stat["blocks_available"]:,}'
            )
            self.append_key_value(
                "Inodes / Files Total", f'{stat["inodes_total"]:,}'
            )
            self.append_key_value(
                "Inodes / Files Free", f'{stat["inodes_free"]:,}'
            )
            self.append_key_value(
                "Inodes / Files Available", f'{stat["inodes_available"]:,}'
            )
            self.append_key_value(
                "Maximum Filename Length", f'{stat["max_filename_length"]:,}'
            )
            self.append_key_value("Filesystem Flags Value", str(stat["flags"]))
        except OSError as exc:
            self.append_key_value("statvfs", f"Unavailable: {exc}")

        self.append_info("\n")
        self._append_section("Relationships")
        self.append_key_value(
            "Other Mounts with Same Source",
            _reported_list(record.get("same_source_mount_points")),
        )
        self.append_key_value(
            "Other Mounts with Same Kernel Device ID",
            _reported_list(record.get("same_device_mount_points")),
        )
        self.append_key_value("Mount Namespace", self.mount_namespace)

        self.set_status(f"Auditing mount point: [{mount_point}]")
        self._scroll_details_to_top()


def create_applet(parent=None):
    return MountsTab(parent=parent)


def run_standalone():
    import sys
    from PyQt6.QtGui import QIcon
    from PyQt6.QtWidgets import QApplication, QMainWindow
    from ._support import STANDALONE_STYLESHEET

    app = QApplication(sys.argv)
    app.setApplicationName(APPLET_NAME)
    app.setOrganizationName(APPLET_AUTHOR)
    icon_path = Path(__file__).resolve().parent / "icon.png"
    if icon_path.is_file():
        app.setWindowIcon(QIcon(str(icon_path)))
    app.setStyleSheet(STANDALONE_STYLESHEET)
    window = QMainWindow()
    if icon_path.is_file():
        window.setWindowIcon(QIcon(str(icon_path)))
    window.setWindowTitle(f"{APPLET_NAME} {APPLET_VERSION} — LinSpectacles Applet")
    window.resize(1200, 780)
    window.setCentralWidget(create_applet())
    window.show()
    return app.exec()
