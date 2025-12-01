from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import Qt, QRectF
from PyQt5.QtGui import QPainter, QPen, QColor, QFont
import math

class CircularProgressBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.value = 0
        self.maximum = 100
        self.size = 200
        self.progress_width = 15
        self.setMinimumSize(self.size, self.size)
        
        # Colors
        self.progress_color = QColor(52, 152, 219)  # Blue
        self.background_color = QColor(236, 240, 241)  # Light gray
        self.text_color = QColor(52, 73, 94)  # Dark gray
        
    def setValue(self, value):
        self.value = max(0, min(value, self.maximum))
        self.update()
        
    def setMaximum(self, maximum):
        self.maximum = maximum
        self.update()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Calculate center and radius
        center_x = self.width() // 2
        center_y = self.height() // 2
        radius = min(center_x, center_y) - self.progress_width // 2
        
        # Draw background circle
        painter.setPen(QPen(self.background_color, self.progress_width, Qt.SolidLine))
        painter.drawEllipse(center_x - radius, center_y - radius, 
                           radius * 2, radius * 2)
        
        # Draw progress arc
        if self.value > 0:
            painter.setPen(QPen(self.progress_color, self.progress_width, Qt.SolidLine))
            painter.setPen(QPen(self.progress_color, self.progress_width, Qt.SolidLine, Qt.RoundCap))
            
            # Calculate the angle for the progress
            angle = (self.value / self.maximum) * 360
            
            # Draw the progress arc
            rect = QRectF(center_x - radius, center_y - radius, 
                         radius * 2, radius * 2)
            painter.drawArc(rect, 90 * 16, -angle * 16)  # Start from top, clockwise
        
        # Draw text
        painter.setPen(self.text_color)
        font = QFont()
        font.setPointSize(20)
        font.setBold(True)
        painter.setFont(font)
        
        text = f"{self.value}%"
        text_rect = painter.boundingRect(self.rect(), Qt.AlignCenter, text)
        painter.drawText(text_rect, Qt.AlignCenter, text) 