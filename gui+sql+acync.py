from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *
import sys
import traceback
import qasync
import asyncio
from analyse import process_img
import sql


file_path = ""
openWindows = []


def photoImport():
    global file_path
    path, _ = QFileDialog.getOpenFileName(Window, "CHOOSE PHOTO", '', "Images (*.jpg *.jfif *.jpeg *.bmp *.png)")
    if path:
        file_path = path
        pixmap = QPixmap(file_path)
        if pixmap.isNull():
            text.setText("Ошибка загрузки фото")
            return

        pixmap = pixmap.scaled(220, 180, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


        painter = QPainter()
        if painter.begin(pixmap):
            try:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing) #калибрововчная маска
                painter.setOpacity(0.5)
                pen = QPen(QColor(0, 255, 0))
                pen.setWidth(3)
                painter.setPen(pen)

                brush = QBrush(QColor(0, 255, 0))
                painter.setBrush(brush)

                brick_w = 80//2
                brick_h = 25//2

                x_pos = 10
                y_pos = max(pixmap.height() - brick_h - 10, 10)
                rect = QRect(x_pos, y_pos, brick_w, brick_h)
                painter.drawRect(rect)
            except Exception as e:
                print("ошибка рисования")
            finally:
                painter.end()
        else:
            print("err")
        photo.setPixmap(pixmap)
        text.setText("PHOTO LOADED")
        choose.setStyleSheet('background-color: green; color:white;')


    


@qasync.asyncSlot()
async def startwork(checked = False):
    try:
        if file_path and not photo.pixmap().isNull():
            text.setText('...')
            start.setEnabled(False)

            #расчеты в отдльный поток
            mask_bytes, plot_bytes, report_text, D_out, R2_out = await loop.run_in_executor(None, process_img, file_path)
    #запись в БД в отдельный потое
            await loop.run_in_executor(None, sql.save_result, file_path, D_out, R2_out)


            #все кончилось и репорт в окне
            text.setText(report_text)

            pm_mask = QPixmap() #маска
            pm_mask.loadFromData(mask_bytes)
            w1 = QLabel()
            w1.setWindowTitle("Маска")
            w1.setPixmap(pm_mask)
            w1.setScaledContents(True)
            w1.resize(600, 450)
            w1.show()

            pm_plot = QPixmap() #график
            pm_plot.loadFromData(plot_bytes)
            w2 = QLabel()
            w2.setWindowTitle("График")
            w2.setPixmap(pm_plot)
            w2.setScaledContents(True)
            w2.resize(600, 450)
            w2.show()

            openWindows.extend([w1, w2])
            start.setEnabled(True)
        else:
            text.setText("NO PHOTO")
    except Exception:
        start.setEnabled(True)
        text.setText(traceback.format_exc())

        

        
def exit_click():
    app.quit()

app = QApplication(sys.argv)
loop = qasync.QEventLoop(app)
asyncio.set_event_loop(loop)



Window = QWidget()
Window.resize(1020, 680)

#превью
photo = QLabel(Window)
photo.setStyleSheet('border: 1px solid gray;')
photo.setScaledContents(True)
photo.move(50, 150)
photo.resize(220, 180)

choose = QPushButton('CHOOSE PHOTO', Window) #кноспа выбора
choose.move(50, 100)
choose.resize(120, 30)

start = QPushButton('START', Window) #кнопка старта
start.move(510, 500)
start.resize(200, 40)

buttonExit = QPushButton('╳', Window) #кнопка выхода из программы 
buttonExit.setStyleSheet('background-color: red; color:white; font-size: 20px;')
buttonExit.move(1, 1)
buttonExit.resize(40, 30)


text = QLabel('', Window)
text.setWordWrap(True)
text.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
text.setStyleSheet('background-color: white; color:black; padding: 10px;')
text.move(300, 100)
text.resize(450, 360)

choose.clicked.connect(photoImport)
start.clicked.connect(startwork)
buttonExit.clicked.connect(exit_click)

sql.init_db()

Window.show()

with loop:
    loop.run_forever()
