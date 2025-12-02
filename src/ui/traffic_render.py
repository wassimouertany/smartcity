from PyQt5.QtCore import Qt, QPointF
from PyQt5.QtGui import QColor, QPen, QBrush, QLinearGradient, QPainterPath


class TrafficRenderer:
    def speed_color(self, speed: float) -> QColor:
        s = max(0.0, min(1.0, speed / 5.0))
        return QColor(int(60 + 140 * s), int(140 + 60 * s), 255)

    def draw_vehicle_overlay(self, painter, x: float, y: float, dx: float, dy: float, speed: float) -> None:
        c = self.speed_color(speed)
        painter.setPen(QPen(c, 2))
        painter.drawLine(int(x), int(y), int(x + dx * 0.8), int(y + dy * 0.8))
        painter.setBrush(QBrush(c))
        tip = QPointF(x + dx * 0.8, y + dy * 0.8)
        left = QPointF(x + dx * 0.6 - dy * 0.15, y + dy * 0.6 + dx * 0.15)
        right = QPointF(x + dx * 0.6 + dy * 0.15, y + dy * 0.6 - dx * 0.15)
        painter.drawPolygon(tip, left, right)

    def draw_queue_counters(self, painter, center_x: float, center_y: float, road_width: int, road_height: int, inter: dict) -> None:
        qh = int((inter.get("queues", {}) or {}).get("h", 0))
        qv = int((inter.get("queues", {}) or {}).get("v", 0))
        painter.setPen(QPen(QColor(200, 200, 200)))
        painter.drawText(int(center_x - road_width - 64), int(center_y + 24), f"H:{qh}")
        painter.drawText(int(center_x + 16), int(center_y - road_height - 8), f"V:{qv}")

    def draw_light_glow(self, painter, x: float, y: float, color: QColor, remaining: int) -> None:
        glow = QColor(color)
        glow.setAlpha(120)
        painter.setBrush(QBrush(glow))
        painter.setPen(QPen(glow, 1))
        painter.drawEllipse(int(x) - 10, int(y) - 10, 20, 20)
        painter.setPen(QPen(QColor(156, 163, 175)))
        painter.drawText(int(x) - 22, int(y) - 14, f"{remaining}s")

    def draw_stop_lines(self, painter, center_x: float, center_y: float, road_width: int, road_height: int) -> None:
        painter.setBrush(QBrush(QColor(230, 230, 230)))
        painter.setPen(QPen(QColor(200, 200, 200), 1))
        painter.drawRect(int(center_x - road_width - 6), int(center_y - 12), 6, 24)
        painter.drawRect(int(center_x - 12), int(center_y - road_height - 6), 24, 6)

    def draw_lane_arrows(self, painter, h_lanes: list, v_lanes: list, w: int, h: int) -> None:
        painter.setPen(QPen(QColor(150, 150, 160), 1))
        for cy in h_lanes:
            painter.drawLine(12, int(cy), 36, int(cy))
        for cx in v_lanes:
            painter.drawLine(int(cx), 12, int(cx), 36)

    def draw_vehicle_shadow(self, painter, x: float, y: float) -> None:
        s = QColor(0, 0, 0)
        s.setAlpha(40)
        painter.setBrush(QBrush(s))
        painter.setPen(QPen(s, 0))
        painter.drawEllipse(int(x) - 6, int(y) - 3, 12, 6)

    def draw_sky(self, painter, w: int, h: int, t: float) -> None:
        k = (t % 60.0) / 60.0
        a = int(80 + 60 * k)
        g = QLinearGradient(0, 0, 0, h)
        g.setColorAt(0.0, QColor(20, 25, 45, a))
        g.setColorAt(1.0, QColor(10, 12, 22, a))
        painter.fillRect(0, 0, w, h, QBrush(g))

    def draw_city_background(self, painter, w: int, h: int) -> None:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(24, 32, 40)))
        painter.drawRect(20, 20, int(w * 0.3), int(h * 0.28))
        painter.drawRect(int(w * 0.65), 30, int(w * 0.3) - 40, int(h * 0.26))
        painter.setBrush(QBrush(QColor(22, 38, 28)))
        painter.drawEllipse(int(w * 0.12), int(h * 0.72), 120, 80)
        painter.drawEllipse(int(w * 0.78), int(h * 0.70), 140, 90)
        painter.setBrush(QBrush(QColor(25, 50, 80)))
        path = QPainterPath()
        path.moveTo(int(w * 0.1), int(h * 0.35))
        path.cubicTo(int(w * 0.25), int(h * 0.40), int(w * 0.45), int(h * 0.38), int(w * 0.6), int(h * 0.45))
        path.cubicTo(int(w * 0.75), int(h * 0.52), int(w * 0.85), int(h * 0.58), int(w * 0.95), int(h * 0.62))
        painter.drawPath(path)

    def draw_sidewalks(self, painter, h_lanes: list, v_lanes: list, road_width: int, road_height: int, w: int, h: int) -> None:
        painter.setBrush(QBrush(QColor(80, 80, 85)))
        painter.setPen(Qt.NoPen)
        for cy in h_lanes:
            painter.drawRect(0, cy - road_height // 2 - 6, w, 6)
            painter.drawRect(0, cy + road_height // 2, w, 6)
        for cx in v_lanes:
            painter.drawRect(cx - road_width // 2 - 6, 0, 6, h)
            painter.drawRect(cx + road_width // 2, 0, 6, h)

    def draw_road_glow(self, painter, h_lanes: list, v_lanes: list, w: int, h: int) -> None:
        c = QColor(0, 150, 220)
        c.setAlpha(20)
        painter.setPen(QPen(c, 8))
        for cy in h_lanes:
            painter.drawLine(0, cy, w, cy)
        for cx in v_lanes:
            painter.drawLine(cx, 0, cx, h)

    def draw_landmarks(self, painter, center_x: float, center_y: float) -> None:
        painter.setBrush(QBrush(QColor(220, 20, 60)))
        painter.setPen(Qt.NoPen)
        painter.drawRect(int(center_x + 80), int(center_y - 140), 16, 16)
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.drawRect(int(center_x + 85), int(center_y - 140), 6, 16)
        painter.drawRect(int(center_x + 80), int(center_y - 135), 16, 6)
