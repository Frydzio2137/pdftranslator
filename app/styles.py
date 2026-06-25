"""
styles.py
---------
Arkusz stylow (QSS) odwzorowujacy ciemny, fioletowo-niebieski motyw
z oryginalnej wersji macOS (gradient tla, przyciski z poswiata przy hover).
"""

DARK_PURPLE_BLUE_QSS = """
QWidget {
    background-color: #0b0a14;
    color: #f2f2f7;
    font-family: "Segoe UI", "SF Pro Text", Arial, sans-serif;
    font-size: 14px;
}

QMainWindow {
    background-color: #0b0a14;
}

#HeaderTitle {
    font-size: 26px;
    font-weight: 700;
    color: #c9a6ff;
}

#HeaderSubtitle {
    font-size: 13px;
    color: #9a96b3;
}

QPushButton#ModeButton {
    background-color: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 14px;
    padding: 16px;
    font-size: 15px;
    font-weight: 600;
    color: white;
    text-align: left;
    min-height: 40px;
}
QPushButton#ModeButton:hover {
    background-color: rgba(130, 90, 220, 0.35);
    border: 1px solid rgba(170, 120, 255, 0.7);
}
QPushButton#ModeButton:pressed {
    background-color: rgba(130, 90, 220, 0.55);
}

QPushButton#PrimaryButton {
    background-color: #7d4fe0;
    border: none;
    border-radius: 12px;
    padding: 14px;
    font-size: 15px;
    font-weight: 700;
    color: white;
}
QPushButton#PrimaryButton:hover {
    background-color: #9468f0;
}
QPushButton#PrimaryButton:disabled {
    background-color: #4a4560;
    color: #918da3;
}

QPushButton#SecondaryButton {
    background-color: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.2);
    border-radius: 10px;
    padding: 10px 16px;
    font-size: 13px;
    color: white;
}
QPushButton#SecondaryButton:hover {
    background-color: rgba(255, 255, 255, 0.16);
}

QPushButton#DangerButton {
    background-color: rgba(220, 70, 70, 0.25);
    border: 1px solid rgba(220, 70, 70, 0.6);
    border-radius: 10px;
    padding: 10px 16px;
    color: #ffb3b3;
}
QPushButton#DangerButton:hover {
    background-color: rgba(220, 70, 70, 0.4);
}

#CardFrame {
    background-color: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(150, 110, 255, 0.35);
    border-radius: 16px;
}

QProgressBar {
    background-color: rgba(255, 255, 255, 0.08);
    border: none;
    border-radius: 8px;
    height: 16px;
    text-align: center;
    color: white;
}
QProgressBar::chunk {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #7d4fe0, stop:1 #4fa3e0);
    border-radius: 8px;
}

QLabel#StatusLabel {
    color: #b7b2cf;
    font-size: 13px;
}

QLabel#ErrorLabel {
    color: #ff8a8a;
    font-size: 13px;
}
"""
