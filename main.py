import sys
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QLabel, QHBoxLayout, QFrame
from PyQt5.QtGui import QFont, QPalette, QBrush, QPixmap, QIcon, QCursor
from PyQt5.QtCore import Qt, QSize
import subprocess

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()

        # Set window properties
        self.setFixedSize(1920, 1080)
        self.setWindowTitle("Integrated Signal Processing Suite")

        # Set background image and scale to fit
        palette = QPalette()
        background = QPixmap("C:/Users/DELL/Desktop/Signal Processing Project/QTWallpaper.jpg").scaled(self.size(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        palette.setBrush(QPalette.Background, QBrush(background))
        self.setPalette(palette)

        # Create a gradient overlay box on top of the background
        overlay = QFrame(self)
        overlay.setStyleSheet("""
            background-color: qlineargradient(spread:pad, x1:0, y1:1, x2:1, y2:0, 
            stop:0 rgba(0, 0, 0, 77), stop:1 rgba(6, 0, 15, 230));
        """)
        overlay.setGeometry(0, 0, 1920, 1080)

        # Create layout
        layout = QVBoxLayout()
        layout.setContentsMargins(500, 150, 500, 150)  # Adjust margins for padding

        # Create title labels with no space between them
        title_line1 = QLabel("Integrated Signal Processing Suite for")
        title_line1.setFont(QFont("Segoe UI", 24))  # Reduced font size, no bold
        title_line1.setStyleSheet("color: white;")
        title_line1.setAlignment(Qt.AlignCenter)

        title_line2 = QLabel('Music Transcription & Signal Analysis')
        title_line2.setFont(QFont("Segoe UI", 30, QFont.Bold))  # Keep bold for second line only
        title_line2.setStyleSheet("color: white;")
        title_line2.setAlignment(Qt.AlignCenter)

        # Style the ampersand separately and make sure it's not bold
        title_line2.setText('<span style="font-size:30pt">Music Transcription </span>'
                            '<span style="font-size:24pt; font-weight: normal;">&</span> '
                            '<span style="font-size:30pt">Signal Analysis</span>')

        # Add title labels to the layout without spacing between them
        layout.addWidget(title_line1)
        layout.addWidget(title_line2)
        layout.addSpacing(50)  # Ensure minimal spacing

        # Create buttons with icons, reduce button width to 45% of the screen
        buttons = [
            ("Transcribe Music from Audio file", "transcribe.py", "C:/Users/DELL/Desktop/Signal Processing Project/icons/icon1.png"),
            ("Import and Play MIDI Files", "midiplay.py", "C:/Users/DELL/Desktop/Signal Processing Project/icons/icon2.png"),
            ("Convert MIDI into Sheet Music", "sheet.py", "C:/Users/DELL/Desktop/Signal Processing Project/icons/icon3.png"),
            ("Music Processing Studio", "daw.py", "C:/Users/DELL/Desktop/Signal Processing Project/icons/icon4.png")
        ]

        for text, script, icon in buttons:
            button_layout = QHBoxLayout()
            button = QPushButton()
            button.setCursor(QCursor(Qt.PointingHandCursor))  # Change cursor to hand when hovering
            
            # Set button style
            button.setStyleSheet("""
                QPushButton {
                    background-color: qlineargradient(spread:pad, x1:0, y1:0.296, x2:1, y2:0.704, 
                    stop:0 rgba(204, 0, 191, 151), stop:0.333333 rgba(138, 29, 224, 89), 
                    stop:0.680751 rgba(101, 44, 223, 82), stop:1 rgba(62, 62, 255, 163));
                    font: 800 14pt "Gotham";
                    padding: 20px 5px;
                    border: 1px solid rgba(255,255,255,0.1);
                    border-radius: 20px;
                    color: rgba(255,255,255,0.8);
                    max-width: 550;  
                }
                QPushButton:hover {
                    border: 2px solid rgba(255, 254, 252, 105);
                    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, 
                    stop:0 rgba(188, 40, 126, 186), stop:1 rgba(105, 0, 255, 208));
                }
            """)
            button.setMinimumHeight(100)

            # Create an internal layout to manage icon and text alignment
            # Create an internal layout to manage icon and text alignment
            inner_layout = QHBoxLayout()
            inner_layout.setContentsMargins(25, 0, 40, 0)  # Left-align the icon

            # Add the icon label
            icon_label = QLabel()
            icon_label.setPixmap(QPixmap(icon).scaled(45, 45, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            inner_layout.addWidget(icon_label)

            # Add stretch before the text
            inner_layout.addStretch()

            # Add a text label for the button's text
            text_label = QLabel(text)
            text_label.setFont(QFont("Gotham", 14, QFont.Bold))
            text_label.setStyleSheet("color: rgba(255,255,255,0.8);")
            inner_layout.addWidget(text_label, alignment=Qt.AlignCenter)

            # Add stretch after the text to center it
            inner_layout.addStretch()

            # Add the inner layout to the button
            button.setLayout(inner_layout)


            # Connect button to the script
            button.clicked.connect(lambda _, script=script: self.open_script(script))
            button_layout.addWidget(button)
            layout.addLayout(button_layout)
            layout.addSpacing(200)  # Add more vertical space between buttons

        # Set layout
        self.setLayout(layout)

    def open_script(self, script_name):
        subprocess.Popen(["python", script_name])
        self.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.show()
    sys.exit(app.exec_())
