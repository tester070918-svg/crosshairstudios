import sys, json, ctypes
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QSize
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton, QVBoxLayout,
    QHBoxLayout, QGridLayout, QTabWidget, QSlider, QColorDialog, QSpinBox,
    QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QCheckBox, QComboBox,
    QFrame, QGroupBox
)

APP_DIR = Path.home() / "AppData" / "Roaming" / "CrosshairStudio"
APP_DIR.mkdir(parents=True, exist_ok=True)
DATA_FILE = APP_DIR / "crosshairs.json"

DEFAULT = {
    "name": "Neon Green",
    "color": "#39ff14",
    "length": 22,
    "thickness": 5,
    "gap": 9,
    "dot": False,
    "outline": False,
    "outline_color": "#101010",
    "pixels": []
}

def load_profiles():
    try:
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception:
        return [DEFAULT.copy()]

def save_profiles(profiles):
    DATA_FILE.write_text(json.dumps(profiles, ensure_ascii=False, indent=2), encoding="utf-8")

class CrosshairCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(320, 320)
        self.cells = set()
        self.color = "#39ff14"
        self.brush = 1
        self.erase = False
        self.grid_n = 21

    def clear(self):
        self.cells.clear()
        self.update()

    def mousePressEvent(self, e):
        self.paint_cell(e.position().x(), e.position().y())

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.MouseButton.LeftButton:
            self.paint_cell(e.position().x(), e.position().y())

    def paint_cell(self, px, py):
        cell = min(self.width(), self.height()) / self.grid_n
        ox = (self.width() - cell*self.grid_n)/2
        oy = (self.height() - cell*self.grid_n)/2
        x, y = int((px-ox)//cell), int((py-oy)//cell)
        r = self.brush//2
        for yy in range(y-r, y-r+self.brush):
            for xx in range(x-r, x-r+self.brush):
                if 0 <= xx < self.grid_n and 0 <= yy < self.grid_n:
                    if self.erase:
                        self.cells.discard((xx, yy))
                    else:
                        self.cells.add((xx, yy))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#111925"))
        cell = min(self.width(), self.height()) / self.grid_n
        ox = (self.width()-cell*self.grid_n)/2
        oy = (self.height()-cell*self.grid_n)/2
        p.setPen(QPen(QColor("#293648"), 1))
        for i in range(self.grid_n+1):
            p.drawLine(int(ox+i*cell), int(oy), int(ox+i*cell), int(oy+self.grid_n*cell))
            p.drawLine(int(ox), int(oy+i*cell), int(ox+self.grid_n*cell), int(oy+i*cell))
        p.fillRect(int(ox+10*cell), int(oy+10*cell), int(cell), int(cell), QColor("#28496b"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.color))
        for x,y in self.cells:
            p.drawRect(int(ox+x*cell+1), int(oy+y*cell+1), max(1,int(cell-2)), max(1,int(cell-2)))

class Overlay(QWidget):
    def __init__(self):
        super().__init__()
        self.profile = DEFAULT.copy()
        self.enabled = False
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setWindowTitle("Crosshair overlay")
        self.setGeometry(QApplication.primaryScreen().geometry())
        self.set_click_through(True)
        self.hide()

    def set_click_through(self, enabled):
        if sys.platform != "win32":
            return
        try:
            hwnd = int(self.winId())
            GWL_EXSTYLE = -20
            WS_EX_LAYERED = 0x00080000
            WS_EX_TRANSPARENT = 0x00000020
            WS_EX_TOOLWINDOW = 0x00000080
            get_style = ctypes.windll.user32.GetWindowLongW
            set_style = ctypes.windll.user32.SetWindowLongW
            style = get_style(hwnd, GWL_EXSTYLE)
            style |= WS_EX_LAYERED | WS_EX_TOOLWINDOW
            if enabled:
                style |= WS_EX_TRANSPARENT
            else:
                style &= ~WS_EX_TRANSPARENT
            set_style(hwnd, GWL_EXSTYLE, style)
        except Exception:
            pass

    def apply_profile(self, profile):
        self.profile = profile.copy()
        self.update()

    def toggle(self):
        self.enabled = not self.enabled
        if self.enabled:
            self.setGeometry(QApplication.primaryScreen().geometry())
            self.show()
            self.raise_()
        else:
            self.hide()
        return self.enabled

    def paintEvent(self, event):
        if not self.enabled:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width()/2, self.height()/2
        color = QColor(self.profile.get("color", "#39ff14"))
        length = int(self.profile.get("length", 22))
        thick = int(self.profile.get("thickness", 5))
        gap = int(self.profile.get("gap", 9))
        if self.profile.get("outline", False):
            op = QPen(QColor(self.profile.get("outline_color", "#101010")), thick+2)
            op.setCapStyle(Qt.PenCapStyle.SquareCap)
            p.setPen(op)
            for x1,y1,x2,y2 in [(cx,cy-gap,cx,cy-gap-length),(cx,cy+gap,cx,cy+gap+length),
                                (cx-gap,cy,cx-gap-length,cy),(cx+gap,cy,cx+gap+length,cy)]:
                p.drawLine(int(x1),int(y1),int(x2),int(y2))
        pen = QPen(color, thick)
        pen.setCapStyle(Qt.PenCapStyle.SquareCap)
        p.setPen(pen)
        for x1,y1,x2,y2 in [(cx,cy-gap,cx,cy-gap-length),(cx,cy+gap,cx,cy+gap+length),
                            (cx-gap,cy,cx-gap-length,cy),(cx+gap,cy,cx+gap+length,cy)]:
            p.drawLine(int(x1),int(y1),int(x2),int(y2))
        if self.profile.get("dot", False):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color)
            p.drawEllipse(int(cx-thick/2), int(cy-thick/2), thick, thick)
        for x,y in self.profile.get("pixels", []):
            p.fillRect(int(cx+(x-10)*5-2), int(cy+(y-10)*5-2), 4, 4, color)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Crosshair Studio")
        self.resize(850, 650)
        self.setMinimumSize(760, 580)
        self.profiles = load_profiles()
        if not self.profiles:
            self.profiles = [DEFAULT.copy()]
        self.current_color = "#39ff14"
        self.overlay = Overlay()
        self.active_profile = self.profiles[0].copy()
        self._build_ui()
        self._load_profile(self.active_profile)
        self.hotkey_down = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check_hotkey)
        self.timer.start(35)

    def _build_ui(self):
        self.setStyleSheet("""
        QMainWindow,QWidget { background:#0b111a; color:#e7edf5; font-family:Segoe UI; }
        QTabWidget::pane { border:1px solid #293648; border-radius:8px; }
        QTabBar::tab { background:#151f2d; padding:11px 20px; margin-right:4px; border-radius:6px; }
        QTabBar::tab:selected { background:#24466a; color:#9bd0ff; }
        QGroupBox { border:1px solid #293648; border-radius:8px; margin-top:12px; padding:12px; font-weight:bold; }
        QGroupBox::title { subcontrol-origin:margin; left:12px; padding:0 5px; }
        QPushButton { background:#1b293a; border:1px solid #35475d; border-radius:7px; padding:9px 13px; }
        QPushButton:hover { background:#29415d; }
        QPushButton#primary { background:#267ed0; border-color:#267ed0; font-weight:bold; }
        QLineEdit,QListWidget,QComboBox,QSpinBox { background:#111a26; border:1px solid #35475d; border-radius:6px; padding:7px; }
        QSlider::groove:horizontal { height:5px; background:#344257; border-radius:2px; }
        QSlider::handle:horizontal { background:#5eb3ff; width:14px; margin:-5px 0; border-radius:7px; }
        QCheckBox { spacing:8px; }
        """)
        root=QWidget(); self.setCentralWidget(root); layout=QVBoxLayout(root)
        header=QHBoxLayout()
        title=QLabel("⌖  CROSSHAIR STUDIO"); title.setStyleSheet("font-size:21px;font-weight:800;color:#8bcaff")
        subtitle=QLabel("  WINDOWS 10 / 11"); subtitle.setStyleSheet("color:#8292a8")
        header.addWidget(title); header.addWidget(subtitle); header.addStretch()
        self.status=QLabel("● OVERLAY OFF"); self.status.setStyleSheet("color:#ffb36b;font-weight:bold")
        header.addWidget(self.status); layout.addLayout(header)
        tabs=QTabWidget(); layout.addWidget(tabs)
        editor=QWidget(); tabs.addTab(editor,"✎  Редактор")
        el=QHBoxLayout(editor)
        left=QVBoxLayout(); el.addLayout(left,2)
        left.addWidget(QLabel("Рисуй собственный прицел по клеткам"))
        self.canvas=CrosshairCanvas(); left.addWidget(self.canvas,1)
        row=QHBoxLayout()
        clear=QPushButton("Очистить холст"); clear.clicked.connect(self.canvas.clear); row.addWidget(clear)
        undo=QPushButton("Ластик"); undo.clicked.connect(self.toggle_eraser); row.addWidget(undo)
        left.addLayout(row)
        right=QVBoxLayout(); el.addLayout(right,1)
        form=QGroupBox("Форма прицела"); fl=QVBoxLayout(form)
        self.name=QLineEdit(); self.name.setPlaceholderText("Название прицела"); fl.addWidget(QLabel("Название")); fl.addWidget(self.name)
        self.color_btn=QPushButton("Выбрать цвет"); self.color_btn.clicked.connect(self.pick_color); fl.addWidget(self.color_btn)
        self.length= self.add_slider(fl,"Длина линий",2,70,22)
        self.thickness=self.add_slider(fl,"Толщина",1,15,5)
        self.gap=self.add_slider(fl,"Пустая середина",0,45,9)
        self.dot=QCheckBox("Точка в центре"); fl.addWidget(self.dot)
        self.outline=QCheckBox("Чёрная обводка"); fl.addWidget(self.outline)
        right.addWidget(form)
        self.brush=QSpinBox(); self.brush.setRange(1,5); self.brush.setValue(1)
        right.addWidget(QLabel("Толщина пиксельной кисти")); right.addWidget(self.brush)
        self.eraser=QCheckBox("Режим ластика"); self.eraser.toggled.connect(lambda v:setattr(self.canvas,"erase",v)); right.addWidget(self.eraser)
        apply=QPushButton("▶  ПРИМЕНИТЬ НА ЭКРАН"); apply.setObjectName("primary"); apply.clicked.connect(self.apply_overlay); right.addWidget(apply)
        save=QPushButton("＋  Сохранить в библиотеку"); save.clicked.connect(self.save_profile); right.addWidget(save)
        right.addStretch()
        library=QWidget(); tabs.addTab(library,"▦  Библиотека")
        ll=QHBoxLayout(library); self.list=QListWidget(); ll.addWidget(self.list,1)
        actions=QVBoxLayout(); ll.addLayout(actions)
        for label,fn in [("Загрузить",self.load_selected),("Удалить",self.delete_selected),("Применить",self.apply_selected)]:
            b=QPushButton(label); b.clicked.connect(fn); actions.addWidget(b)
        actions.addStretch(); self.refresh_library()
        helpw=QWidget(); tabs.addTab(helpw,"ⓘ  Помощь")
        hl=QVBoxLayout(helpw)
        info=QLabel(
            "F8 — включить / выключить прицел (глобальная клавиша).\\n\\n"
            "Прицел рисуется прозрачным окном поверх остальных окон и не перехватывает мышь.\\n\\n"
            "Для лучшей совместимости с играми используй режим «Оконный без рамки» (Borderless). "
            "Некоторые игры и античиты блокируют сторонние оверлеи — совместимость не гарантируется.\\n\\n"
            "Прицел не внедряется в игру и не меняет её файлы."
        ); info.setWordWrap(True); info.setStyleSheet("font-size:14px;line-height:1.5"); hl.addWidget(info); hl.addStretch()
        footer=QLabel("F8  •  CLICK-THROUGH OVERLAY  •  YOUR CROSSHAIR, YOUR STYLE"); footer.setStyleSheet("color:#71839b;padding:8px")
        layout.addWidget(footer)

    def add_slider(self, layout, title, low, high, value):
        layout.addWidget(QLabel(title))
        s=QSlider(Qt.Orientation.Horizontal); s.setRange(low,high); s.setValue(value)
        label=QLabel(str(value)); s.valueChanged.connect(lambda v,label=label:label.setText(str(v)))
        row=QHBoxLayout(); row.addWidget(s); row.addWidget(label); layout.addLayout(row)
        return s

    def toggle_eraser(self, checked=None):
        self.eraser.setChecked(not self.eraser.isChecked())

    def pick_color(self):
        c=QColorDialog.getColor(QColor(self.current_color),self,"Цвет прицела")
        if c.isValid():
            self.current_color=c.name()
            self.canvas.color=self.current_color; self.canvas.update()
            self.color_btn.setText("Цвет: "+self.current_color)

    def _profile_from_ui(self):
        return {"name":self.name.text().strip() or "Мой прицел","color":self.current_color,
                "length":self.length.value(),"thickness":self.thickness.value(),"gap":self.gap.value(),
                "dot":self.dot.isChecked(),"outline":self.outline.isChecked(),"outline_color":"#101010",
                "pixels":[list(p) for p in sorted(self.canvas.cells)]}

    def _load_profile(self,p):
        self.active_profile=p.copy()
        self.name.setText(p.get("name","Мой прицел"))
        self.current_color=p.get("color","#39ff14")
        self.canvas.color=self.current_color
        self.color_btn.setText("Цвет: "+self.current_color)
        self.length.setValue(p.get("length",22)); self.thickness.setValue(p.get("thickness",5))
        self.gap.setValue(p.get("gap",9)); self.dot.setChecked(p.get("dot",False))
        self.outline.setChecked(p.get("outline",False))
        self.canvas.cells={tuple(x) for x in p.get("pixels",[])}
        self.canvas.update()

    def save_profile(self):
        p=self._profile_from_ui()
        self.profiles=[x for x in self.profiles if x.get("name")!=p["name"]]
        self.profiles.insert(0,p); save_profiles(self.profiles); self.refresh_library()
        QMessageBox.information(self,"Сохранено","Прицел сохранён в библиотеку.")

    def refresh_library(self):
        if not hasattr(self,"list"): return
        self.list.clear()
        for p in self.profiles: self.list.addItem(QListWidgetItem(p.get("name","Без названия")))

    def selected(self):
        i=self.list.currentRow()
        return self.profiles[i] if 0<=i<len(self.profiles) else None

    def load_selected(self):
        p=self.selected()
        if p: self._load_profile(p)

    def apply_selected(self):
        p=self.selected()
        if p: self._load_profile(p); self.apply_overlay()

    def delete_selected(self):
        i=self.list.currentRow()
        if 0<=i<len(self.profiles):
            del self.profiles[i]; save_profiles(self.profiles); self.refresh_library()

    def apply_overlay(self):
        p=self._profile_from_ui()
        self.overlay.apply_profile(p)
        if not self.overlay.enabled:
            self.overlay.toggle()
        self.status.setText("● OVERLAY ON"); self.status.setStyleSheet("color:#75dfa4;font-weight:bold")

    def check_hotkey(self):
        if sys.platform!="win32": return
        down=bool(ctypes.windll.user32.GetAsyncKeyState(0x77)&0x8000) # F8
        if down and not self.hotkey_down:
            active=self.overlay.toggle()
            self.status.setText("● OVERLAY ON" if active else "● OVERLAY OFF")
            self.status.setStyleSheet("color:#75dfa4;font-weight:bold" if active else "color:#ffb36b;font-weight:bold")
        self.hotkey_down=down

    def closeEvent(self,event):
        self.overlay.hide()
        event.accept()

if __name__=="__main__":
    app=QApplication(sys.argv)
    app.setApplicationName("Crosshair Studio")
    w=MainWindow(); w.show()
    sys.exit(app.exec())
