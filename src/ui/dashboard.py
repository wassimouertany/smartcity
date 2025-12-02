from PyQt5.QtWidgets import QWidget, QVBoxLayout, QGridLayout, QLabel
import pyqtgraph as pg

class Dashboard(QWidget):
    def __init__(self):
        super().__init__()

        self.setStyleSheet("""
            QLabel { color: #B0BEC5; font-weight: bold; }
            QWidget { background-color: #1E1E1E; }
        """)

        grid = QGridLayout(self)

        # === Density ===
        self.plot_density = self._create_plot("#FFEB3B")  # Yellow
        grid.addWidget(QLabel("🚦 Traffic Density"), 0, 0)
        grid.addWidget(self.plot_density, 1, 0)

        # === Reward ===
        self.plot_reward = self._create_plot("#00E5FF")  # Cyan
        grid.addWidget(QLabel("🤖 RL Reward"), 0, 1)
        grid.addWidget(self.plot_reward, 1, 1)

        # === Parking ===
        self.plot_parking = self._create_plot("#FF4081")  # Pink
        grid.addWidget(QLabel("🅿 Parking Occupation"), 2, 0, 1, 2)
        grid.addWidget(self.plot_parking, 3, 0, 1, 2)

        # === Accidents & Lights ===
        self.lbl_accidents = QLabel("🚨 Accidents: 0")
        self.lbl_lights = QLabel("🟢 Vert: 30s · 🔴 Rouge: 90s")
        grid.addWidget(self.lbl_accidents, 4, 0)
        grid.addWidget(self.lbl_lights, 4, 1)

        # === Zone densities (4 zones) ===
        self.plot_zones = pg.PlotWidget()
        self.plot_zones.setBackground("#121212")
        self.plot_zones.showGrid(x=True, y=True, alpha=0.3)
        self.plot_zones.getPlotItem().getAxis("left").setTextPen("#78909C")
        self.plot_zones.getPlotItem().getAxis("bottom").setTextPen("#78909C")
        self.plot_zones.getPlotItem().setLabel("bottom", "Zones")
        self.plot_zones.getPlotItem().setLabel("left", "Densité")
        grid.addWidget(QLabel("🗺️ Densité par zones"), 5, 0, 1, 2)
        grid.addWidget(self.plot_zones, 6, 0, 1, 2)

        self.zone_counts = [0, 0, 0, 0]
        self._zone_bars = None

        self.x = list(range(100))
        self.d_series = [0] * 100
        self.r_series = [0] * 100
        self.p_series = [0] * 100

        # Store curves for update
        self.d_curve = self.plot_density.plot(self.x, self.d_series)
        self.r_curve = self.plot_reward.plot(self.x, self.r_series)
        self.p_curve = self.plot_parking.plot(self.x, self.p_series)

    def _create_plot(self, color):
        plot = pg.PlotWidget()
        plot.setBackground("#121212")
        plot.showGrid(x=True, y=True, alpha=0.3)
        plot.getPlotItem().getAxis("left").setTextPen("#78909C")
        plot.getPlotItem().getAxis("bottom").setTextPen("#78909C")
        plot.getPlotItem().setLabel("bottom", "Time")
        plot.getPlotItem().setLabel("left", "")
        return plot

    def push(self, density: float, reward: float, parking_occ: int, accidents_count: int | None = None, green_duration: int | None = None, red_duration: int | None = None):
        self.d_series = self.d_series[1:] + [density]
        self.r_series = self.r_series[1:] + [reward]
        self.p_series = self.p_series[1:] + [parking_occ]

        self.d_curve.setData(self.x, self.d_series)
        self.r_curve.setData(self.x, self.r_series)
        self.p_curve.setData(self.x, self.p_series)

        if accidents_count is not None:
            self.lbl_accidents.setText(f"🚨 Accidents: {accidents_count}")
        if green_duration is not None and red_duration is not None:
            self.lbl_lights.setText(f"🟢 Vert: {green_duration}s · 🔴 Rouge: {red_duration}s")

    def update_zones(self, counts: list[int]) -> None:
        self.zone_counts = counts[:4] + [0] * max(0, 4 - len(counts))
        x = [0, 1, 2, 3]
        bg = pg.BarGraphItem(x=x, height=self.zone_counts, width=0.8, brush=pg.mkBrush("#4CAF50"))
        self.plot_zones.clear()
        self.plot_zones.addItem(bg)
