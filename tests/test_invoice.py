import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal as D
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
import invoice


class Words(unittest.TestCase):
    def test_numbers(self):
        for n, text in {0: "ноль", 1: "один", 12: "двенадцать", 21: "двадцать один", 100: "сто", 1001: "одна тысяча один", 2002: "две тысячи два", 11000: "одиннадцать тысяч", 1000000: "один миллион", 522341: "пятьсот двадцать две тысячи триста сорок один", 3000005: "три миллиона пять"}.items():
            self.assertEqual(invoice.in_words(n), text)

    def test_total(self):
        self.assertEqual(invoice.total_in_words(D("21.02"), "RUB"), "Двадцать один рубль 02 копейки")
        self.assertEqual(invoice.total_in_words(D("111"), "RUB"), "Сто одиннадцать рублей 00 копеек")


class Table(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def write(self, text, encoding="utf-8"):
        path = self.dir / "t.csv"
        path.write_bytes(text.encode(encoding))
        return path

    def test_example(self):
        a, b = invoice.read_invoices(ROOT / "example/orders.csv")
        self.assertEqual((a.total, len(a.lines), str(a.due)), (D("520500.00"), 3, "2026-12-30"))
        self.assertEqual(b.client, "ИП Қалиева Ә.")

    def test_excel_encoding(self):
        self.assertEqual(invoice.read_invoices(self.write("Номер;Клиент;Услуга;Кол-во;Цена\n1;Клиент;Работа;1;5\n", "cp1251"))[0].client, "Клиент")

    def test_xlsx(self):
        from openpyxl import Workbook

        book = Workbook()
        for row in (["№", "Клиент", "БИН", "Товар", "Кол-во", "Цена"], [7, "ТОО", 12345678901.0, "Стол", 2, 10.005], [None] * 6):
            book.active.append(row)
        book.save(self.dir / "t.xlsx")
        inv = invoice.read_invoices(self.dir / "t.xlsx")[0]
        self.assertEqual((inv.number, inv.client_id, inv.total), ("7", "12345678901", D("20.02")))
        (self.dir / "t.xlsx").rename(self.dir / "free.xlsx")  # в Windows занятый файл не переименовать

    def test_all_errors_at_once(self):
        with self.assertRaises(invoice.InvoiceError) as e:
            invoice.read_invoices(self.write("Номер;Дата;Клиент;Услуга;Количество;Цена\n1;01.01.2027;А;x;0;5\n1;;Б;x;1;5\n2;31.02.2027;А;x;1;5\n3;;А;x;1;NaN\n"))
        for part in ("строка 2", "строка 3", "два разных клиента", "31.02.2027", "строка 5"):
            self.assertIn(part, str(e.exception))

    def test_missing_columns(self):
        with self.assertRaisesRegex(invoice.InvoiceError, "Клиент, Услуга"):
            invoice.read_invoices(self.write("Номер;Количество;Цена\n1;1;1\n"))


class Money(unittest.TestCase):
    def test_vat_inside(self):
        inv = invoice.Invoice("1", None, "x", lines=[invoice.Line("a", D(1), D(116))])
        self.assertEqual(inv.vat(D(16)), D("16.00"))

    def test_total_is_sum_of_rounded_lines(self):
        inv = invoice.Invoice("1", None, "x", lines=[invoice.Line("a", D("0.333"), D("0.05"))] * 3)
        self.assertEqual(inv.total, D("0.06"))


class Files(unittest.TestCase):
    def run_cli(self, out, *extra):
        with redirect_stdout(StringIO()) as text, redirect_stderr(StringIO()):
            code = invoice.main([str(ROOT / "example/orders.csv"), "-s", str(ROOT / "seller.example.toml"), "-o", str(out), *extra])
        return code, text.getvalue()

    def test_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.run_cli(tmp, "--kind", "both")[0], 0)
            files = sorted(p.name for p in Path(tmp).iterdir())
            self.assertEqual(len(files), 4)
            self.assertTrue(all(p.read_bytes().startswith(b"%PDF") for p in Path(tmp).iterdir()))
            self.assertIn("пропущен", self.run_cli(tmp)[1])
            self.assertEqual(self.run_cli(tmp, "--only", "999")[0], 1)

    def test_long_document_and_markup(self):
        seller = invoice.read_seller(ROOT / "seller.example.toml")
        inv = invoice.Invoice("1/2", invoice.date(2027, 1, 5), "<b>ООО & Ко", lines=[invoice.Line("Очень " * 30 + "<i>", D(1), D("99999999.99"))] * 60)
        self.assertGreater(len(invoice.render(inv, seller)), 10000)
        self.assertNotRegex(invoice.file_name(inv, False), r'[\\/:*?"<>|]')


if __name__ == "__main__":
    unittest.main()
