import sys
import time
from pathlib import Path

from pynput import keyboard, mouse
from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QPropertyAnimation,
    QTimer,
    Qt,
    Signal,
)
from PySide6.QtGui import QIcon, QKeySequence, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QGraphicsOpacityEffect,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


# Change this value to update the version shown in the app and splash screen.
APP_VERSION = "1.0.0"
APP_AUTHOR = "xw1nger"
APP_ICON_PATH = Path(__file__).with_name("ragdollSoccerIcon.ico")

TOGGLE_KEY = keyboard.Key.f8
EXIT_KEY = keyboard.Key.f9
DELAY_BETWEEN_KEYS = 0.05

MOUSE_BUTTONS = (
    ("Lewy", mouse.Button.left),
    ("Prawy", mouse.Button.right),
    ("Środkowy", mouse.Button.middle),
    ("Boczny X1", mouse.Button.x1),
    ("Boczny X2", mouse.Button.x2),
)

ACTIONS = {
    "Ruletka": ("z", "x", "c"),
    "Rainbow": ("x", "x"),
}


class AnimatedButton(QPushButton):
    """Adds a short opacity pulse as click feedback."""

    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        effect = QGraphicsOpacityEffect(self)
        effect.setOpacity(1.0)
        self.setGraphicsEffect(effect)

        self.click_animation = QPropertyAnimation(effect, b"opacity", self)
        self.click_animation.setDuration(170)
        self.click_animation.setStartValue(0.68)
        self.click_animation.setEndValue(1.0)
        self.click_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.clicked.connect(self.animate_click)

    def animate_click(self):
        self.click_animation.stop()
        self.click_animation.start()


class LoadingScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.SplashScreen | Qt.WindowType.FramelessWindowHint
        )
        self.setFixedSize(380, 330)
        self.setWindowIcon(QIcon(str(APP_ICON_PATH)))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 26, 30, 24)
        layout.setSpacing(12)

        icon_label = QLabel()
        icon_pixmap = QPixmap(str(APP_ICON_PATH))
        if not icon_pixmap.isNull():
            icon_label.setPixmap(
                icon_pixmap.scaled(
                    112,
                    112,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_label)

        title = QLabel("COMBO STUDIO")
        title.setObjectName("loadingTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        self.loading_label = QLabel("Ładowanie programu...")
        self.loading_label.setObjectName("loadingText")
        self.loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.loading_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        layout.addWidget(self.progress)

        credits = QLabel("by " + APP_AUTHOR + "  •  v" + APP_VERSION)
        credits.setObjectName("loadingCredits")
        credits.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(credits)

        self.setStyleSheet(
            """
            LoadingScreen {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 #0b1222, stop: 0.55 #17213b, stop: 1 #30204c
                );
                border: 1px solid #485477;
                border-radius: 20px;
            }
            QLabel#loadingTitle {
                color: #f5f6ff;
                font-family: "Segoe UI";
                font-size: 22px;
                font-weight: 800;
                letter-spacing: 2px;
            }
            QLabel#loadingText {
                color: #9eaccb;
                font-family: "Segoe UI";
                font-size: 12px;
            }
            QLabel#loadingCredits {
                color: #6de6d1;
                font-family: "Segoe UI";
                font-size: 11px;
                font-weight: 700;
            }
            QProgressBar {
                background: #10182b;
                border: 1px solid #354264;
                border-radius: 5px;
                height: 9px;
            }
            QProgressBar::chunk {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #55dfc2, stop: 1 #9a7cff
                );
                border-radius: 4px;
            }
            """
        )

        self.progress_timer = QTimer(self)
        self.progress_timer.timeout.connect(self.advance_progress)
        self.progress_timer.start(18)

    def advance_progress(self):
        value = min(self.progress.value() + 3, 100)
        self.progress.setValue(value)
        if value == 100:
            self.progress_timer.stop()


def normalize_key_name(name):
    name = name.lower()
    aliases = {
        "cmd": "win",
        "control": "ctrl",
        "esc": "esc",
        "escape": "esc",
        "return": "enter",
    }
    return aliases.get(name, name)


def key_name(key):
    if isinstance(key, str):
        return normalize_key_name(key)
    if isinstance(key, keyboard.KeyCode):
        return key.char.lower() if key.char else None

    name = key.name
    for modifier in ("ctrl", "alt", "shift", "cmd"):
        if name.startswith(modifier + "_"):
            return normalize_key_name(modifier)
    return normalize_key_name(name)


class BinderWindow(QMainWindow):
    status_changed = Signal(str)
    close_requested = Signal()
    toggle_requested = Signal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Trick Binder by xw1nger")
        self.setMinimumSize(560, 600)
        self.resize(660, 820)
        icon = QIcon(str(APP_ICON_PATH))
        self.setWindowIcon(icon)
        QApplication.instance().setWindowIcon(icon)

        self.action_widgets = {}
        self.action_triggers = {}
        self.pressed_keys = set()
        self.enabled = False
        self.listeners_started = False
        self.capture_action = None
        self.mouse_listener = None
        self.keyboard_listener = None
        self.keyboard_controller = keyboard.Controller()

        central_widget = QWidget()
        central_widget.setObjectName("root")
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(16)

        eyebrow = QLabel("RAGDOLL SOCCER - TRICKSHOT BINDER")
        eyebrow.setObjectName("eyebrow")
        layout.addWidget(eyebrow)

        title = QLabel("Combo Studio")
        title.setObjectName("appTitle")
        layout.addWidget(title)

        subtitle = QLabel("Przypisz wyzwalacze i uruchamiaj swoje sekwencje.")
        subtitle.setObjectName("subtitle")
        layout.addWidget(subtitle)

        credits = QLabel("by " + APP_AUTHOR + "  •  v" + APP_VERSION)
        credits.setObjectName("credits")
        layout.addWidget(credits)

        help_card = QLabel(
            "Każda akcja wymaga innego wyzwalacza.  "
            "Mysz: 1 lewy  ·  2 prawy  ·  3 środkowy  ·  "
            "4 boczny X1  ·  5 boczny X2"
        )
        help_card.setObjectName("helpCard")
        help_card.setWordWrap(True)
        layout.addWidget(help_card)

        for action_name in ACTIONS:
            layout.addWidget(self.create_action_group(action_name))

        self.status_label = QLabel("Binder wyłączony. Kliknij RUN, aby go uruchomić.")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)
        self.start_button = AnimatedButton("RUN")
        self.start_button.setObjectName("primaryButton")
        self.start_button.setProperty("active", False)
        self.start_button.clicked.connect(self.toggle_binder)
        buttons_layout.addWidget(self.start_button)

        stop_button = AnimatedButton("Zamknij")
        stop_button.setObjectName("secondaryButton")
        stop_button.clicked.connect(self.close)
        buttons_layout.addWidget(stop_button)
        layout.addLayout(buttons_layout)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        scroll_area.setWidget(central_widget)
        self.setCentralWidget(scroll_area)
        self.setStyleSheet(
            """
            QMainWindow {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 #090e1b, stop: 0.52 #111a31, stop: 1 #21143b
                );
            }
            QWidget#root {
                background: transparent;
                color: #edf2ff;
                font-family: "Segoe UI";
            }
            QScrollArea { background: transparent; border: 0; }
            QScrollBar:vertical {
                background: rgba(15, 22, 38, 150);
                width: 10px;
                margin: 4px 2px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #465477;
                min-height: 28px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical:hover { background: #7282ad; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0;
            }
            QLabel#eyebrow {
                color: #6de6d1;
                font-size: 10px;
                font-weight: 800;
                letter-spacing: 2px;
            }
            QLabel#appTitle {
                color: #f7f8ff;
                font-size: 30px;
                font-weight: 800;
            }
            QLabel#subtitle {
                color: #a7b3d1;
                font-size: 13px;
                padding-bottom: 2px;
            }
            QLabel#credits {
                color: #6de6d1;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 1px;
            }
            QLabel#helpCard {
                color: #c4cce1;
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 rgba(43, 62, 95, 190),
                    stop: 1 rgba(40, 35, 75, 190)
                );
                border: 1px solid #354264;
                border-radius: 12px;
                padding: 12px 14px;
                font-size: 11px;
            }
            QGroupBox {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 rgba(24, 34, 57, 245),
                    stop: 1 rgba(25, 24, 51, 245)
                );
                border: 1px solid #354160;
                border-radius: 16px;
                margin-top: 0;
                padding: 15px;
            }
            QGroupBox#rouletteCard { border-left: 3px solid #9a7cff; }
            QGroupBox#rainbowCard { border-left: 3px solid #55dfc2; }
            QLabel#actionNumber {
                color: #101426;
                background: #9a7cff;
                border-radius: 10px;
                min-width: 28px;
                max-width: 28px;
                min-height: 28px;
                max-height: 28px;
                qproperty-alignment: AlignCenter;
                font-size: 11px;
                font-weight: 800;
            }
            QLabel#actionNumber[rainbow="true"] { background: #55dfc2; }
            QLabel#actionTitle {
                color: #f2f4ff;
                font-size: 16px;
                font-weight: 700;
            }
            QLabel#actionDescription {
                color: #9daac7;
                font-size: 11px;
            }
            QLabel#sequenceBadge {
                color: #e8e4ff;
                background: rgba(130, 105, 220, 55);
                border: 1px solid rgba(160, 140, 245, 100);
                border-radius: 9px;
                padding: 7px 10px;
                font-family: Consolas;
                font-size: 12px;
                font-weight: 700;
            }
            QLabel#rainbowSequence {
                color: #b7ffef;
                background: rgba(49, 175, 150, 45);
                border: 1px solid rgba(85, 223, 194, 100);
            }
            QLabel#fieldLabel {
                color: #8f9dbb;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 1px;
            }
            QComboBox {
                color: #edf2ff;
                background: #111a2d;
                border: 1px solid #3a4767;
                border-radius: 9px;
                padding: 9px 11px;
                min-height: 18px;
            }
            QComboBox:hover { border: 1px solid #8170dc; }
            QComboBox::drop-down { border: 0; width: 26px; }
            QComboBox QAbstractItemView {
                color: #edf2ff;
                background: #141d32;
                selection-background-color: #55489a;
                border: 1px solid #3a4767;
            }
            QLabel#keyPreview {
                color: #c9d4ef;
                background: #111a2d;
                border: 1px solid #3a4767;
                border-radius: 9px;
                padding: 9px 11px;
                min-width: 75px;
                font-weight: 700;
            }
            QPushButton {
                color: #f4f6ff;
                background: #28334f;
                border: 1px solid #465477;
                border-radius: 9px;
                padding: 10px 13px;
                font-weight: 700;
            }
            QPushButton:hover { background: #354363; border-color: #7888b3; }
            QPushButton:pressed { background: #202a42; }
            QPushButton:disabled {
                color: #92a0bc;
                background: #273149;
                border-color: #35415c;
            }
            QPushButton#primaryButton {
                color: #101426;
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #6de6d1, stop: 1 #a18bff
                );
                border: 0;
                min-height: 20px;
                padding: 11px 18px;
            }
            QPushButton#primaryButton:hover {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #8af3df, stop: 1 #b9a9ff
                );
            }
            QPushButton#primaryButton[active="true"] {
                color: #fff4f4;
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #ff6b78, stop: 1 #d94d82
                );
            }
            QPushButton#primaryButton[active="true"]:hover {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #ff8791, stop: 1 #eb6595
                );
            }
            QPushButton#secondaryButton {
                background: rgba(39, 49, 73, 180);
                min-height: 20px;
                padding: 11px 18px;
            }
            QLabel#statusLabel {
                color: #b9c5df;
                background: rgba(14, 21, 37, 190);
                border: 1px solid #303d5c;
                border-radius: 10px;
                padding: 10px 12px;
                font-size: 11px;
            }
            """
        )
        self.status_changed.connect(self.status_label.setText)
        self.close_requested.connect(self.close)
        self.toggle_requested.connect(self.toggle_binder)
        QApplication.instance().installEventFilter(self)

    def create_action_group(self, action_name):
        group = QGroupBox()
        group.setObjectName(
            "rouletteCard" if action_name == "Ruletka" else "rainbowCard"
        )
        layout = QVBoxLayout(group)
        layout.setContentsMargins(4, 3, 4, 3)
        layout.setSpacing(11)

        header = QHBoxLayout()
        number = QLabel("01" if action_name == "Ruletka" else "02")
        number.setObjectName("actionNumber")
        if action_name == "Rainbow":
            number.setProperty("rainbow", True)
        header.addWidget(number)

        title_column = QVBoxLayout()
        title = QLabel(action_name)
        title.setObjectName("actionTitle")
        description = QLabel(
            "Trzy kolejne naciśnięcia" if action_name == "Ruletka"
            else "Podwójne naciśnięcie"
        )
        description.setObjectName("actionDescription")
        title_column.addWidget(title)
        title_column.addWidget(description)
        header.addLayout(title_column)
        header.addStretch()

        sequence = QLabel(
            "Z  →  X  →  C" if action_name == "Ruletka" else "X  →  X"
        )
        sequence.setObjectName(
            "sequenceBadge" if action_name == "Ruletka" else "rainbowSequence"
        )
        header.addWidget(sequence)
        layout.addLayout(header)

        device_label = QLabel("TYP WYZWALACZA")
        device_label.setObjectName("fieldLabel")
        layout.addWidget(device_label)

        device_combo = QComboBox()
        device_combo.addItem("Przycisk myszy", "mouse")
        device_combo.addItem("Klawisz klawiatury", "keyboard")
        layout.addWidget(device_combo)

        mouse_label = QLabel("PRZYCISK MYSZY")
        mouse_label.setObjectName("fieldLabel")
        layout.addWidget(mouse_label)
        mouse_combo = QComboBox()
        for button_name, button in MOUSE_BUTTONS:
            mouse_combo.addItem(button_name, button)
        layout.addWidget(mouse_combo)

        key_layout = QHBoxLayout()
        key_label = QLabel("Nie ustawiono")
        key_label.setObjectName("keyPreview")
        key_button = AnimatedButton("Naciśnij, aby ustawić klawisz")
        key_button.setObjectName("captureButton")
        key_button.setMinimumWidth(220)
        key_button.clicked.connect(
            lambda checked=False, name=action_name: self.begin_key_capture(name)
        )
        key_layout.addWidget(key_label)
        key_layout.addWidget(key_button)
        layout.addLayout(key_layout)

        self.action_widgets[action_name] = {
            "device": device_combo,
            "mouse": mouse_combo,
            "mouse_label": mouse_label,
            "key_label": key_label,
            "key_button": key_button,
            "key": None,
        }
        device_combo.currentIndexChanged.connect(
            lambda index, name=action_name: self.refresh_trigger_widgets(name)
        )
        self.refresh_trigger_widgets(action_name)
        return group

    def refresh_trigger_widgets(self, action_name):
        widgets = self.action_widgets[action_name]
        is_mouse = widgets["device"].currentData() == "mouse"
        widgets["mouse"].setVisible(is_mouse)
        widgets["mouse_label"].setVisible(is_mouse)
        widgets["key_label"].setVisible(not is_mouse)
        widgets["key_button"].setVisible(not is_mouse)

    def begin_key_capture(self, action_name):
        self.capture_action = action_name
        self.action_widgets[action_name]["key_label"].setText(
            "Naciśnij dowolny klawisz..."
        )
        self.status_label.setText(
            "Oczekiwanie na klawisz dla akcji " + action_name + "."
        )
        self.activateWindow()

    def eventFilter(self, watched, event):
        # Catch the next key press anywhere in the app while a key is being assigned.
        if self.capture_action is None or event.type() != QEvent.Type.KeyPress:
            return super().eventFilter(watched, event)
        key_text = event.text()
        if len(key_text) == 1 and key_text.isprintable() and key_text != " ":
            name = key_text.lower()
        else:
            name = normalize_key_name(
                QKeySequence(event.key()).toString().strip()
            )

        if not name or name in ("f8", "f9"):
            QMessageBox.warning(
                self, "Nieprawidłowy klawisz", "F8 i F9 są zarezerwowane."
            )
            return True

        widgets = self.action_widgets[self.capture_action]
        widgets["key"] = name
        widgets["key_label"].setText(name)
        self.status_label.setText("Ustawiono klawisz: " + name)
        self.capture_action = None
        return True

    def toggle_binder(self):
        if not self.listeners_started:
            if not self.start_binder():
                return
            self.listeners_started = True
        self.set_binder_enabled(not self.enabled)

    def set_binder_enabled(self, enabled):
        self.enabled = enabled
        self.start_button.setText("STOP" if enabled else "RUN")
        self.start_button.setProperty("active", enabled)
        self.start_button.style().unpolish(self.start_button)
        self.start_button.style().polish(self.start_button)
        self.status_label.setText(
            "Binder działa. F8 lub STOP wyłącza działanie."
            if enabled
            else "Binder wstrzymany. F8 lub RUN wznawia działanie."
        )

    def start_binder(self):
        triggers = {}
        used_triggers = set()

        for action_name, widgets in self.action_widgets.items():
            device = widgets["device"].currentData()
            if device == "mouse":
                trigger = ("mouse", widgets["mouse"].currentData())
            else:
                key = widgets["key"]
                if key is None:
                    QMessageBox.warning(
                        self,
                        "Brak klawisza",
                        "Ustaw klawisz klawiatury dla akcji " + action_name + ".",
                    )
                    return
                trigger = ("keyboard", key)

            if trigger in used_triggers:
                QMessageBox.warning(
                    self,
                    "Powielony wyzwalacz",
                    "Każda akcja musi mieć inny przycisk lub klawisz.",
                )
                return
            used_triggers.add(trigger)
            triggers[action_name] = trigger

        self.action_triggers = triggers
        self.mouse_listener = mouse.Listener(on_click=self.on_mouse_click)
        self.keyboard_listener = keyboard.Listener(
            on_press=self.on_key_press,
            on_release=self.on_key_release,
        )
        self.mouse_listener.start()
        self.keyboard_listener.start()

        return True

    def run_action(self, action_name):
        # Press and release each key separately to produce a sequence, not a chord.
        keys = ACTIONS[action_name]
        for index, key in enumerate(keys):
            self.keyboard_controller.press(key)
            self.keyboard_controller.release(key)
            if index + 1 < len(keys):
                time.sleep(DELAY_BETWEEN_KEYS)

    def on_mouse_click(self, x, y, button, pressed):
        if not pressed or not self.enabled:
            return

        for action_name, (device, trigger) in self.action_triggers.items():
            if device == "mouse" and button == trigger:
                self.run_action(action_name)
                return

    def on_key_press(self, key):
        if key == TOGGLE_KEY:
            self.toggle_requested.emit()
            return
        if key == EXIT_KEY:
            self.status_changed.emit("Zamykanie programu...")
            self.close_requested.emit()
            return False

        # pynput callbacks run outside Qt's UI thread; GUI updates use signals below.
        name = key_name(key)
        if name is None or name in self.pressed_keys:
            return
        self.pressed_keys.add(name)
        if not self.enabled:
            return

        for action_name, (device, trigger) in self.action_triggers.items():
            if device == "keyboard" and name == trigger:
                self.run_action(action_name)
                return

    def on_key_release(self, key):
        name = key_name(key)
        if name is not None:
            self.pressed_keys.discard(name)

    def closeEvent(self, event):
        if self.mouse_listener is not None:
            self.mouse_listener.stop()
        if self.keyboard_listener is not None:
            self.keyboard_listener.stop()
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(APP_ICON_PATH)))
    window = BinderWindow()
    splash = LoadingScreen()
    screen = app.primaryScreen()
    if screen is not None:
        splash.move(screen.availableGeometry().center() - splash.rect().center())
    splash.show()

    def show_main_window():
        splash.close()
        window.show()

    QTimer.singleShot(900, show_main_window)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
