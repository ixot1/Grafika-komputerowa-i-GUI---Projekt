import sys
from PySide6.QtWidgets import QApplication
from app.main_window import MapForgeMainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("MapForge 2D")
    
    window = MapForgeMainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
