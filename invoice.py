#!/usr/bin/env python3
"""Делает из таблицы счета на оплату и акты в PDF.

Одна строка таблицы — одна позиция. Строки с одинаковым номером попадают в один документ.
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import tomllib
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from xml.sax.saxutils import escape

FONTS = Path(__file__).with_name("fonts")
MONTHS = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()
COLUMNS = {
    "number": ("номер", "№", "счет", "номер счета"),
    "date": ("дата",),
    "client": ("клиент", "покупатель", "заказчик"),
    "client_id": ("бин", "иин", "инн", "бин/иин"),
    "address": ("адрес",),
    "title": ("услуга", "товар", "наименование", "позиция"),
    "unit": ("ед", "единица", "ед. изм."),
    "count": ("количество", "кол-во", "кол"),
    "price": ("цена",),
    "due": ("оплатить до", "срок"),
}
NAMES = {"number": "Номер", "client": "Клиент", "title": "Услуга", "count": "Количество", "price": "Цена"}


class InvoiceError(Exception):
    pass


# ---------- числа и слова ----------
def plural(n: int, one: str, few: str, many: str) -> str:
    n = abs(n) % 100
    if 10 < n < 20:
        return many
    return one if n % 10 == 1 else few if 1 < n % 10 < 5 else many


def in_words(n: int, female: bool = False) -> str:
    """1234 → «одна тысяча двести тридцать четыре»"""
    if n == 0:
        return "ноль"
    ones = "- один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать".split()
    tens = "- - двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто".split()
    hundreds = "- сто двести триста четыреста пятьсот шестьсот семьсот восемьсот девятьсот".split()
    scales = [None, ("тысяча", "тысячи", "тысяч"), ("миллион", "миллиона", "миллионов"), ("миллиард", "миллиарда", "миллиардов"), ("триллион", "триллиона", "триллионов")]
    words, level = [], 0
    while n:
        n, part = divmod(n, 1000)
        if part:
            chunk = [hundreds[part // 100]] if part >= 100 else []
            rest = part % 100
            if rest >= 20:
                chunk.append(tens[rest // 10])
                rest %= 10
            if rest:
                chunk.append({1: "одна", 2: "две"}.get(rest, ones[rest]) if (female if level == 0 else level == 1) else ones[rest])
            if level:
                chunk.append(plural(part, *scales[level]))
            words = chunk + words
        level += 1
        if level > 4 and n:
            raise InvoiceError("Слишком большая сумма")
    return " ".join(words)


CURRENCIES = {
    "KZT": ("₸", ("тенге", "тенге", "тенге"), ("тиын", "тиына", "тиынов"), False),
    "RUB": ("₽", ("рубль", "рубля", "рублей"), ("копейка", "копейки", "копеек"), False),
    "USD": ("$", ("доллар США", "доллара США", "долларов США"), ("цент", "цента", "центов"), False),
}


def total_in_words(total: Decimal, currency: str) -> str:
    _, whole, part, female = CURRENCIES[currency]
    n, cents = int(total), int((total % 1) * 100)
    text = f"{in_words(n, female)} {plural(n, *whole)} {cents:02d} {plural(cents, *part)}"
    return text[0].upper() + text[1:]


cents = lambda x: x.quantize(Decimal("0.01"), ROUND_HALF_UP)


def money(x: Decimal) -> str:
    return f"{x:,.2f}".replace(",", "\u00a0").replace(".", ",")


def amount(x: Decimal) -> str:
    return f"{x.normalize():f}".replace(".", ",")


# ---------- данные ----------
@dataclass
class Line:
    title: str
    count: Decimal
    price: Decimal
    unit: str = "усл."

    @property
    def total(self) -> Decimal:
        return cents(self.count * self.price)


@dataclass
class Invoice:
    number: str
    day: date
    client: str
    client_id: str = ""
    address: str = ""
    due: date | None = None
    lines: list[Line] = field(default_factory=list)

    @property
    def total(self) -> Decimal:
        return sum((x.total for x in self.lines), Decimal(0))

    def vat(self, rate: Decimal) -> Decimal:
        """НДС, который уже сидит в сумме"""
        return cents(self.total * rate / (100 + rate))


def read_seller(path: Path) -> dict:
    try:
        s = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise InvoiceError(f"Нет файла {path}. Возьмите за основу seller.example.toml") from None
    except tomllib.TOMLDecodeError as e:
        raise InvoiceError(f"Ошибка в {path.name}: {e}") from None
    for key in ("name", "id", "bank", "account"):
        if not s.get(key):
            raise InvoiceError(f"В {path.name} не заполнено поле {key}")
    s.setdefault("currency", "KZT")
    if s["currency"] not in CURRENCIES:
        raise InvoiceError(f"Валюта {s['currency']} не поддерживается, есть {', '.join(CURRENCIES)}")
    s["vat"] = Decimal(str(s.get("vat", 0)))
    if not 0 <= s["vat"] < 100:
        raise InvoiceError("Ставка vat должна быть от 0 до 100")
    s["folder"] = path.resolve().parent
    for key in ("signature", "logo"):
        if s.get(key) and not (s["folder"] / s[key]).is_file():
            raise InvoiceError(f"Нет картинки {s[key]}, она указана в {path.name}")
    return s


def number(value, name: str) -> Decimal:
    text = re.sub(r"[\s\u00a0\u202f₸₽$]", "", str(value)).replace(",", ".")
    try:
        result = Decimal(text)
    except InvalidOperation:
        raise InvoiceError(f"{name}: «{value}» не число") from None
    if not result.is_finite() or result <= 0:
        raise InvoiceError(f"{name} должно быть больше нуля")
    return result


def day(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    for form in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y", "%d.%m.%y"):
        try:
            return datetime.strptime(str(value).strip(), form).date()
        except ValueError:
            pass
    raise InvoiceError(f"Дата «{value}» не распознана, пишите 31.12.2026")


def read_rows(path: Path) -> list[list]:
    if not path.is_file():
        raise InvoiceError(f"Нет файла {path}")
    if path.suffix.lower() == ".xlsx":
        from openpyxl import load_workbook

        try:
            book = load_workbook(path, read_only=True, data_only=True)
            try:
                return [list(r) for r in book.active.iter_rows(values_only=True)]
            finally:
                book.close()  # иначе в Windows таблица останется занятой
        except Exception as e:  # noqa: BLE001 openpyxl бросает что угодно на битом файле
            raise InvoiceError(f"{path.name} не открывается: {e}") from None
    data = path.read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1251")
    head = text.split("\n", 1)[0]
    return list(csv.reader(io.StringIO(text), delimiter=max(";,\t", key=head.count)))


def read_invoices(path: Path) -> list[Invoice]:
    rows = read_rows(path)
    clean = lambda v: "" if v is None else str(int(v)) if isinstance(v, float) and v.is_integer() else " ".join(str(v).split())
    head = [clean(x).lower().replace("ё", "е").rstrip(".:") for x in rows[0]] if rows else []
    where = {key: next(i for i, h in enumerate(head) if h in names) for key, names in COLUMNS.items() if any(h in names for h in head)}
    if missing := [NAMES[k] for k in NAMES if k not in where]:
        raise InvoiceError(f"В таблице нет колонок: {', '.join(missing)}")
    invoices: OrderedDict[str, Invoice] = OrderedDict()
    errors = []
    for n, row in enumerate(rows[1:], 2):
        cell = lambda key: row[where[key]] if key in where and where[key] < len(row) else None
        if not any(clean(v) for v in row):
            continue
        try:
            key, title = clean(cell("number")), clean(cell("title"))
            if not key or not title:
                raise InvoiceError("нужны номер и услуга")
            if key not in invoices:
                if not clean(cell("client")):
                    raise InvoiceError("в первой строке счёта нужен клиент")
                invoices[key] = Invoice(key, day(cell("date")) if clean(cell("date")) else date.today(), clean(cell("client")), clean(cell("client_id")), clean(cell("address")), day(cell("due")) if clean(cell("due")) else None)
            inv = invoices[key]
            if clean(cell("client")) not in ("", inv.client):
                raise InvoiceError(f"у счёта {key} два разных клиента: {inv.client} и {clean(cell('client'))}")
            inv.lines.append(Line(title, number(cell("count"), "Количество"), cents(number(cell("price"), "Цена")), clean(cell("unit")) or "усл."))
        except InvoiceError as e:
            errors.append(f"строка {n}: {e}")
    if errors:
        raise InvoiceError("Документы не созданы, исправьте таблицу:\n  " + "\n  ".join(errors))
    if not invoices:
        raise InvoiceError("В таблице нет ни одной строки")
    return list(invoices.values())


# ---------- PDF ----------
def render(inv: Invoice, seller: dict, act: bool = False) -> bytes:
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    if "Onest" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("Onest", FONTS / "Onest-Regular.ttf"))
        pdfmetrics.registerFont(TTFont("Onest-Bold", FONTS / "Onest-Bold.ttf"))
    ink, soft, line = HexColor("#15181d"), HexColor("#5d6673"), HexColor("#c9d0d9")
    try:
        accent = HexColor(seller.get("color", "#1f4fd8"))
    except ValueError:
        raise InvoiceError("Поле color: нужен цвет вида #1f4fd8") from None

    def P(text, size=9.5, bold=False, color=ink, align=0, lead=1.4):
        style = ParagraphStyle("p", fontName="Onest-Bold" if bold else "Onest", fontSize=size, leading=size * lead, textColor=color, alignment=align, splitLongWords=1)
        return Paragraph(escape(str(text)).replace("\n", "<br/>"), style)

    width = A4[0] - 36 * mm
    sign, *_ = CURRENCIES[seller["currency"]]
    written = lambda d: f"{d.day} {MONTHS[d.month - 1]} {d.year} г."
    kind = "Акт выполненных работ" if act else "Счёт на оплату"

    def picture(name, w, h):
        img = Image(str(seller["folder"] / name))
        k = min(w / img.imageWidth, h / img.imageHeight)
        img.drawWidth, img.drawHeight, img.hAlign = img.imageWidth * k, img.imageHeight * k, "LEFT"
        return img

    story = []
    if seller.get("logo"):
        story += [picture(seller["logo"], 50 * mm, 18 * mm), Spacer(1, 6 * mm)]
    story += [P(f"{kind} № {inv.number}", 21, True, lead=1.15), Spacer(1, 1.5 * mm), P(f"от {written(inv.day)}", 11, color=soft), Spacer(1, 8 * mm)]

    def party(title, name, id_, address, more=""):
        rest = "\n".join(x for x in (f"{seller.get('id_name', 'БИН/ИИН')} {id_}" if id_ else "", address, more) if x)
        return [P(title, 8.5, color=soft), P(name, 11, True), P(rest, 9)]

    half = width / 2
    plain = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]
    contacts = ", ".join(x for x in (seller.get("phone"), seller.get("email")) if x)
    story.append(Table([[party("Исполнитель", seller["name"], seller["id"], seller.get("address", ""), contacts), party("Заказчик", inv.client, inv.client_id, inv.address)]], [half, half], style=plain))
    story.append(Spacer(1, 7 * mm))
    if not act:
        bank = [("Банк", seller["bank"]), ("Счёт", seller["account"]), ("БИК", seller.get("bic", "")), ("Кбе", seller.get("kbe", "")), ("КНП", seller.get("knp", ""))]
        bank = [x for x in bank if x[1]]
        share = {"Банк": 30, "Счёт": 34, "БИК": 18, "Кбе": 9, "КНП": 9}
        widths = [width * share[k] / sum(share[k] for k, _ in bank) for k, _ in bank]
        story.append(Table([[P(k, 8.5, color=soft) for k, _ in bank], [P(v, 9.5, True) for _, v in bank]], widths, style=[("BACKGROUND", (0, 0), (-1, -1), HexColor("#f0f3f7")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, 0), 8), ("BOTTOMPADDING", (0, 0), (-1, 0), 0), ("TOPPADDING", (0, 1), (-1, 1), 1), ("BOTTOMPADDING", (0, 1), (-1, 1), 9)]))
        if inv.due:
            story += [Spacer(1, 4 * mm), P(f"Оплатить до {written(inv.due)}", 10.5, True, accent)]
        story.append(Spacer(1, 7 * mm))

    white = HexColor("#ffffff")
    rows = [[P(t, 8.5, True, white, a) for t, a in (("№", 0), ("Наименование", 0), ("Кол-во", 2), ("Ед.", 0), ("Цена", 2), ("Сумма", 2))]]
    rows += [[P(i), P(x.title), P(amount(x.count), align=2), P(x.unit), P(money(x.price), align=2), P(money(x.total), align=2)] for i, x in enumerate(inv.lines, 1)]
    story.append(Table(rows, [9 * mm, width - 97 * mm, 17 * mm, 15 * mm, 27 * mm, 29 * mm], repeatRows=1, style=TableStyle([("BACKGROUND", (0, 0), (-1, 0), accent), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 1), (-1, -1), 0.5, line), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 7), ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6)])))

    vat = f"В том числе НДС {amount(seller['vat'])}%: {money(inv.vat(seller['vat']))} {sign}" if seller["vat"] else "Без НДС"
    count = len(inv.lines)
    end = [Spacer(1, 5 * mm), Table([[P(vat, 9.5, color=soft), P(f"Итого {money(inv.total)} {sign}", 15, True, align=2)]], [width * 0.45, width * 0.55], style=[*plain, ("RIGHTPADDING", (1, 0), (1, 0), 6)]), Spacer(1, 4 * mm)]
    end.append(P(f"Всего {count} {plural(count, 'наименование', 'наименования', 'наименований')} на сумму {money(inv.total)} {sign}\n{total_in_words(inv.total, seller['currency'])}", 9.5))
    if act:
        end += [Spacer(1, 5 * mm), P("Работы выполнены полностью и в срок. Заказчик претензий по объёму, качеству и срокам не имеет.", 9.5)]
    elif seller.get("note"):
        end += [Spacer(1, 5 * mm), P(seller["note"], 9, color=soft)]

    def signer(title, name):
        image = picture(seller["signature"], 42 * mm, 16 * mm) if title == "Исполнитель" and seller.get("signature") else Spacer(1, 16 * mm)
        return [P(title, 8.5, color=soft), image, Table([[P(name, 9)]], [half - 14 * mm], hAlign="LEFT", style=[("LINEABOVE", (0, 0), (-1, 0), 0.8, ink), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 4)])]

    cells = [signer("Исполнитель", seller.get("signer", seller["name"])), signer("Заказчик", "Подпись, фамилия") if act else ""]
    end += [Spacer(1, 8 * mm), Table([cells], [half, half], style=plain)]
    # итог и подписи не отрываются от таблицы посередине
    story.append(KeepTogether(end))

    def footer(canvas, doc):
        canvas.setFont("Onest", 8)
        canvas.setFillColor(soft)
        canvas.drawString(18 * mm, 10 * mm, f"{kind} № {inv.number}")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Страница {doc.page}")

    out = io.BytesIO()
    SimpleDocTemplate(out, pagesize=A4, leftMargin=18 * mm - 6, rightMargin=18 * mm - 6, topMargin=18 * mm, bottomMargin=20 * mm, title=f"{kind} № {inv.number}", author=seller["name"]).build(story, onFirstPage=footer, onLaterPages=footer)
    return out.getvalue()


def file_name(inv: Invoice, act: bool) -> str:
    safe = lambda s: re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "-", s).strip(" .-")
    return f"{'Акт' if act else 'Счёт'} {safe(inv.number)} {safe(inv.client)[:60]}".strip() + ".pdf"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="invoice", description="Счета и акты в PDF из таблицы CSV или Excel.")
    p.add_argument("table", type=Path, help="таблица .csv или .xlsx")
    p.add_argument("-s", "--seller", type=Path, default=Path("seller.toml"), help="ваши реквизиты (seller.toml)")
    p.add_argument("-o", "--output", type=Path, default=Path("Документы"), help="папка для PDF (Документы)")
    p.add_argument("--kind", choices=("invoice", "act", "both"), default="invoice", help="счета, акты или то и другое")
    p.add_argument("--only", nargs="+", metavar="НОМЕР", help="только эти номера")
    p.add_argument("--force", action="store_true", help="заменить уже готовые файлы")
    a = p.parse_args(argv)
    try:
        seller, invoices = read_seller(a.seller), read_invoices(a.table)
        if a.only:
            if unknown := set(a.only) - {i.number for i in invoices}:
                raise InvoiceError(f"В таблице нет номеров: {', '.join(sorted(unknown))}")
            invoices = [i for i in invoices if i.number in a.only]
        jobs = [(i, act, a.output / file_name(i, act)) for i in invoices for act in (False, True) if a.kind == "both" or act == (a.kind == "act")]
        if len({path for *_, path in jobs}) < len(jobs):
            raise InvoiceError("Номера отличаются только знаками, которые нельзя использовать в имени файла")
        a.output.mkdir(parents=True, exist_ok=True)
        made = 0
        for inv, act, path in jobs:
            if path.exists() and not a.force:
                print(f"Уже есть, пропущен: {path.name}")
                continue
            path.write_bytes(render(inv, seller, act))
            made += 1
            print(f"{path.name}  {money(inv.total)} {CURRENCIES[seller['currency']][0]}")
        print(f"Готово: {made}, папка {a.output}" + ("" if made == len(jobs) else ". Заменить готовые: --force"))
        return 0
    except (InvoiceError, OSError) as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")  # старая консоль Windows знает не все знаки
    sys.exit(main())
