from PySide6.QtWidgets import QGraphicsView
from PySide6.QtGui import QPainter, QPen, QColor, QMouseEvent
from PySide6.QtCore import Qt, QSize
from app.canvas import CanvasView


class MinimapView(QGraphicsView):
    """Pomniejszony podgląd całej mapy. Pokazuje tę samą scenę co płótno,
    więc nie trzeba niczego rysować drugi raz."""

    def __init__(self, canvas: CanvasView, parent=None):
        super().__init__(canvas.scene, parent)
        self.canvas = canvas
        # Minimapa tylko pokazuje mapę - nie zaznacza ani nie przesuwa obiektów
        self.setInteractive(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        self.setMinimumSize(150, 120)

        # Ramkę widocznego obszaru odświeżamy, gdy główny widok się przewija lub przybliża
        canvas.horizontalScrollBar().valueChanged.connect(self.viewport().update)
        canvas.verticalScrollBar().valueChanged.connect(self.viewport().update)
        canvas.zoom_changed.connect(self.viewport().update)
        # Nowa mapa może mieć inny rozmiar, więc trzeba ją ponownie dopasować
        canvas.scene.sceneRectChanged.connect(self.fit_map)

    def sizeHint(self) -> QSize:
        # Domyślnie QGraphicsView chce być tak duży jak scena, co rozpychałoby panel boczny
        return QSize(220, 160)

    def fit_map(self):
        self.fitInView(self.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_map()

    def drawForeground(self, painter: QPainter, rect):
        # Czerwona ramka = fragment mapy widoczny teraz na płótnie
        visible_area = self.canvas.mapToScene(self.canvas.viewport().rect()).boundingRect()
        pen = QPen(QColor("#ff4444"), 2)
        # Pióro "kosmetyczne" ma stałą grubość w pikselach niezależnie od skali minimapy
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(visible_area)

    def mousePressEvent(self, event: QMouseEvent):
        self._center_canvas(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._center_canvas(event)

    def _center_canvas(self, event: QMouseEvent):
        """Przesuwa główny widok tak, żeby kliknięty punkt był na środku."""
        self.canvas.centerOn(self.mapToScene(event.pos()))
