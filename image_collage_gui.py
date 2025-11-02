"""
Image collage GUI application.
"""

from __future__ import annotations

import math
import os
import sys
from typing import Iterable, List

from PIL import Image
from PyQt5 import QtCore, QtGui, QtWidgets


SUPPORTED_FORMATS = (".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".gif", ".webp")


class ImageListWidget(QtWidgets.QListWidget):
    files_dropped = QtCore.pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setViewMode(QtWidgets.QListWidget.IconMode)
        self.setIconSize(QtCore.QSize(96, 96))
        self.setResizeMode(QtWidgets.QListWidget.Adjust)
        self.setAcceptDrops(True)
        self.setDragEnabled(False)
        self.setSpacing(8)
        self.setAlternatingRowColors(False)
        self.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)

    def dragEnterEvent(self, event: QtGui.QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QtGui.QDragMoveEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QtGui.QDropEvent) -> None:
        if not event.mimeData().hasUrls():
            event.ignore()
            return

        paths: List[str] = []
        for url in event.mimeData().urls():
            if url.isLocalFile():
                path = url.toLocalFile()
                if path:
                    paths.append(path)
        if paths:
            self.files_dropped.emit(paths)
        event.acceptProposedAction()


class PreviewLabel(QtWidgets.QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(QtCore.Qt.AlignCenter)
        self.setMinimumSize(260, 260)
        self.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.setText("预览区域")
        self._pixmap: QtGui.QPixmap | None = None

    def set_image(self, pixmap: QtGui.QPixmap | None) -> None:
        self._pixmap = pixmap
        self._update_display()

    def resizeEvent(self, event: QtGui.QResizeEvent) -> None:
        super().resizeEvent(event)
        self._update_display()

    def _update_display(self) -> None:
        if self._pixmap is None or self._pixmap.isNull():
            self.setText("预览区域")
            self.setPixmap(QtGui.QPixmap())
            return
        scaled = self._pixmap.scaled(self.size(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
        self.setPixmap(scaled)


class CollageWindow(QtWidgets.QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("图片拼接工具")
        self.resize(960, 600)

        self.image_paths: List[str] = []
        self.background_color = QtGui.QColor("white")

        self.list_widget = ImageListWidget()
        self.list_widget.files_dropped.connect(self.add_files)
        self.list_widget.itemSelectionChanged.connect(self.update_preview)

        self.preview_label = PreviewLabel()

        add_button = QtWidgets.QPushButton("添加图片…")
        add_button.clicked.connect(self.open_files)

        remove_button = QtWidgets.QPushButton("删除选中")
        remove_button.clicked.connect(self.remove_selected)

        clear_button = QtWidgets.QPushButton("全部清空")
        clear_button.clicked.connect(self.clear_images)

        button_layout = QtWidgets.QHBoxLayout()
        button_layout.addWidget(add_button)
        button_layout.addWidget(remove_button)
        button_layout.addWidget(clear_button)
        button_layout.addStretch()

        controls_layout = QtWidgets.QFormLayout()

        self.rows_spin = QtWidgets.QSpinBox()
        self.rows_spin.setRange(1, 50)
        self.rows_spin.setValue(2)
        controls_layout.addRow("行数", self.rows_spin)

        self.cols_spin = QtWidgets.QSpinBox()
        self.cols_spin.setRange(1, 50)
        self.cols_spin.setValue(2)
        controls_layout.addRow("列数", self.cols_spin)

        self.h_spacing_spin = QtWidgets.QSpinBox()
        self.h_spacing_spin.setRange(0, 500)
        self.h_spacing_spin.setValue(20)
        controls_layout.addRow("水平间距 (px)", self.h_spacing_spin)

        self.v_spacing_spin = QtWidgets.QSpinBox()
        self.v_spacing_spin.setRange(0, 500)
        self.v_spacing_spin.setValue(20)
        controls_layout.addRow("垂直间距 (px)", self.v_spacing_spin)

        margin_group = QtWidgets.QGroupBox("外边距 (px)")
        margin_form = QtWidgets.QFormLayout()

        self.margin_top_spin = QtWidgets.QSpinBox()
        self.margin_top_spin.setRange(0, 2000)
        self.margin_top_spin.setValue(40)
        margin_form.addRow("上", self.margin_top_spin)

        self.margin_bottom_spin = QtWidgets.QSpinBox()
        self.margin_bottom_spin.setRange(0, 2000)
        self.margin_bottom_spin.setValue(40)
        margin_form.addRow("下", self.margin_bottom_spin)

        self.margin_left_spin = QtWidgets.QSpinBox()
        self.margin_left_spin.setRange(0, 2000)
        self.margin_left_spin.setValue(40)
        margin_form.addRow("左", self.margin_left_spin)

        self.margin_right_spin = QtWidgets.QSpinBox()
        self.margin_right_spin.setRange(0, 2000)
        self.margin_right_spin.setValue(40)
        margin_form.addRow("右", self.margin_right_spin)

        margin_group.setLayout(margin_form)

        self.transparent_checkbox = QtWidgets.QCheckBox("背景透明")
        self.transparent_checkbox.toggled.connect(self.update_background_button_state)

        self.background_button = QtWidgets.QPushButton("选择背景颜色…")
        self.background_button.clicked.connect(self.select_background_color)

        self.dpi_spin = QtWidgets.QSpinBox()
        self.dpi_spin.setRange(72, 1200)
        self.dpi_spin.setValue(300)
        controls_layout.addRow("输出 DPI", self.dpi_spin)

        generate_button = QtWidgets.QPushButton("保存拼接结果…")
        generate_button.clicked.connect(self.generate_collage)

        controls_container = QtWidgets.QVBoxLayout()
        controls_container.addLayout(button_layout)
        controls_container.addSpacing(8)
        controls_container.addWidget(self.preview_label)
        controls_container.addSpacing(12)
        controls_container.addLayout(controls_layout)
        controls_container.addWidget(margin_group)
        controls_container.addWidget(self.transparent_checkbox)
        controls_container.addWidget(self.background_button)
        controls_container.addSpacing(12)
        controls_container.addWidget(generate_button)
        controls_container.addStretch()

        main_layout = QtWidgets.QHBoxLayout(self)
        main_layout.addWidget(self.list_widget, 1)
        main_layout.addLayout(controls_container, 0)

        self.update_background_button_state()

    def open_files(self) -> None:
        paths, _ = QtWidgets.QFileDialog.getOpenFileNames(
            self,
            "选择图片",
            "",
            "图片文件 (*.png *.jpg *.jpeg *.bmp *.gif *.tiff *.webp);;所有文件 (*)",
        )
        if paths:
            self.add_files(paths)

    def add_files(self, paths: Iterable[str]) -> None:
        added = False
        for path in paths:
            if not path:
                continue
            if not os.path.isfile(path):
                continue
            suffix = os.path.splitext(path)[1].lower()
            if suffix not in SUPPORTED_FORMATS:
                continue
            normalized = os.path.abspath(path)
            if normalized in self.image_paths:
                continue
            pixmap = QtGui.QPixmap(normalized)
            if pixmap.isNull():
                continue
            icon = QtGui.QIcon(pixmap.scaled(self.list_widget.iconSize(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))
            item = QtWidgets.QListWidgetItem(icon, os.path.basename(normalized))
            item.setData(QtCore.Qt.UserRole, normalized)
            self.list_widget.addItem(item)
            self.image_paths.append(normalized)
            added = True
        if added and self.list_widget.count() and self.list_widget.currentRow() == -1:
            self.list_widget.setCurrentRow(0)

    def remove_selected(self) -> None:
        selected = self.list_widget.selectedItems()
        if not selected:
            return
        for item in selected:
            path = item.data(QtCore.Qt.UserRole)
            if path in self.image_paths:
                self.image_paths.remove(path)
            row = self.list_widget.row(item)
            self.list_widget.takeItem(row)
        self.update_preview()

    def clear_images(self) -> None:
        self.image_paths.clear()
        self.list_widget.clear()
        self.preview_label.set_image(None)

    def update_preview(self) -> None:
        current_item = self.list_widget.currentItem()
        if current_item is None:
            self.preview_label.set_image(None)
            return
        path = current_item.data(QtCore.Qt.UserRole)
        pixmap = QtGui.QPixmap(path)
        if pixmap.isNull():
            self.preview_label.set_image(None)
        else:
            self.preview_label.set_image(pixmap)

    def update_background_button_state(self) -> None:
        transparent = self.transparent_checkbox.isChecked()
        self.background_button.setEnabled(not transparent)

    def select_background_color(self) -> None:
        color = QtWidgets.QColorDialog.getColor(self.background_color, self, "选择背景颜色")
        if color.isValid():
            self.background_color = color

    def generate_collage(self) -> None:
        if not self.image_paths:
            QtWidgets.QMessageBox.information(self, "提示", "请先添加至少一张图片。")
            return

        cols = self.cols_spin.value()
        if cols <= 0:
            QtWidgets.QMessageBox.warning(self, "错误", "列数必须大于 0。")
            return

        requested_rows = self.rows_spin.value()
        rows = max(requested_rows, math.ceil(len(self.image_paths) / cols))

        images: List[Image.Image] = []
        max_width = 0
        max_height = 0
        try:
            for path in self.image_paths:
                with Image.open(path) as img:
                    converted = img.convert("RGBA")
                    images.append(converted)
                    max_width = max(max_width, converted.width)
                    max_height = max(max_height, converted.height)
        except Exception as exc:  # pylint: disable=broad-except
            QtWidgets.QMessageBox.critical(self, "错误", f"读取图片失败：{exc}")
            return

        if max_width == 0 or max_height == 0:
            QtWidgets.QMessageBox.critical(self, "错误", "无法确定图片尺寸。")
            return

        h_spacing = self.h_spacing_spin.value()
        v_spacing = self.v_spacing_spin.value()
        margin_left = self.margin_left_spin.value()
        margin_right = self.margin_right_spin.value()
        margin_top = self.margin_top_spin.value()
        margin_bottom = self.margin_bottom_spin.value()

        cell_width = max_width
        cell_height = max_height

        total_width = margin_left + margin_right + cols * cell_width + (cols - 1) * h_spacing
        total_height = margin_top + margin_bottom + rows * cell_height + (rows - 1) * v_spacing

        transparent = self.transparent_checkbox.isChecked()
        if transparent:
            background = (0, 0, 0, 0)
        else:
            background = (
                self.background_color.red(),
                self.background_color.green(),
                self.background_color.blue(),
                255,
            )

        collage = Image.new("RGBA", (total_width, total_height), background)

        for index, img in enumerate(images):
            row = index // cols
            col = index % cols
            if row >= rows:
                break

            resized = self._fit_into_cell(img, cell_width, cell_height)
            paste_x = margin_left + col * (cell_width + h_spacing) + (cell_width - resized.width) // 2
            paste_y = margin_top + row * (cell_height + v_spacing) + (cell_height - resized.height) // 2
            collage.paste(resized, (paste_x, paste_y), resized)

        if not transparent:
            collage = collage.convert("RGB")

        save_path, selected_filter = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "保存拼接结果",
            "collage.png",
            "PNG 图像 (*.png);;JPEG 图像 (*.jpg *.jpeg);;BMP 图像 (*.bmp);;TIFF 图像 (*.tiff);;WEBP 图像 (*.webp)",
        )
        if not save_path:
            return

        ext = os.path.splitext(save_path)[1].lower()
        format_mapping = {
            ".png": "PNG",
            ".jpg": "JPEG",
            ".jpeg": "JPEG",
            ".bmp": "BMP",
            ".tiff": "TIFF",
            ".webp": "WEBP",
        }
        image_format = format_mapping.get(ext)
        if image_format is None:
            # Infer from dialog selection if extension missing
            if selected_filter:
                if "PNG" in selected_filter:
                    image_format = "PNG"
                    save_path += ".png"
                elif "JPEG" in selected_filter:
                    image_format = "JPEG"
                    save_path += ".jpg"
                elif "BMP" in selected_filter:
                    image_format = "BMP"
                    save_path += ".bmp"
                elif "TIFF" in selected_filter:
                    image_format = "TIFF"
                    save_path += ".tiff"
                elif "WEBP" in selected_filter:
                    image_format = "WEBP"
                    save_path += ".webp"
            if image_format is None:
                image_format = "PNG"
                save_path += ".png"

        dpi = self.dpi_spin.value()
        try:
            save_kwargs = {"dpi": (dpi, dpi)} if image_format in {"PNG", "JPEG", "TIFF", "BMP"} else {}
            collage.save(save_path, format=image_format, **save_kwargs)
        except Exception as exc:  # pylint: disable=broad-except
            QtWidgets.QMessageBox.critical(self, "错误", f"保存失败：{exc}")
            return

        QtWidgets.QMessageBox.information(self, "完成", f"拼接图片已保存到：\n{save_path}")

    @staticmethod
    def _fit_into_cell(image: Image.Image, cell_width: int, cell_height: int) -> Image.Image:
        if image.width <= cell_width and image.height <= cell_height:
            return image
        ratio = min(cell_width / image.width, cell_height / image.height)
        new_size = (max(1, int(image.width * ratio)), max(1, int(image.height * ratio)))
        return image.resize(new_size, Image.LANCZOS)


def main() -> int:
    app = QtWidgets.QApplication(sys.argv)
    window = CollageWindow()
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
