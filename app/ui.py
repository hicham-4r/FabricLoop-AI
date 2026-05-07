import sys
import time
import requests

from app.database import init_db, get_latest_inspection

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap, QFont
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QFrame,
    QTextEdit,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
)

DEFAULT_BACKEND_BASE = "http://127.0.0.1:8000"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FabricLoop AI")
        self.resize(1450, 860)

        init_db()

        self.last_seen_inspection_id = None
        self.last_capture_display_time = 0.0
        self.live_enabled = False
        self.capture_mode_active = False

        self.live_frame_timer = None
        self.live_result_timer = None

        self.build_ui()
        self.apply_styles()

        self.capture_timer = QTimer()
        self.capture_timer.timeout.connect(self.refresh_latest_inspection)
        self.capture_timer.start(1500)

    def build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)

        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(16)

        header = QFrame()
        header.setObjectName("headerCard")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 16, 20, 16)

        title_box = QVBoxLayout()
        self.title_label = QLabel("FabricLoop AI")
        self.title_label.setObjectName("titleLabel")
        self.subtitle_label = QLabel("Phone live stream on laptop • YOLO red boxes • Capture + Ollama")
        self.subtitle_label.setObjectName("subtitleLabel")
        title_box.addWidget(self.title_label)
        title_box.addWidget(self.subtitle_label)

        self.status_chip = QLabel("Start backend, then Start Phone Live")
        self.status_chip.setObjectName("statusChip")
        self.status_chip.setAlignment(Qt.AlignCenter)
        self.status_chip.setMinimumWidth(330)

        header_layout.addLayout(title_box)
        header_layout.addStretch()
        header_layout.addWidget(self.status_chip)

        main_layout.addWidget(header)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(16)
        main_layout.addLayout(content_layout)

        # Left panel
        left_panel = QFrame()
        left_panel.setObjectName("card")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(16, 16, 16, 16)
        left_layout.setSpacing(14)

        self.backend_base_input = QLineEdit(DEFAULT_BACKEND_BASE)
        self.backend_base_input.setPlaceholderText("Backend base URL, example http://127.0.0.1:8000")
        self.backend_base_input.setObjectName("input")

        buttons_row = QHBoxLayout()
        buttons_row.setSpacing(10)

        self.start_btn = QPushButton("Start Phone Live")
        self.start_btn.clicked.connect(self.start_phone_live)

        self.stop_btn = QPushButton("Stop Live")
        self.stop_btn.clicked.connect(self.stop_phone_live)

        buttons_row.addWidget(self.start_btn)
        buttons_row.addWidget(self.stop_btn)

        self.video_label = QLabel("Phone live preview will appear here")
        self.video_label.setObjectName("videoBox")
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setMinimumSize(900, 560)
        self.video_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        left_layout.addWidget(self.backend_base_input)
        left_layout.addLayout(buttons_row)
        left_layout.addWidget(self.video_label, 1)

        content_layout.addWidget(left_panel, 2)

        # Right panel
        right_panel = QFrame()
        right_panel.setObjectName("card")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(16, 16, 16, 16)
        right_layout.setSpacing(14)

        badges_grid = QGridLayout()
        badges_grid.setHorizontalSpacing(10)
        badges_grid.setVerticalSpacing(10)

        self.score_card = self.make_metric_card("Score", "--")
        self.decision_card = self.make_metric_card("Decision", "--")
        self.class_card = self.make_metric_card("Top class", "--")
        self.conf_card = self.make_metric_card("Confidence", "--")

        badges_grid.addWidget(self.score_card, 0, 0)
        badges_grid.addWidget(self.decision_card, 0, 1)
        badges_grid.addWidget(self.class_card, 1, 0)
        badges_grid.addWidget(self.conf_card, 1, 1)

        self.result_title = QLabel("Detected defects")
        self.result_title.setObjectName("sectionTitle")

        self.detection_list = QListWidget()
        self.detection_list.setObjectName("listBox")

        self.reco_title = QLabel("Recommendation")
        self.reco_title.setObjectName("sectionTitle")

        self.reco_box = QTextEdit()
        self.reco_box.setReadOnly(True)
        self.reco_box.setObjectName("textBox")
        self.reco_box.setPlaceholderText("Live info or capture recommendation will appear here...")

        right_layout.addLayout(badges_grid)
        right_layout.addWidget(self.result_title)
        right_layout.addWidget(self.detection_list, 1)
        right_layout.addWidget(self.reco_title)
        right_layout.addWidget(self.reco_box, 1)

        content_layout.addWidget(right_panel, 1)

    def make_metric_card(self, title, value):
        card = QFrame()
        card.setObjectName("miniCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)

        title_label = QLabel(title)
        title_label.setObjectName("miniCardTitle")

        value_label = QLabel(value)
        value_label.setObjectName("miniCardValue")
        value_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        layout.addWidget(title_label)
        layout.addWidget(value_label)

        card.value_label = value_label
        return card

    def apply_styles(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #0f172a;
                color: #e5e7eb;
                font-size: 14px;
            }

            QFrame#headerCard, QFrame#card, QFrame#miniCard {
                background-color: #111827;
                border: 1px solid #1f2937;
                border-radius: 18px;
            }

            QLabel#titleLabel {
                font-size: 28px;
                font-weight: 700;
                color: #f8fafc;
            }

            QLabel#subtitleLabel {
                font-size: 13px;
                color: #94a3b8;
            }

            QLabel#statusChip {
                background-color: #172554;
                color: #93c5fd;
                border: 1px solid #1d4ed8;
                border-radius: 14px;
                padding: 10px 14px;
                font-weight: 600;
            }

            QLineEdit#input {
                background-color: #0b1220;
                border: 1px solid #334155;
                border-radius: 12px;
                padding: 10px 12px;
                color: #e5e7eb;
            }

            QLineEdit#input:focus {
                border: 1px solid #38bdf8;
            }

            QPushButton {
                background-color: #1f2937;
                border: 1px solid #334155;
                border-radius: 12px;
                padding: 10px 16px;
                font-weight: 600;
            }

            QPushButton:hover {
                background-color: #273449;
            }

            QLabel#videoBox {
                background-color: #020617;
                border: 2px dashed #334155;
                border-radius: 18px;
                color: #64748b;
                font-size: 18px;
                font-weight: 600;
            }

            QLabel#sectionTitle {
                font-size: 15px;
                font-weight: 700;
                color: #f8fafc;
                margin-top: 4px;
            }

            QLabel#miniCardTitle {
                font-size: 12px;
                color: #94a3b8;
            }

            QLabel#miniCardValue {
                font-size: 22px;
                font-weight: 700;
                color: #f8fafc;
            }

            QListWidget#listBox, QTextEdit#textBox {
                background-color: #0b1220;
                border: 1px solid #334155;
                border-radius: 14px;
                padding: 8px;
            }

            QListWidget::item {
                padding: 8px;
                margin: 4px 0;
                border-radius: 10px;
                background-color: #111827;
            }
        """)

    def backend_base(self):
        return self.backend_base_input.text().strip().rstrip("/")

    def set_status(self, text):
        self.status_chip.setText(text)

    def start_phone_live(self):
        self.capture_mode_active = False
        self.live_enabled = True

        if self.live_frame_timer is None:
            self.live_frame_timer = QTimer()
            self.live_frame_timer.timeout.connect(self.refresh_latest_live_frame)

        if self.live_result_timer is None:
            self.live_result_timer = QTimer()
            self.live_result_timer.timeout.connect(self.refresh_latest_live_result)

        self.live_frame_timer.start(250)
        self.live_result_timer.start(500)

        self.set_status("Receiving phone live detections")

    def stop_phone_live(self):
        self.live_enabled = False

        if self.live_frame_timer is not None:
            self.live_frame_timer.stop()

        if self.live_result_timer is not None:
            self.live_result_timer.stop()

        self.set_status("Phone live stopped")

    def refresh_latest_live_frame(self, force=False):
        if not self.live_enabled and not force:
            return

        try:
            response = requests.get(f"{self.backend_base()}/latest_live_frame", timeout=1)
            if response.status_code != 200 or not response.content:
                return

            pixmap = QPixmap()
            ok = pixmap.loadFromData(response.content, "JPG")
            if not ok:
                return

            scaled = pixmap.scaled(
                self.video_label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
            self.video_label.setPixmap(scaled)

        except Exception:
            pass

    def refresh_latest_live_result(self):
        if not self.live_enabled:
            return

        if self.capture_mode_active:
            return

        try:
            response = requests.get(f"{self.backend_base()}/latest_live_result", timeout=1)
            response.raise_for_status()
            data = response.json()

            detections = data.get("detections", [])

            self.score_card.value_label.setText("LIVE")
            self.decision_card.value_label.setText("--")

            if not detections:
                self.class_card.value_label.setText("No defect")
                self.conf_card.value_label.setText("--")
                self.populate_detection_list([])
                self.reco_box.setText("Source: mobile_live\n\nNo live defect detected.")
                return

            top = max(detections, key=lambda d: d.get("confidence", 0))
            self.class_card.value_label.setText(top.get("class", "--"))
            self.conf_card.value_label.setText(f'{top.get("confidence", 0):.2f}')

            self.populate_detection_list(detections)
            self.reco_box.setText("Source: mobile_live\n\nLive YOLO detections from phone stream.")
            self.set_status("Receiving phone live detections")

        except Exception:
            pass

    def refresh_latest_inspection(self):
        latest = get_latest_inspection()
        if latest is None:
            return

        latest_id = latest.get("id")
        if latest_id == self.last_seen_inspection_id:
            return

        self.last_seen_inspection_id = latest_id
        self.last_capture_display_time = time.time()
        self.capture_mode_active = True

        detections = latest.get("detections", [])
        score = latest.get("score", "--")
        decision = latest.get("decision", "--")
        recommendation = latest.get("recommendation", "")
        source = latest.get("source", "unknown")
        filename = latest.get("filename", "")

        self.score_card.value_label.setText(str(score))
        self.decision_card.value_label.setText(str(decision))

        if detections:
            top = max(detections, key=lambda d: d.get("confidence", 0))
            self.class_card.value_label.setText(top.get("class", "--"))
            self.conf_card.value_label.setText(f'{top.get("confidence", 0):.2f}')
        else:
            self.class_card.value_label.setText("No defect")
            self.conf_card.value_label.setText("--")

        self.populate_detection_list(detections)
        clean_recommendation = str(recommendation).strip('"\u201c\u201d\u00ab\u00bb')
        self.reco_box.setText(
            f"Source: {source}\n"
            f"File: {filename}\n\n"
            f"{clean_recommendation}"
        )

        self.paint_decision_badge(decision)
        self.set_status(f"Capture received from {source}")

        self.refresh_latest_live_frame(force=True)

    def populate_detection_list(self, detections):
        self.detection_list.clear()

        if not detections:
            self.detection_list.addItem(QListWidgetItem("No defect detected"))
            return

        for det in detections:
            cls_name = det.get("class", "Unknown")
            conf = det.get("confidence", 0)
            bbox = det.get("bbox", [])
            text = f"{cls_name}  •  conf={conf:.2f}  •  bbox={bbox}"
            self.detection_list.addItem(QListWidgetItem(text))

    def paint_decision_badge(self, decision):
        colors = {
            "APPROUVER": ("#052e16", "#86efac"),
            "REPARER": ("#3f2a04", "#fde68a"),
            "REVENDRE": ("#3b0764", "#d8b4fe"),
            "RECYCLER": ("#082f49", "#7dd3fc"),
            "REJETER": ("#450a0a", "#fca5a5"),
        }

        bg, fg = colors.get(decision, ("#1f2937", "#f8fafc"))
        self.decision_card.value_label.setStyleSheet(
            f"""
            QLabel {{
                background-color: {bg};
                color: {fg};
                border-radius: 12px;
                padding: 8px 12px;
                font-size: 20px;
                font-weight: 700;
            }}
            """
        )

    def closeEvent(self, event):
        self.stop_phone_live()
        self.capture_timer.stop()
        event.accept()


def main():
    app = QApplication(sys.argv)

    font = QFont("Segoe UI", 10)
    app.setFont(font)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()