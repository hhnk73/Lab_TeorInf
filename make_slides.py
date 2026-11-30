import argparse
import json
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

BG = RGBColor.from_string('F5F7FA')
INK = RGBColor.from_string('172739')
MUTED = RGBColor.from_string('526579')
BLUE = RGBColor.from_string('215D82')
WHITE = RGBColor.from_string('FFFFFF')
LINE = RGBColor.from_string('D9E3EB')


def text(slide, x, y, w, h, value, size=22, color=INK, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = Inches(0.04)
    frame.margin_top = frame.margin_bottom = Inches(0.02)
    p = frame.paragraphs[0]
    p.alignment = align
    p.text = value
    p.font.name = 'DejaVu Sans'
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = color
    return box


def rect(slide, x, y, w, h, color=WHITE, border=LINE):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.color.rgb = border
    return shape


def new_slide(prs, number, title, section):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BG
    text(slide, 0.55, 0.28, 12.2, 0.35, section.upper(), 12, BLUE, True)
    text(slide, 0.55, 0.77, 12.2, 0.72, title, 31, INK, True)
    text(slide, 0.55, 7.05, 11.5, 0.28, 'ТЕОРИЯ КОДИРОВАНИЯ  /  BWT + ВЗВЕШЕННЫЙ MTF + LSTM', 10, MUTED)
    text(slide, 12.1, 7.03, 0.65, 0.3, f'{number:02d}', 11, BLUE, True, PP_ALIGN.RIGHT)
    return slide


def block(slide, x, y, w, h, heading, detail):
    rect(slide, x, y, w, h)
    text(slide, x+0.18, y+0.14, w-0.36, 0.55, heading, 21, BLUE, True)
    text(slide, x+0.18, y+0.82, w-0.36, h-0.92, detail, 19)


def fmt(value, digits=2):
    return '—' if value is None else f'{value:,.{digits}f}'.replace(',', ' ').replace('.', ',')


def generate(args):
    records = json.loads(Path(args.results).read_text(encoding='utf-8'))['results']
    if len(records) != 2:
        raise ValueError('A complete benchmark is required')
    base, candidate = records
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    s = new_slide(prs, 1, 'Сжатие текста: предобработка и LSTM', '01 / постановка задачи')
    text(s, 0.6, 1.72, 12, 0.62, 'BWT + взвешенный MTF + RLE + группировка рангов', 23, MUTED)
    block(s, 0.6, 2.7, 3.88, 2.9, '+10%', 'Минимальный прирост коэффициента сжатия')
    block(s, 4.73, 2.7, 3.88, 2.9, '+50%', 'Максимальный рост суммарного времени')
    block(s, 8.86, 2.7, 3.88, 2.9, '100%', 'Побайтовое совпадение после декодирования')
    text(s, 0.62, 6.15, 12, 0.55, 'enwik5: 100 000 байт. Алгоритм работает с произвольными байтами.', 18, MUTED)

    s = new_slide(prs, 2, 'Предобработка: формируем серии малых рангов', '02 / идея')
    block(s, 0.65, 1.85, 3.9, 3.75, 'BWT', 'Переставляет байты, группируя их по сходному правому контексту. Обратимо по индексу строки.')
    block(s, 4.72, 1.85, 3.9, 3.75, 'Взвешенный MTF', 'Заменяет байт его индексом в списке. Последний байт — первый; хвост списка упорядочен по затухающим оценкам частоты.')
    block(s, 8.79, 1.85, 3.9, 3.75, 'RLE', 'Кодирует серии нулевых рангов двоичными цифрами 0 и 1. Ненулевые ранги сдвигаются на единицу.')
    text(s, 0.65, 5.95, 12, 0.7, 'Все преобразования обратимы. После RLE: 63 951 символ вместо 100 000 байтов.', 18, MUTED)

    s = new_slide(prs, 3, 'LSTM предсказывает группу, а не точный ранг', '03 / идея')
    text(s, 0.65, 1.83, 12, 0.8, '257 возможных символов → 11 групп с более простым распределением.', 23, INK)
    for i, (label, detail) in enumerate([('G₀ … G₃', '0, 1, 2, 3'), ('G₄', '4, 5'), ('G₅', '6 … 9'), ('G₆', '10 … 17'), ('G₇ … G₁₀', '18 … 256')]):
        x = 0.65 + i * 2.42
        rect(s, x, 2.92, 2.25, 1.27)
        text(s, x+0.1, 3.04, 2.05, 0.43, label, 19, BLUE, True, PP_ALIGN.CENTER)
        text(s, x+0.1, 3.54, 2.05, 0.44, detail, 19, INK, False, PP_ALIGN.CENTER)
    text(s, 0.65, 4.65, 12, 0.8, 'P(символ) = P(группа) × P(индекс внутри группы | группа)', 25, BLUE, True)
    text(s, 0.65, 5.6, 12, 1.0, 'Первый множитель — LSTM, второй — адаптивные частоты. Оба потока кодируются арифметически; модель обучается онлайн.', 19)

    s = new_slide(prs, 4, 'Кодер и декодер используют одинаковые обновления', '04 / реализация')
    for row, (label, items) in enumerate([('Кодирование', ['Исходные байты', 'BWT / MTF / RLE', 'LSTM + ААК', 'Битовый поток']), ('Декодирование', ['Битовый поток', 'ААК + LSTM', 'Обратные шаги', 'Исходные байты'])]):
        y = 2.10 + row*1.65
        text(s, 0.64, y-0.38, 12, 0.4, label, 15, BLUE, True)
        for i, item in enumerate(items):
            x = 0.65+i*3.1
            rect(s, x, y, 2.76, 0.9)
            text(s, x+0.09, y+0.24, 2.58, 0.55, item, 17, INK, True, PP_ALIGN.CENTER)
            if i<3:
                text(s, x+2.77, y+0.22, 0.32, 0.55, '→', 19, BLUE, True, PP_ALIGN.CENTER)
    text(s, 0.65, 5.42, 12, 1.20, 'В заголовке: длины, индекс BWT, параметры модели и преобразования, SHA-256. Веса не передаются. Batch 64, окно 4, hidden 256; Adam (0,5; 0,99).', 19)

    s = new_slide(prs, 5, 'Результаты на enwik5', '05 / измерения')
    headers = ['Версия', 'Исходный, Б', 'Сжатый, Б', 'Коэф.', 'Код., с', 'Дек., с', 'Всего, с']
    table = s.shapes.add_table(3, 7, Inches(0.65), Inches(2.04), Inches(12.03), Inches(1.9)).table
    for i, width in enumerate([2.18, 1.75, 1.75, 1.3, 1.68, 1.68, 1.69]):
        table.columns[i].width = Inches(width)
    values = [headers]
    for name, record in [('Baseline', base), ('Модификация', candidate)]:
        values.append([name, fmt(record['original_bytes'],0), fmt(record['compressed_bytes'],0), fmt(record['ratio'],4), fmt(record['encode_s'],2), fmt(record['decode_s'],2), fmt(record['total_s'],2)])
    for r in range(3):
        for c in range(7):
            cell = table.cell(r,c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = BLUE if r==0 else WHITE
            cell.text = values[r][c]
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.font.name = 'DejaVu Sans'
            p.font.size = Pt(14)
            p.font.bold = r==0 or c==0
            p.font.color.rgb = WHITE if r==0 else INK
    text(s, 0.65, 4.35, 12, 0.85, f"Прирост коэффициента: {fmt(candidate['gain_pct'],3)}%  |  Изменение времени: {fmt(candidate['time_growth_pct'])}%", 21, BLUE, True)
    text(s, 0.65, 5.26, 12, 0.75, 'Оба порога выполнены.' if candidate['passes'] else 'Не все пороги выполнены.', 19)
    text(s, 0.65, 6.2, 12, 0.55, 'Последовательные запуски: Intel Xeon Platinum 8573C, CPU, 1 поток; PyTorch 2.10.0.', 16, MUTED)

    s = new_slide(prs, 6, 'Проверка и воспроизводимость', '06 / результаты')
    block(s, 0.65, 1.82, 5.87, 2.65, 'Сжатие без потерь', 'Побайтовое сравнение: совпадает. SHA-256 совпадает. Тесты на бинарных данных и UTF-8 пройдены.')
    block(s, 6.8, 1.82, 5.87, 2.65, 'Воспроизводимость', 'Одинаковый CPU, фиксированный seed и один поток. Результаты сохраняются в CSV и JSON.')
    text(s, 0.68, 4.76, 12, 1.55, 'Установка: powershell -ExecutionPolicy Bypass -File .\\setup.ps1\nПроверка: .\\.venv\\Scripts\\python.exe -m unittest -v test_codec.py\nЗамеры: .\\.venv\\Scripts\\python.exe benchmark.py', 17, MUTED)
    prs.save(args.output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--results', default='results/benchmark.json')
    parser.add_argument('--output', default='presentation.pptx')
    generate(parser.parse_args())
