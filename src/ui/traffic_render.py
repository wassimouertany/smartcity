from PyQt5.QtCore import Qt, QPointF
from PyQt5.QtGui import QColor, QPen, QBrush, QLinearGradient, QPainterPath


class TrafficRenderer:
    def speed_color(self, speed: float) -> QColor:
        s = max(0.0, min(1.0, speed / 5.0))
        return QColor(int(90 + 80 * s), int(160 + 40 * s), 225)

    def draw_vehicle_overlay(self, painter, x: float, y: float, dx: float, dy: float, speed: float) -> None:
        c = self.speed_color(speed)
        painter.setPen(QPen(c, 1))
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
        s.setAlpha(30)
        painter.setBrush(QBrush(s))
        painter.setPen(QPen(s, 0))
        painter.drawEllipse(int(x) - 6, int(y) - 3, 12, 6)

    def draw_vehicle_glow(self, painter, x: float, y: float, color: QColor, level: float) -> None:
        a = int(max(0.0, min(1.0, level)) * 60)
        if a <= 0:
            return
        g = QColor(color)
        g.setAlpha(a)
        painter.setBrush(QBrush(g))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(int(x) - 10, int(y) - 6, 20, 12)

    def draw_car_top(self, painter, x: int, y: int, body: QColor, horizontal: bool) -> None:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(body))
        if horizontal:
            painter.drawRoundedRect(x - 8, y - 5, 20, 10, 3, 3)
            painter.setBrush(QBrush(QColor(230, 240, 255)))
            painter.drawRect(x - 2, y - 4, 8, 8)
            painter.setBrush(QBrush(QColor(40, 60, 80)))
            painter.drawRect(x - 7, y - 5, 2, 10)
            painter.drawRect(x + 9, y - 5, 2, 10)
        else:
            painter.drawRoundedRect(x - 5, y - 8, 10, 20, 3, 3)
            painter.setBrush(QBrush(QColor(230, 240, 255)))
            painter.drawRect(x - 4, y - 2, 8, 8)
            painter.setBrush(QBrush(QColor(40, 60, 80)))
            painter.drawRect(x - 5, y - 7, 10, 2)
            painter.drawRect(x - 5, y + 5, 10, 2)

    def draw_bus_top(self, painter, x: int, y: int, horizontal: bool) -> None:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(255, 180, 60)))
        if horizontal:
            painter.drawRoundedRect(x - 14, y - 6, 34, 12, 3, 3)
            painter.setBrush(QBrush(QColor(220, 140, 40)))
            painter.drawRect(x - 10, y - 5, 6, 10)
            painter.drawRect(x + 6, y - 5, 6, 10)
        else:
            painter.drawRoundedRect(x - 6, y - 14, 12, 34, 3, 3)
            painter.setBrush(QBrush(QColor(220, 140, 40)))
            painter.drawRect(x - 5, y - 10, 10, 6)
            painter.drawRect(x - 5, y + 6, 10, 6)

    def draw_ambulance_top(self, painter, x: int, y: int, horizontal: bool) -> None:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        if horizontal:
            painter.drawRoundedRect(x - 10, y - 6, 24, 12, 3, 3)
            painter.setBrush(QBrush(QColor(239, 83, 80)))
            painter.drawRect(x - 2, y - 1, 10, 2)
            painter.drawRect(x + 2, y - 3, 2, 8)
        else:
            painter.drawRoundedRect(x - 6, y - 10, 12, 24, 3, 3)
            painter.setBrush(QBrush(QColor(239, 83, 80)))
            painter.drawRect(x - 1, y - 2, 2, 10)
            painter.drawRect(x - 3, y + 2, 8, 2)

    def draw_sky(self, painter, w: int, h: int, t: float) -> None:
        k = (t % 60.0) / 60.0
        a = int(70 + 50 * k)
        g = QLinearGradient(0, 0, 0, h)
        g.setColorAt(0.0, QColor(232, 238, 247, a))
        g.setColorAt(1.0, QColor(220, 226, 236, a))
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
        painter.setBrush(QBrush(QColor(92, 94, 100)))
        painter.setPen(Qt.NoPen)
        for cy in h_lanes:
            painter.drawRect(0, cy - road_height // 2 - 6, w, 6)
            painter.drawRect(0, cy + road_height // 2, w, 6)
        for cx in v_lanes:
            painter.drawRect(cx - road_width // 2 - 6, 0, 6, h)
            painter.drawRect(cx + road_width // 2, 0, 6, h)

    def draw_road_glow(self, painter, h_lanes: list, v_lanes: list, w: int, h: int) -> None:
        c = QColor(0, 150, 220)
        c.setAlpha(12)
        painter.setPen(QPen(c, 6))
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

    def draw_lane_markings(self, painter, h_lanes: list, v_lanes: list, road_width: int, road_height: int, w: int, h: int) -> None:
        painter.setPen(QPen(QColor(220, 224, 228), 1))
        for cy in h_lanes:
            y1 = cy - road_height // 2
            y2 = cy + road_height // 2
            painter.drawLine(0, y1, w, y1)
            painter.drawLine(0, y2, w, y2)
        for cx in v_lanes:
            x1 = cx - road_width // 2
            x2 = cx + road_width // 2
            painter.drawLine(x1, 0, x1, h)
            painter.drawLine(x2, 0, x2, h)

        dash_pen = QPen(QColor(235, 238, 242, 180), 1, Qt.DashLine)
        painter.setPen(dash_pen)
        for cy in h_lanes:
            painter.drawLine(0, cy, w, cy)
        for cx in v_lanes:
            painter.drawLine(cx, 0, cx, h)

    def draw_intersection_block(self, painter, center_x: float, center_y: float, road_width: int, road_height: int) -> None:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(20, 20, 20)))
        painter.drawRect(int(center_x - road_width), int(center_y - road_height), road_width * 2, road_height * 2)
        painter.setBrush(QBrush(QColor(0, 0, 0)))
        painter.drawRect(int(center_x - road_width - 8), int(center_y - road_height - 8), 16, 16)
        painter.drawRect(int(center_x + road_width - 8), int(center_y - road_height - 8), 16, 16)
        painter.drawRect(int(center_x - road_width - 8), int(center_y + road_height - 8), 16, 16)
        painter.drawRect(int(center_x + road_width - 8), int(center_y + road_height - 8), 16, 16)

    def draw_legend(self, painter, w: int, h: int, car_color: QColor, bus_color: QColor, line_color: QColor) -> None:
        painter.save()
        painter.resetTransform()

        box_w = 210
        box_h = 184
        x = w - box_w - 16
        y = 16

        shadow = QColor(0, 0, 0)
        shadow.setAlpha(16)
        painter.setBrush(QBrush(shadow))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(x + 2, y + 3, box_w, box_h, 9, 9)

        grad = QLinearGradient(x, y, x, y + box_h)
        grad.setColorAt(0.0, QColor(241, 243, 245))
        grad.setColorAt(1.0, QColor(235, 238, 242))
        border = QPen(QColor(185, 192, 202), 1, Qt.DashLine)
        painter.setBrush(QBrush(grad))
        painter.setPen(border)
        painter.drawRoundedRect(x, y, box_w, box_h, 9, 9)

        title_pen = QPen(QColor(71, 85, 105))
        label_pen = QPen(QColor(88, 100, 116))
        painter.setPen(title_pen)
        painter.drawText(x + 14, y + 24, "Legend")

        row_h = 24
        pad_x = 14
        pad_y = 32
        icon_x = x + pad_x
        label_x = x + 84
        oy = y + pad_y

        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(33, 33, 33)))
        painter.drawRoundedRect(icon_x, oy - 3, 14, 28, 3, 3)
        painter.setBrush(QBrush(QColor(239, 83, 80)))
        painter.drawEllipse(icon_x + 4, oy, 6, 6)
        painter.setBrush(QBrush(QColor(255, 193, 7)))
        painter.drawEllipse(icon_x + 4, oy + 9, 6, 6)
        painter.setBrush(QBrush(QColor(34, 197, 94)))
        painter.drawEllipse(icon_x + 4, oy + 18, 6, 6)
        painter.setPen(label_pen)
        painter.drawText(label_x, oy + 12, "Traffic light")
        oy += row_h

        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(car_color))
        painter.drawRoundedRect(icon_x, oy + 1, 24, 10, 3, 3)
        painter.setPen(label_pen)
        painter.drawText(label_x, oy + 12, "Vehicle")
        oy += row_h

        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(bus_color))
        painter.drawRoundedRect(icon_x, oy + 1, 34, 10, 3, 3)
        painter.setPen(label_pen)
        painter.drawText(label_x, oy + 12, "Bus")
        oy += row_h

        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.drawRoundedRect(icon_x, oy + 1, 26, 10, 3, 3)
        painter.setBrush(QBrush(QColor(239, 83, 80)))
        painter.drawRect(icon_x + 10, oy + 5, 8, 2)
        painter.drawRect(icon_x + 13, oy + 3, 2, 6)
        painter.setPen(label_pen)
        painter.drawText(label_x, oy + 12, "Ambulance")
        oy += row_h

        painter.setPen(QPen(line_color, 1, Qt.DashLine))
        painter.drawLine(icon_x, oy + 8, icon_x + 64, oy + 8)
        painter.setPen(label_pen)
        painter.drawText(label_x, oy + 12, "Lane")
        oy += row_h

        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(135, 138, 143)))
        painter.drawRect(icon_x, oy + 2, 14, 14)
        painter.setPen(label_pen)
        painter.drawText(label_x, oy + 12, "Intersection")

        painter.restore()

    def draw_parking(self, painter, x: int, y: int, w: int, h: int, parking: dict) -> None:
        painter.setPen(QPen(QColor(196, 204, 214), 1))
        painter.setBrush(QBrush(QColor(235, 240, 245)))
        painter.drawRoundedRect(x, y, w, h, 6, 6)

        cap = max(1, int(parking.get("capacity", 0)))
        occ = int(parking.get("occupied", 0))
        ratio = max(0.0, min(1.0, occ / cap))
        open_flag = bool(parking.get("open", True))

        gate_c = QColor(34, 197, 94) if open_flag else QColor(239, 83, 80)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(225, 230, 235)))
        painter.drawRoundedRect(x + w - 36, y + 10, 26, 12, 4, 4)
        painter.setBrush(QBrush(gate_c))
        painter.drawEllipse(x + w - 28, y + 16 - 4, 8, 8)

        bar_w = w - 20
        bar_h = 10
        bar_x = x + 10
        bar_y = y + h - 20
        painter.setBrush(QBrush(QColor(215, 220, 225)))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(bar_x, bar_y, bar_w, bar_h, 4, 4)
        painter.setBrush(QBrush(QColor(129, 199, 132)))
        painter.drawRoundedRect(bar_x, bar_y, int(bar_w * ratio), bar_h, 4, 4)

        rows, cols = 3, 6
        cell_w = (w - 20) // cols
        cell_h = (h - 46) // rows
        sx = x + 10
        sy = y + 28
        filled = int(rows * cols * ratio)
        painter.setPen(QPen(QColor(210, 215, 220), 1))
        for r in range(rows):
            for c in range(cols):
                cx = sx + c * cell_w
                cy = sy + r * cell_h
                painter.setBrush(QBrush(QColor(225, 230, 235)))
                painter.drawRoundedRect(cx + 2, cy + 2, cell_w - 4, cell_h - 4, 3, 3)
        painter.setPen(Qt.NoPen)
        fill_c = QColor(90, 150, 225)
        count = 0
        for r in range(rows):
            for c in range(cols):
                if count >= filled:
                    break
                cx = sx + c * cell_w
                cy = sy + r * cell_h
                painter.setBrush(QBrush(fill_c))
                painter.drawRoundedRect(cx + 4, cy + 4, cell_w - 8, cell_h - 8, 3, 3)
                count += 1

    def draw_flat_traffic_light(self, painter, x: int, y: int, active: str) -> None:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(20, 20, 20)))
        painter.drawRoundedRect(x, y, 46, 18, 6, 6)
        r = 6
        sx = x + 8
        sy = y + 9
        colors = {
            "red": QColor(239, 83, 80),
            "yellow": QColor(255, 193, 7),
            "green": QColor(34, 197, 94),
        }
        def circle(cx: int, cy: int, name: str) -> None:
            c = QColor(colors[name])
            if name != active:
                c.setAlpha(140)
            painter.setBrush(QBrush(c))
            painter.drawEllipse(cx - r, cy - r, r * 2, r * 2)
            if name == active:
                glow = QColor(c)
                glow.setAlpha(60)
                painter.setBrush(QBrush(glow))
                painter.drawEllipse(cx - (r + 3), cy - (r + 3), (r + 3) * 2, (r + 3) * 2)
        circle(sx, sy, "red")
        circle(sx + 15, sy, "yellow")
        circle(sx + 30, sy, "green")

    def draw_flat_traffic_light_v(self, painter, x: int, y: int, active: str) -> None:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(20, 20, 20)))
        painter.drawRoundedRect(x, y, 18, 46, 6, 6)
        r = 6
        sx = x + 9
        sy = y + 8
        colors = {
            "red": QColor(239, 83, 80),
            "yellow": QColor(255, 193, 7),
            "green": QColor(34, 197, 94),
        }
        def circle(cx: int, cy: int, name: str) -> None:
            c = QColor(colors[name])
            if name != active:
                c.setAlpha(140)
            painter.setBrush(QBrush(c))
            painter.drawEllipse(cx - r, cy - r, r * 2, r * 2)
            if name == active:
                glow = QColor(c)
                glow.setAlpha(60)
                painter.setBrush(QBrush(glow))
                painter.drawEllipse(cx - (r + 3), cy - (r + 3), (r + 3) * 2, (r + 3) * 2)
        circle(sx, sy, "red")
        circle(sx, sy + 15, "yellow")
        circle(sx, sy + 30, "green")
