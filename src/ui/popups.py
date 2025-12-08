from PyQt5.QtWidgets import QMessageBox

def show_ambulance_alert(parent):
    msg = QMessageBox(parent)
    msg.setIcon(QMessageBox.Warning)
    msg.setWindowTitle("Ambulance")
    msg.setText("Ambulance detected. Prioritize route.")
    msg.setStandardButtons(QMessageBox.Ok)
    msg.exec_()

def show_accident_alert(parent, x: float, y: float):
    msg = QMessageBox(parent)
    msg.setIcon(QMessageBox.Critical)
    msg.setWindowTitle("Accident")
    msg.setText(f"Accident at ({int(x)}, {int(y)})")
    msg.setStandardButtons(QMessageBox.Ok)
    msg.exec_()