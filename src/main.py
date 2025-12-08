import sys
import argparse
from PyQt5.QtWidgets import QApplication
from .node import Node
from .utils import config
from .ui.main_window import MainWindow

def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--host", default=config.network.host)
    p.add_argument("--port", type=int, default=config.network.port)
    p.add_argument("--neighbors", default="")
    return p.parse_args()

def parse_neighbors(s: str):
    items = []
    for part in s.split(",") if s else []:
        host, port = part.split(":")
        items.append((host, int(port)))
    return items

def main():
    args = parse_args()
    app = QApplication(sys.argv)
    node = Node(args.host, args.port, parse_neighbors(args.neighbors))
    node.start()
    win = MainWindow(node)
    win.resize(1000, 700)
    win.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()