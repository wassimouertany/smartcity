from PyQt5.QtWidgets import QWidget, QVBoxLayout, QGridLayout, QLabel, QHBoxLayout, QSizePolicy, QGraphicsDropShadowEffect
from PyQt5.QtGui import QColor, QFont
import pyqtgraph as pg
from ..utils import config

class Dashboard(QWidget):
    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.setStyleSheet("""
            QWidget { background-color: #F7F9FC; }
            QLabel { color: #334155; font-weight: 600; font-size: 13px; }
            QLabel#KPI {
                background-color: #FFFFFF;
                color: #0F172A;
                border: 1px solid #DCE3EA;
                border-radius: 12px;
                padding: 12px 14px;
                font-weight: 600;
                font-size: 14px;
                min-height: 36px;
            }
            QLabel#Title {
                color: #0F172A;
                font-weight: 700;
                font-size: 16px;
                padding: 4px 2px;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(12)
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        title = QLabel("Tableau de bord")
        title.setObjectName("Title")
        root.addWidget(title)
        kpi_row = QHBoxLayout()
        self.kpi_density = QLabel("Densité: 0%")
        self.kpi_density.setObjectName("KPI")
        self.kpi_reward = QLabel("Récompense RL: 0")
        self.kpi_reward.setObjectName("KPI")
        self.kpi_parking = QLabel(f"Parking: 0 / {config.simulation.parking_capacity}")
        self.kpi_parking.setObjectName("KPI")
        for kpi in (self.kpi_density, self.kpi_reward, self.kpi_parking):
            shadow = QGraphicsDropShadowEffect(self)
            shadow.setBlurRadius(16)
            shadow.setOffset(0, 3)
            shadow.setColor(QColor(0, 0, 0, 40))
            kpi.setGraphicsEffect(shadow)
        kpi_row.addWidget(self.kpi_density)
        kpi_row.addWidget(self.kpi_reward)
        kpi_row.addWidget(self.kpi_parking)
        root.addLayout(kpi_row)
        root.addLayout(grid)

        # === Density ===
        self.plot_density = self._create_plot("#2563EB")
        self.plot_density.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.plot_density.setMinimumHeight(180)
        grid.addWidget(QLabel("🚦 Traffic Density"), 0, 0)
        grid.addWidget(self.plot_density, 1, 0)

        # === Reward ===
        self.plot_reward = self._create_plot("#0EA5E9")
        self.plot_reward.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.plot_reward.setMinimumHeight(180)
        grid.addWidget(QLabel("🤖 RL Reward"), 0, 1)
        grid.addWidget(self.plot_reward, 1, 1)

        # === Parking ===
        self.plot_parking = self._create_plot("#9333EA")
        self.plot_parking.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.plot_parking.setMinimumHeight(180)
        grid.addWidget(QLabel("🅿 Parking Occupation"), 2, 0, 1, 2)
        grid.addWidget(self.plot_parking, 3, 0, 1, 2)

        # === Accidents & Lights ===
        self.lbl_accidents = QLabel("🚨 Accidents: 0")
        self.lbl_lights = QLabel("🟢 Vert: 30s · 🔴 Rouge: 90s")
        grid.addWidget(self.lbl_accidents, 4, 0)
        grid.addWidget(self.lbl_lights, 4, 1)

        # === Zone densities (4 zones) ===
        self.plot_zones = pg.PlotWidget()
        self.plot_zones.setBackground("#FFFFFF")
        self.plot_zones.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.plot_zones.setMinimumHeight(200)
        self.plot_zones.showGrid(x=True, y=True, alpha=0.3)
        self.plot_zones.getPlotItem().getAxis("left").setTextPen("#0F172A")
        self.plot_zones.getPlotItem().getAxis("bottom").setTextPen("#0F172A")
        self.plot_zones.getPlotItem().getAxis("left").setStyle(tickFont=QFont("Segoe UI", 9))
        self.plot_zones.getPlotItem().getAxis("bottom").setStyle(tickFont=QFont("Segoe UI", 9))
        self.plot_zones.getPlotItem().setLabel("bottom", "Zones", color="#334155")
        self.plot_zones.getPlotItem().setLabel("left", "Densité", color="#334155")
        grid.addWidget(QLabel("🗺️ Densité par zones"), 5, 0, 1, 2)
        grid.addWidget(self.plot_zones, 6, 0, 1, 2)

        grid.setRowStretch(0, 0)
        grid.setRowStretch(1, 3)
        grid.setRowStretch(2, 0)
        grid.setRowStretch(3, 3)
        grid.setRowStretch(4, 0)
        grid.setRowStretch(5, 0)
        grid.setRowStretch(6, 3)

        self.zone_counts = [0, 0, 0, 0]
        self._zone_bars = None

        self.x = list(range(100))
        self.d_series = [0] * 100
        self.r_series = [0] * 100
        self.p_series = [0] * 100

        self.d_curve = self.plot_density.plot(self.x, self.d_series, pen=pg.mkPen("#2563EB", width=3))
        self.r_curve = self.plot_reward.plot(self.x, self.r_series, pen=pg.mkPen("#0EA5E9", width=3))
        self.p_curve = self.plot_parking.plot(self.x, self.p_series, pen=pg.mkPen("#9333EA", width=3))

    def _create_plot(self, color):
        plot = pg.PlotWidget()
        plot.setBackground("#FFFFFF")
        plot.showGrid(x=True, y=True, alpha=0.25)
        plot.getPlotItem().getAxis("left").setTextPen("#0F172A")
        plot.getPlotItem().getAxis("bottom").setTextPen("#0F172A")
        plot.getPlotItem().getAxis("left").setStyle(tickFont=QFont("Segoe UI", 9))
        plot.getPlotItem().getAxis("bottom").setStyle(tickFont=QFont("Segoe UI", 9))
        plot.getPlotItem().setLabel("bottom", "Temps", color="#334155")
        plot.getPlotItem().setLabel("left", "", color="#334155")
        plot.setClipToView(True)
        plot.setDownsampling(mode='peak')
        return plot

    def push(self, density: float, reward: float, parking_occ: int, accidents_count: int | None = None, green_duration: int | None = None, red_duration: int | None = None):
        self.d_series = self.d_series[1:] + [density]
        self.r_series = self.r_series[1:] + [reward]
        self.p_series = self.p_series[1:] + [parking_occ]

        self.d_curve.setData(self.x, self.d_series)
        self.r_curve.setData(self.x, self.r_series)
        self.p_curve.setData(self.x, self.p_series)

        try:
            dmin = min(self.d_series)
            dmax = max(self.d_series)
            dm = max(0.02, (dmax - dmin) * 0.2)
            self.plot_density.setYRange(max(0.0, dmin - dm), min(1.0, dmax + dm), padding=0)
        except Exception:
            self.plot_density.setYRange(0.0, 1.0, padding=0)
        try:
            rmin = min(self.r_series)
            rmax = max(self.r_series)
            rm = max(1.0, (rmax - rmin) * 0.2)
            if rmin == rmax:
                rmin = max(0.0, rmin - rm)
                rmax = rmax + rm
            self.plot_reward.setYRange(rmin, rmax, padding=0)
        except Exception:
            self.plot_reward.setYRange(0.0, 10.0, padding=0)
        try:
            cap = int(config.simulation.parking_capacity)
            pmin = max(0, min(self.p_series))
            pmax = min(cap, max(self.p_series))
            pm = max(1, int((pmax - pmin) * 0.2))
            self.plot_parking.setYRange(max(0, pmin - pm), min(cap, pmax + pm), padding=0)
        except Exception:
            self.plot_parking.setYRange(0, int(config.simulation.parking_capacity), padding=0)

        if accidents_count is not None:
            self.lbl_accidents.setText(f"🚨 Accidents: {accidents_count}")
        if green_duration is not None and red_duration is not None:
            self.lbl_lights.setText(f"🟢 Vert: {green_duration}s · 🔴 Rouge: {red_duration}s")

        try:
            dens_pct = int(max(0.0, min(1.0, density)) * 100)
        except Exception:
            dens_pct = 0
        self.kpi_density.setText(f"Densité: {dens_pct}%")
        self.kpi_reward.setText(f"Récompense RL: {int(reward)}")
        self.kpi_parking.setText(f"Parking: {parking_occ} / {config.simulation.parking_capacity}")

    def update_zones(self, counts: list[int]) -> None:
        self.zone_counts = counts[:4] + [0] * max(0, 4 - len(counts))
        x = [0, 1, 2, 3]
        bg = pg.BarGraphItem(x=x, height=self.zone_counts, width=0.8, brush=pg.mkBrush("#4CAF50"))
        self.plot_zones.clear()
        self.plot_zones.addItem(bg)
        try:
            ymax = max(self.zone_counts)
            self.plot_zones.setYRange(0, max(1, ymax + 1), padding=0)
        except Exception:
            self.plot_zones.setYRange(0, 1, padding=0)
