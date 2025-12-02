from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPalette, QColor, QPainter, QBrush, QPen
from PyQt5.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QTabWidget, QSplitter, QSizePolicy, QScrollArea, QFrame

from .dashboard import Dashboard
from .controls_panel import ControlsPanel
from .chat_panel import ChatPanel
from .popups import show_ambulance_alert, show_accident_alert
from ..utils import config, helpers


# =======================  TRAFFIC MAP  ======================= #

import math
from .traffic_render import TrafficRenderer


class TrafficMap(QWidget):
    CAR_COLOR = QColor(80, 160, 255)
    BUS_COLOR = QColor(255, 140, 0)
    ACCIDENT_COLOR = QColor(255, 60, 60)
    AMBULANCE_COLOR = QColor(255, 255, 0)
    ROAD_COLOR = QColor(50, 50, 50)
    LINE_COLOR = QColor(200, 200, 200)
    BG_COLOR = QColor(30, 30, 30)

    def __init__(self):
        """
        Widget de carte trafic.

        - Dessine un petit plan de ville stylisé (avenues, carrefour, parking).
        - Affiche voitures, bus, accidents, ambulance.
        - Supporte un zoom simple à la molette.
        """
        super().__init__()
        self.state = {
            "vehicles": [],
            "accidents": [],
            "parking": {"occupied": 0, "capacity": 0},
        }
        self._active_ambulance = False
        self._zoom = 1.0
        self._pan_x = 0.0
        self._pan_y = 0.0
        self._dragging = False
        self._drag_start = None

        self._prev_positions = {}
        self._curr_positions = {}
        self._anim_progress = 1.0
        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(16)
        self._anim_timer.timeout.connect(self._advance_anim)
        self.setMinimumHeight(320)
        self._renderer = TrafficRenderer()

    def update_state(self, state: dict, ambulance=False):
        self._active_ambulance = ambulance
        self.state = state
        next_positions = {v.get("id"): (float(v.get("x", 0)), float(v.get("y", 0))) for v in state.get("vehicles", [])}
        # initialize prev if empty
        if not self._curr_positions:
            self._prev_positions = dict(next_positions)
        else:
            # keep previous as last curr
            self._prev_positions = dict(self._curr_positions)
        self._curr_positions = next_positions
        self._anim_progress = 0.0
        if not self._anim_timer.isActive():
            self._anim_timer.start()
        self.update()

    def _advance_anim(self):
        self._anim_progress = min(1.0, self._anim_progress + 0.08)
        if self._anim_progress >= 1.0:
            self._anim_timer.stop()
        self.update()

    # zoom à la molette
    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta > 0:
            self._zoom *= 1.1
        else:
            self._zoom /= 1.1
        self._zoom = max(0.5, min(2.5, self._zoom))
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._drag_start = event.pos()

    def mouseMoveEvent(self, event):
        if self._dragging and self._drag_start is not None:
            dx = event.x() - self._drag_start.x()
            dy = event.y() - self._drag_start.y()
            self._pan_x += dx
            self._pan_y += dy
            self._drag_start = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._dragging = False
            self._drag_start = None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        painter.translate(w / 2, h / 2)
        painter.scale(self._zoom, self._zoom)
        painter.translate(-w / 2, -h / 2)
        painter.translate(self._pan_x, self._pan_y)
        painter.fillRect(0, 0, w, h, self.BG_COLOR)
        self._renderer.draw_sky(painter, w, h, helpers.now_ts())
        self._renderer.draw_city_background(painter, w, h)

        painter.setBrush(QBrush(self.ROAD_COLOR))
        painter.setPen(Qt.NoPen)
        h_lanes = [int(h * 0.25), int(h * 0.5), int(h * 0.75)]
        road_height = 46
        for cy in h_lanes:
            painter.fillRect(0, cy - road_height // 2, w, road_height, self.ROAD_COLOR)
        v_lanes = [int(w * 0.2), int(w * 0.5), int(w * 0.8)]
        road_width = 46
        for cx in v_lanes:
            painter.fillRect(cx - road_width // 2, 0, road_width, h, self.ROAD_COLOR)
        self._renderer.draw_sidewalks(painter, h_lanes, v_lanes, road_width, road_height, w, h)
        pen_lane = QPen(self.LINE_COLOR, 1, Qt.DashLine)
        painter.setPen(pen_lane)
        for cy in h_lanes:
            painter.drawLine(0, cy, w, cy)
        for cx in v_lanes:
            painter.drawLine(cx, 0, cx, h)
        self._renderer.draw_road_glow(painter, h_lanes, v_lanes, w, h)

        painter.setBrush(QBrush(QColor(70, 70, 70)))
        painter.setPen(QPen(QColor(120, 120, 120), 1))
        center_x, center_y = v_lanes[1], h_lanes[1]
        painter.drawEllipse(center_x - 18, center_y - 18, 36, 36)
        self._renderer.draw_landmarks(painter, center_x, center_y)

        painter.setBrush(QBrush(QColor(220, 220, 220)))
        painter.setPen(Qt.NoPen)
        cross_w, cross_h = 28, 6
        painter.drawRect(center_x - cross_w // 2, center_y - road_height, cross_w, cross_h)
        painter.drawRect(center_x - cross_w // 2, center_y + road_height - cross_h, cross_w, cross_h)
        painter.drawRect(center_x - road_width, center_y - cross_h // 2, cross_h, cross_w)
        painter.drawRect(center_x + road_width - cross_h, center_y - cross_h // 2, cross_h, cross_w)

        inter = (self.state.get("intersections", [{}]) or [{}])[0]
        h_green = bool(inter.get("h_green", True))
        v_green = bool(inter.get("v_green", False))
        amber = bool(inter.get("amber", False))
        remaining = int(inter.get("remaining", 0))
        c_h = QColor(255, 193, 7) if amber else (QColor(34, 197, 94) if h_green else QColor(239, 83, 80))
        c_v = QColor(255, 193, 7) if amber else (QColor(34, 197, 94) if v_green else QColor(239, 83, 80))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(c_h))
        painter.drawEllipse(center_x - road_width - 20, center_y - 6, 12, 12)
        painter.setBrush(QBrush(c_v))
        painter.drawEllipse(center_x - 6, center_y - road_height - 20, 12, 12)
        self._renderer.draw_light_glow(painter, center_x - road_width - 14, center_y, c_h, remaining)
        self._renderer.draw_light_glow(painter, center_x, center_y - road_height - 14, c_v, remaining)
        self._renderer.draw_stop_lines(painter, center_x, center_y, road_width, road_height)

        parking_w, parking_h = int(w * 0.18), int(h * 0.18)
        parking_x, parking_y = w - parking_w - 20, h - parking_h - 20
        painter.setBrush(QBrush(QColor(30, 70, 90)))
        painter.setPen(QPen(QColor(100, 160, 200), 1))
        painter.drawRoundedRect(parking_x, parking_y, parking_w, parking_h, 6, 6)
        painter.setPen(QPen(QColor(200, 200, 200)))
        painter.drawText(parking_x + 8, parking_y + 18, "P")
        parking = self.state.get("parking", {})
        cap = max(1, parking.get("capacity", 0))
        occ = parking.get("occupied", 0)
        ratio = max(0.0, min(1.0, occ / cap))
        bar_margin = 10
        bar_w = parking_w - 2 * bar_margin
        bar_h = 10
        bar_x = parking_x + bar_margin
        bar_y = parking_y + parking_h - bar_margin - bar_h
        painter.setBrush(QBrush(QColor(25, 40, 50)))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(bar_x, bar_y, bar_w, bar_h, 4, 4)
        painter.setBrush(QBrush(QColor(129, 199, 132)))
        painter.drawRoundedRect(bar_x, bar_y, int(bar_w * ratio), bar_h, 4, 4)

        painter.setPen(Qt.NoPen)
        for v in self.state.get("vehicles", []):
            vid = v.get("id")
            kind = v.get("k", "car")
            cx, cy = self._curr_positions.get(vid, (float(v.get("x", 0)), float(v.get("y", 0))))
            px, py = self._prev_positions.get(vid, (cx, cy))
            t = self._anim_progress
            x = px + (cx - px) * t
            y = py + (cy - py) * t
            nearest_h = min(h_lanes, key=lambda yy: abs(yy - y))
            nearest_v = min(v_lanes, key=lambda xx: abs(xx - x))
            dh = abs(nearest_h - y)
            dv = abs(nearest_v - x)
            if dh < dv:
                y = nearest_h - 6
                horizontal = True
            else:
                x = nearest_v - 4
                horizontal = False
            speed = float(v.get("s", 0.0))
            sp = max(0.0, min(1.0, speed / 5.0))
            if kind == "bus":
                painter.setBrush(QBrush(self.BUS_COLOR))
                if horizontal:
                    painter.drawRoundedRect(int(x) - 10, int(y) - 5, 30, 12, 3, 3)
                else:
                    painter.drawRoundedRect(int(x) - 6, int(y) - 10, 12, 30, 3, 3)
            else:
                c = QColor(int(60 + 140 * sp), int(140 + 60 * sp), int(255))
                painter.setBrush(QBrush(c))
                if horizontal:
                    painter.drawRoundedRect(int(x) - 6, int(y) - 3, 16, 8, 3, 3)
                else:
                    painter.drawRoundedRect(int(x) - 4, int(y) - 6, 8, 16, 3, 3)
            self._renderer.draw_vehicle_shadow(painter, x, y)
            dx = (cx - px)
            dy = (cy - py)
            factor = 0.8
            if horizontal and not h_green:
                factor = 0.2
            if not horizontal and not v_green:
                factor = 0.2
            dx *= factor
            dy *= factor
            self._renderer.draw_vehicle_overlay(painter, x, y, dx, dy, speed)

        for a in self.state.get("accidents", []):
            ax, ay = a.get("x", 0), a.get("y", 0)
            ts = a.get("ts", helpers.now_ts())
            phase = (math.sin((helpers.now_ts() - ts) * 8.0) + 1.0) / 2.0
            alpha = 120 + int(120 * phase)
            color = QColor(self.ACCIDENT_COLOR)
            color.setAlpha(alpha)
            painter.setBrush(QBrush(color))
            painter.setPen(QPen(QColor(255, 200, 200), 1))
            painter.drawEllipse(int(ax) - 8, int(ay) - 8, 16, 16)
            painter.drawLine(int(ax) - 6, int(ay), int(ax) + 6, int(ay))
            painter.drawLine(int(ax), int(ay) - 6, int(ax), int(ay) + 6)

        if self._active_ambulance:
            t = helpers.now_ts()
            phase = (math.sin(t * 6.0) + 1.0) / 2.0
            radius = 18 + int(6 * phase)
            alpha = 120 + int(100 * phase)
            color = QColor(self.AMBULANCE_COLOR)
            color.setAlpha(alpha)
            painter.setBrush(QBrush(color))
            painter.setPen(QPen(Qt.red, 2))
            painter.drawEllipse(center_x - radius, center_y - radius, radius * 2, radius * 2)




# =======================  MAIN WINDOW AMÉLIORÉ ======================= #

class MainWindow(QMainWindow):
    def __init__(self, node):
        super().__init__()
        self.node = node
        self.setWindowTitle("🚦 SmartCity Node")
        self.resize(950, 650)
        self._unread_chat = 0
        self._tab_idx_chat = None

        self._apply_dark_theme()
        self._build_ui()
        self._connect_signals()
        self._start_ui_timer()

        # callbacks réseau
        self.node.on_remote_chat = self._on_chat_received
        self.node.on_ambulance = self._on_ambulance_detected

        # stockage temporaire alertes pour animation
        self._active_accidents = []
        self._active_ambulance = False

    # ------------------ UI / Thème ------------------ #
    def _apply_dark_theme(self):
        pal = QPalette()
        pal.setColor(QPalette.Window, QColor(11, 18, 32))
        pal.setColor(QPalette.WindowText, QColor(219, 234, 254))
        pal.setColor(QPalette.Base, QColor(15, 23, 42))
        pal.setColor(QPalette.AlternateBase, QColor(30, 41, 59))
        pal.setColor(QPalette.Button, QColor(30, 41, 59))
        pal.setColor(QPalette.ButtonText, QColor(255, 255, 255))
        pal.setColor(QPalette.Text, QColor(229, 231, 235))
        pal.setColor(QPalette.Highlight, QColor(37, 99, 235))
        pal.setColor(QPalette.HighlightedText, QColor(255, 255, 255))
        self.setPalette(pal)

        try:
            import os
            from PyQt5.QtWidgets import QApplication
            here = os.path.dirname(__file__)
            qss_path = os.path.normpath(os.path.join(here, "..", "..", "assets", "styles.qss"))
            if os.path.exists(qss_path):
                with open(qss_path, "r", encoding="utf-8") as f:
                    qss = f.read()
                app = QApplication.instance()
                if app is not None:
                    app.setStyleSheet(qss)
                else:
                    self.setStyleSheet(qss)
        except Exception:
            pass

    # ------------------ Construction UI ------------------ #
    def _build_ui(self):
        central = QWidget()
        layout = QVBoxLayout(central)

        self.map = TrafficMap()
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("QTabBar::tab { height: 25px; }")

        self.dashboard = Dashboard()
        self.controls = ControlsPanel()
        self.chat = ChatPanel()

        dash_scroll = QScrollArea()
        dash_scroll.setWidget(self.dashboard)
        dash_scroll.setWidgetResizable(True)
        dash_scroll.setFrameShape(QFrame.NoFrame)
        ctrl_scroll = QScrollArea()
        ctrl_scroll.setWidget(self.controls)
        ctrl_scroll.setWidgetResizable(True)
        ctrl_scroll.setFrameShape(QFrame.NoFrame)
        chat_scroll = QScrollArea()
        chat_scroll.setWidget(self.chat)
        chat_scroll.setWidgetResizable(True)
        chat_scroll.setFrameShape(QFrame.NoFrame)

        try:
            local_id = f"{self.node.net.host}:{self.node.net.port}"
            neighbors = [f"{h}:{p}" for (h, p) in getattr(self.node.net, "neighbors", [])]
            self.chat.set_metadata(local_id, neighbors)
        except Exception:
            pass

        self.tabs.addTab(dash_scroll, "📊 Dashboard")
        self.tabs.addTab(ctrl_scroll, "🎛️ Controls")
        self._tab_idx_chat = self.tabs.addTab(chat_scroll, "💬 Chat")
        self.tabs.currentChanged.connect(self._on_tab_changed)

        self.map.setMinimumHeight(240)
        self.tabs.setMinimumHeight(240)
        self.map.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.tabs.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        splitter = QSplitter()
        splitter.setOrientation(Qt.Vertical)
        splitter.addWidget(self.map)
        splitter.addWidget(self.tabs)
        splitter.setSizes([500, 300])
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(6)
        splitter.setOpaqueResize(True)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)

        layout.addWidget(splitter)
        self.setCentralWidget(central)

    # ------------------ Connexion Signaux ------------------ #
    def _connect_signals(self):
        self.controls.green_changed.connect(self._on_green_changed)
        self.controls.parking_toggled.connect(self._on_parking_toggled)
        self.controls.trigger_accident.connect(self._on_accident_triggered)
        self.controls.trigger_ambulance.connect(self.node.trigger_ambulance)
        try:
            self.controls.bus_priority_toggled.connect(self._on_bus_priority_toggled)
            self.controls.red_infraction_changed.connect(self._on_red_infraction_changed)
        except Exception:
            pass

        self.chat.send_text.connect(self.node.send_chat)

        # état audio / vidéo partagé comme messages système dans le chat
        self.chat.mic_toggled.connect(
            lambda on: self.node.send_media_status(mic=on, cam=None)
        )
        self.chat.cam_toggled.connect(
            lambda on: self.node.send_media_status(mic=None, cam=on)
        )

    # ------------------ Timer UI ------------------ #
    def _start_ui_timer(self):
        self.timer = QTimer(self)
        self.timer.setInterval(config.simulation.update_ms)
        self.timer.timeout.connect(self._ui_update)
        self.timer.start()

    # ------------------ Update UI ------------------ #
    def _ui_update(self):
        state, density, reward = self.node.ui_tick()
        self.map.update_state(state, ambulance=self._active_ambulance)
        accidents_count = len(state.get("accidents", []))
        green = int(state.get("lights", {}).get("green_duration", 30))
        # cohérent avec ControlsPanel (cycle 120s)
        red = max(0, 120 - green)
        self.dashboard.push(density, reward, state["parking"]["occupied"], accidents_count, green, red)
        # synchroniser les contrôles avec l'état backend
        try:
            self.controls.set_green(green)
            self.controls.set_parking(bool(state.get("parking", {}).get("open", True)))
        except Exception:
            pass
        # zones: 4 quadrants
        vehicles = state.get("vehicles", [])
        if vehicles:
            # utiliser dimensions widget pour un découpage visuel approximatif
            midx = self.map.width() / 2
            midy = self.map.height() / 2
            z = [0, 0, 0, 0]
            for v in vehicles:
                x = float(v.get("x", 0))
                y = float(v.get("y", 0))
                idx = 0
                if x >= midx and y < midy:
                    idx = 1
                elif x < midx and y >= midy:
                    idx = 2
                elif x >= midx and y >= midy:
                    idx = 3
                z[idx] += 1
            self.dashboard.update_zones(z)

    def _on_green_changed(self, v: int):
        try:
            self.node.set_green(v)
        finally:
            self._ui_update()

    def _on_parking_toggled(self, open_flag: bool):
        try:
            self.node.set_parking(open_flag)
        finally:
            self._ui_update()

    def _on_bus_priority_toggled(self, enabled: bool):
        try:
            self.node.set_bus_priority(enabled)
        finally:
            self._ui_update()

    def _on_red_infraction_changed(self, p: float):
        try:
            self.node.set_red_infraction_prob(p)
        finally:
            self._ui_update()



    # ------------------ Gestion Chat ------------------ #
    def _on_chat_received(self, who: str, text: str):
        label = "You" if who in ("me", "You") else who
        self.chat.append_message(label, text)
        # gestion simple des non-lus : badge sur l'onglet Chat
        if label != "You" and self.tabs.currentIndex() != self._tab_idx_chat:
            self._unread_chat += 1
            self.tabs.setTabText(self._tab_idx_chat, f"💬 Chat ({self._unread_chat})")

    def _on_tab_changed(self, idx: int):
        if idx == self._tab_idx_chat:
            self._unread_chat = 0
            self.tabs.setTabText(self._tab_idx_chat, "💬 Chat")

    # ------------------ Gestion Ambulance / Accident ------------------ #
    def _on_ambulance_detected(self):
        # animation ou clignotement ambulance sur map
        self._active_ambulance = True
        show_ambulance_alert(self)
        QTimer.singleShot(5000, lambda: setattr(self, "_active_ambulance", False))  # reset après 5s
        self._ui_update()

    def _on_accident_triggered(self):
        self.node.trigger_accident()
        s = self.node.sim.state()
        if s.get("accidents"):
            a = s["accidents"][-1]
            show_accident_alert(self, a.get("x", 0), a.get("y", 0))
        self._ui_update()

