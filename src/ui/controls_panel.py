from PyQt5.QtCore import pyqtSignal, Qt, QTimer
from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QSlider,
    QPushButton,
    QGroupBox,
)
from ..utils import config


class ControlsPanel(QWidget):
    """
    Panneau de contrôle principal (feux, parking, événements).

    Expose des signaux simples pour que la fenêtre principale puisse
    connecter directement la logique du `Node` :
    - green_changed(int)      -> Node.set_green
    - parking_toggled(bool)   -> Node.set_parking
    - trigger_accident()      -> MainWindow._on_accident_triggered
    - trigger_ambulance()     -> MainWindow._on_ambulance_detected
    """

    green_changed = pyqtSignal(int)
    parking_toggled = pyqtSignal(bool)
    trigger_accident = pyqtSignal()
    trigger_ambulance = pyqtSignal()
    bus_priority_toggled = pyqtSignal(bool)
    red_infraction_changed = pyqtSignal(float)

    def __init__(self):
        super().__init__()

        # cycle théorique vert+rouge pour afficher 2 sliders cohérents
        self._cycle_total = 120
        self._updating_sliders = False  # évite les boucles de signaux

        self._build_styles()
        self._build_layout()

    # ------------------------------------------------------------------
    # Construction UI
    # ------------------------------------------------------------------
    def _build_styles(self) -> None:
        self.setStyleSheet(
            """
            QWidget#ControlsRoot {
                background-color: #1E1E1E;
            }
            QGroupBox {
                border: 1px solid #37474F;
                border-radius: 8px;
                margin-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
                color: #B0BEC5;
                font-weight: bold;
            }
            QLabel {
                color: #ECEFF1;
            }
            QPushButton {
                background-color: #1565C0;
                color: #FFFFFF;
                padding: 6px 12px;
                border-radius: 8px;
                border: none;
            }
            QPushButton:hover {
                background-color: #1E88E5;
            }
            QPushButton:pressed {
                background-color: #0D47A1;
            }
            QSlider::groove:horizontal {
                border: 1px solid #263238;
                height: 8px;
                background: #2A2A2A;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #42A5F5;
                border: 1px solid #1976D2;
                width: 18px;
                margin: -6px 0;
                border-radius: 9px;
            }
            """
        )

    def _build_layout(self) -> None:
        self.setObjectName("ControlsRoot")

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(10)

        # --- Groupe Feux de circulation ---
        lights_group = QGroupBox("Feux tricolores")
        lights_layout = QVBoxLayout()
        lights_group.setLayout(lights_layout)

        # Infos de durée
        self.lbl_cycle = QLabel(f"Cycle: {self._cycle_total}s")
        self.lbl_green = QLabel("Vert: 30s")
        self.lbl_red = QLabel(f"Rouge: {self._cycle_total - 30}s")
        self.lbl_cycle.setStyleSheet("color: #90A4AE;")
        chip_row = QHBoxLayout()
        chip_row.addWidget(self.lbl_green)
        chip_row.addWidget(self.lbl_red)
        chip_row.addStretch(1)

        lights_layout.addWidget(self.lbl_cycle)

        row_lights = QHBoxLayout()

        # Slider vert
        col_green = QVBoxLayout()
        title_green = QLabel("Feu vert")
        title_green.setStyleSheet("color: #81C784; font-weight: bold;")
        col_green.addWidget(title_green)

        self.green_slider = QSlider(Qt.Horizontal)
        self.green_slider.setMinimum(config.ai.green_min)
        self.green_slider.setMaximum(min(config.ai.green_max, self._cycle_total - config.ai.green_min))
        self.green_slider.setValue(30)
        self.green_slider.setTickPosition(QSlider.TicksBelow)
        self.green_slider.setTickInterval(10)
        self.green_slider.setToolTip("Durée du feu vert en secondes")
        self.green_slider.valueChanged.connect(self._on_green_changed_from_ui)

        col_green.addWidget(self.green_slider)
        col_green.addWidget(self.lbl_green)

        # Slider rouge (dérivé du cycle total)
        col_red = QVBoxLayout()
        title_red = QLabel("Feu rouge")
        title_red.setStyleSheet("color: #EF9A9A; font-weight: bold;")
        col_red.addWidget(title_red)

        self.red_slider = QSlider(Qt.Horizontal)
        self.red_slider.setMinimum(config.ai.green_min)
        self.red_slider.setMaximum(self._cycle_total - config.ai.green_min)
        self.red_slider.setValue(self._cycle_total - 30)
        self.red_slider.setTickPosition(QSlider.TicksBelow)
        self.red_slider.setTickInterval(10)
        self.red_slider.setToolTip("Durée du feu rouge (calculée)")
        self.red_slider.valueChanged.connect(self._on_red_changed_from_ui)

        col_red.addWidget(self.red_slider)
        col_red.addWidget(self.lbl_red)

        row_lights.addLayout(col_green)
        row_lights.addLayout(col_red)
        lights_layout.addLayout(row_lights)
        lights_layout.addLayout(chip_row)

        main_layout.addWidget(lights_group)

        # --- Groupe Parking ---
        parking_group = QGroupBox("Parking")
        parking_layout = QVBoxLayout()
        parking_group.setLayout(parking_layout)

        self.lbl_parking_state = QLabel("Parking: OUVERT")
        self.lbl_parking_state.setStyleSheet("color: #81C784; font-weight: bold;")

        self.btn_parking = QPushButton("🅿 Basculer parking")
        self.btn_parking.setCheckable(True)
        self.btn_parking.setChecked(True)
        self.btn_parking.setToolTip("Ouvrir/Fermer le parking")
        self.btn_parking.toggled.connect(self._on_parking_toggled)

        parking_layout.addWidget(self.lbl_parking_state)
        parking_layout.addWidget(self.btn_parking)

        main_layout.addWidget(parking_group)

        # --- Groupe Événements ---
        events_group = QGroupBox("Événements")
        events_layout = QHBoxLayout()
        events_group.setLayout(events_layout)

        self.btn_accident = QPushButton("🚨 Accident")
        self.btn_accident.setStyleSheet(
            "background-color: #C62828; color: white; border-radius: 8px; padding: 6px 14px;"
        )
        self.btn_accident.setToolTip("Simuler un accident visible sur la carte")
        self.btn_accident.clicked.connect(
            lambda: self._flash_button(self.btn_accident, "#FF5252")
        )
        self.btn_accident.clicked.connect(self.trigger_accident.emit)

        self.btn_ambulance = QPushButton("🚑 Ambulance")
        self.btn_ambulance.setStyleSheet(
            "background-color: #00897B; color: white; border-radius: 8px; padding: 6px 14px;"
        )
        self.btn_ambulance.setToolTip("Déclencher une alerte ambulance")
        self.btn_ambulance.clicked.connect(
            lambda: self._flash_button(self.btn_ambulance, "#26A69A")
        )
        self.btn_ambulance.clicked.connect(self.trigger_ambulance.emit)

        events_layout.addWidget(self.btn_accident)
        events_layout.addWidget(self.btn_ambulance)

        main_layout.addWidget(events_group)

        rules_group = QGroupBox("Règles de circulation")
        rules_layout = QVBoxLayout()
        rules_group.setLayout(rules_layout)

        row_bus = QHBoxLayout()
        self.lbl_bus = QLabel("Priorité bus: DÉSACTIVÉE")
        self.lbl_bus.setStyleSheet("color: #90A4AE; font-weight: bold;")
        self.btn_bus = QPushButton("🚌 Priorité bus")
        self.btn_bus.setCheckable(True)
        self.btn_bus.setToolTip("Activer la priorité bus")
        self.btn_bus.toggled.connect(self._on_bus_priority_toggled)
        row_bus.addWidget(self.lbl_bus)
        row_bus.addStretch(1)
        row_bus.addWidget(self.btn_bus)

        row_inf = QHBoxLayout()
        self.lbl_infraction = QLabel("Infraction rouge: 0%")
        self.infraction_slider = QSlider(Qt.Horizontal)
        self.infraction_slider.setMinimum(0)
        self.infraction_slider.setMaximum(20)
        self.infraction_slider.setValue(0)
        self.infraction_slider.setTickPosition(QSlider.TicksBelow)
        self.infraction_slider.setTickInterval(5)
        self.infraction_slider.setToolTip("Probabilité d'infraction au rouge")
        self.infraction_slider.valueChanged.connect(self._on_infraction_changed_from_ui)
        row_inf.addWidget(self.lbl_infraction)
        row_inf.addStretch(1)
        row_inf.addWidget(self.infraction_slider)

        rules_layout.addLayout(row_bus)
        rules_layout.addLayout(row_inf)
        main_layout.addWidget(rules_group)
        main_layout.addStretch(1)

        # initial refresh
        self._refresh_light_labels()

    # ------------------------------------------------------------------
    # Slots internes
    # ------------------------------------------------------------------
    def _on_green_changed_from_ui(self, value: int) -> None:
        if self._updating_sliders:
            return
        self._updating_sliders = True
        try:
            # On impose la somme verte+rouge = cycle_total
            red = max(self.red_slider.minimum(), self._cycle_total - value)
            self.red_slider.setValue(red)
            self._refresh_light_labels()
        finally:
            self._updating_sliders = False

        # Signale la nouvelle durée verte au Node
        self.green_changed.emit(int(value))

    def _on_red_changed_from_ui(self, value: int) -> None:
        if self._updating_sliders:
            return
        self._updating_sliders = True
        try:
            green = max(self.green_slider.minimum(), self._cycle_total - value)
            # clamp par rapport au max du slider vert
            green = min(green, self.green_slider.maximum())
            self.green_slider.setValue(green)
            self._refresh_light_labels()
        finally:
            self._updating_sliders = False

        # On émet toujours la durée verte vers le backend
        self.green_changed.emit(int(self.green_slider.value()))

    def _on_parking_toggled(self, checked: bool) -> None:
        if checked:
            self.lbl_parking_state.setText("Parking: OUVERT")
            self.lbl_parking_state.setStyleSheet("color: #81C784; font-weight: bold;")
        else:
            self.lbl_parking_state.setText("Parking: FERMÉ")
            self.lbl_parking_state.setStyleSheet("color: #EF9A9A; font-weight: bold;")
        self.parking_toggled.emit(bool(checked))

    def _on_bus_priority_toggled(self, checked: bool) -> None:
        if checked:
            self.lbl_bus.setText("Priorité bus: ACTIVÉE")
            self.lbl_bus.setStyleSheet("color: #80DEEA; font-weight: bold;")
        else:
            self.lbl_bus.setText("Priorité bus: DÉSACTIVÉE")
            self.lbl_bus.setStyleSheet("color: #90A4AE; font-weight: bold;")
        self.bus_priority_toggled.emit(bool(checked))

    def _on_infraction_changed_from_ui(self, value: int) -> None:
        self.lbl_infraction.setText(f"Infraction rouge: {int(value)}%")
        self.red_infraction_changed.emit(float(value) / 100.0)

    # ------------------------------------------------------------------
    # Helpers visuels
    # ------------------------------------------------------------------
    def _refresh_light_labels(self) -> None:
        green = int(self.green_slider.value())
        red = max(0, self._cycle_total - green)
        self.lbl_green.setText(f"Vert: {green}s")
        self.lbl_red.setText(f"Rouge: {red}s")

    def _flash_button(self, button: QPushButton, color: str, duration: int = 350) -> None:
        """Petit flash de couleur pour retour visuel sur un événement."""
        original = button.styleSheet()
        button.setStyleSheet(f"background-color: {color}; color: white; border-radius: 8px; padding: 6px 14px;")
        QTimer.singleShot(duration, lambda: button.setStyleSheet(original))

    # ------------------------------------------------------------------
    # API externe (utilisée éventuellement par MainWindow / Node)
    # ------------------------------------------------------------------
    def set_green(self, v: int) -> None:
        """Permet de synchroniser le slider vert avec une valeur du backend."""
        v = max(self.green_slider.minimum(), min(self.green_slider.maximum(), v))
        self.green_slider.setValue(v)
        # le slot mettra automatiquement à jour le rouge + labels

    def set_parking(self, open_flag: bool) -> None:
        self.btn_parking.setChecked(open_flag)
