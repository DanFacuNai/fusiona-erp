import ctypes
import sqlite3
import unittest
from unittest import mock
from ctypes import wintypes

import app.services.printing_service as printing_module
from app.repositories.sales_repository import SalesRepository
from app.services.printing_service import PrintingService
from app.services.sales_service import SalesService


class PrintingServiceTests(unittest.TestCase):
    def test_selected_windows_printer_receives_raw_payload(self):
        with mock.patch.object(PrintingService, "_send_to_windows") as send:
            PrintingService.send_to_printer(
                PrintingService.MODE_WINDOWS,
                b"ticket",
                windows_printer="NexusPOS"
            )

        send.assert_called_once_with("NexusPOS", b"ticket")

    def test_existing_com_mode_keeps_serial_dispatch(self):
        with mock.patch.object(PrintingService, "_send_to_serial") as send:
            PrintingService.send_to_printer(
                PrintingService.MODE_COM,
                b"ticket",
                com_port="COM3",
                baud_rate="115200"
            )

        send.assert_called_once_with("COM3", 115200, b"ticket")

    def test_test_page_wraps_for_58mm_width(self):
        payload = PrintingService.build_test_page(
            "FUSIONA",
            PrintingService.MODE_WINDOWS,
            windows_printer="NexusPOS printer queue with a very long name"
        )
        lines = payload[2:].decode("cp850").splitlines()

        self.assertTrue(all(
            len(line) <= PrintingService.PAPER_WIDTH
            for line in lines
        ))

    def test_receipt_payload_contains_windows_cut_command(self):
        payload = PrintingService.build_test_page(
            "FUSIONA",
            PrintingService.MODE_COM,
            windows_printer="NexusPOS"
        )
        self.assertTrue(payload.endswith(b"\x1dV\x00"))

    def test_windows_payload_is_plain_text_for_spooler_drivers(self):
        payload = PrintingService.build_test_page(
            "FUSIONA",
            PrintingService.MODE_WINDOWS,
            windows_printer="NexusPOS"
        )
        self.assertFalse(payload.startswith(b"\x1b@"))
        self.assertIn(b"FUSIONA", payload)

    def test_windows_printing_sends_plain_payload_to_raw_spooler(self):
        spooler = mock.Mock()

        with mock.patch.object(
            PrintingService,
            "_load_windows_spooler",
            return_value=spooler
        ):
            PrintingService._send_to_windows("NexusPOS", b"\x1b@Ticket")

        spooler.send_raw.assert_called_once_with(
            "NexusPOS",
            b"\x1b@Ticket"
        )

    def test_ticket_lines_fit_58mm_width_and_wrap_long_descriptions(self):
        ticket = {
            "sale": {"total": 1234.5, "numero": 17},
            "items": [{
                "descripcion": "Producto con una descripción muy extensa para un ticket térmico",
                "cantidad": 2,
                "unidad": "u",
                "subtotal": 1234.5,
            }],
        }

        text = PrintingService.format_non_fiscal_ticket(
            ticket,
            store_name="Comercio"
        )

        self.assertIn("TICKET NO FISCAL", text)
        self.assertIn("Producto", text)
        self.assertTrue(all(
            len(line) <= PrintingService.PAPER_WIDTH
            for line in text.splitlines()
        ))

    def test_ticket_is_framed_with_horizontal_and_vertical_characters(self):
        ticket = {
            "sale": {"total": 100, "numero": 18},
            "items": [{
                "descripcion": "Producto",
                "cantidad": 1,
                "unidad": "u",
                "subtotal": 100,
            }],
        }

        text = PrintingService.format_non_fiscal_ticket(
            ticket,
            store_name="Comercio"
        )

        lines = text.splitlines()
        self.assertEqual(lines[0], "-" * PrintingService.TICKET_BORDER_WIDTH)
        self.assertTrue(any(line.startswith("| HORA: ") for line in lines))
        observation_line = next(
            line for line in text.splitlines()
            if "OBSERVACIONES" in line
        )
        observation_start = text.splitlines().index(observation_line)
        blank_lines = [
            line for line in text.splitlines()[observation_start + 1:]
            if line.startswith("| ") and line.strip("| ").strip() == ""
        ]
        self.assertEqual(len(blank_lines), 8)
        self.assertTrue(all(
            line.startswith("| ") or line.startswith("-")
            for line in lines
        ))
        self.assertTrue(all(
            line.endswith(" |") or line.startswith("-")
            for line in lines
        ))

    def test_escpos_payload_requests_large_font(self):
        payload = PrintingService.build_test_page(
            "FUSIONA",
            PrintingService.MODE_COM,
            com_port="COM3"
        )
        self.assertIn(b"\x1b!\x30", payload)
        self.assertIn(b"\x1b!\x00", payload)

    def test_multiple_products_have_clear_product_sections(self):
        ticket = {
            "sale": {"total": 250, "numero": 19},
            "items": [
                {
                    "descripcion": "Pizza Napolitana",
                    "cantidad": 1,
                    "unidad": "u",
                    "subtotal": 150,
                },
                {
                    "descripcion": "Sin tomate",
                    "cantidad": 1,
                    "unidad": "u",
                    "subtotal": 100,
                },
            ],
        }

        text = PrintingService.format_non_fiscal_ticket(
            ticket,
            store_name="Pizzeria"
        )

        self.assertIn("| PRODUCTO 1", text)
        self.assertIn("Pizza Napolitana", text)
        self.assertIn("| PRODUCTO 2", text)
        self.assertIn("Sin tomate", text)

    def test_paper_width_configuration_supports_58_and_80_mm(self):
        self.assertEqual(
            PrintingService.get_paper_width_chars(58),
            32
        )
        self.assertEqual(
            PrintingService.get_paper_width_chars(80),
            48
        )
        self.assertEqual(
            PrintingService._border_width(58),
            20
        )
        self.assertEqual(
            PrintingService._border_width(80),
            28
        )

    def test_windows_spooler_sends_raw_data_and_closes_printer(self):
        api = mock.Mock()
        api.OpenPrinterW.return_value = True
        api.StartDocPrinterW.return_value = 1
        api.StartPagePrinter.return_value = True
        api.EndPagePrinter.return_value = True
        api.EndDocPrinter.return_value = True
        api.ClosePrinter.return_value = True
        document_data_type = {}

        def start_doc(handle, level, document_pointer):
            document = ctypes.cast(
                document_pointer,
                ctypes.POINTER(printing_module._DocInfo1W)
            ).contents
            document_data_type["value"] = document.data_type
            return 1

        api.StartDocPrinterW.side_effect = start_doc

        def write_printer(handle, buffer, size, written):
            ctypes.cast(
                written,
                ctypes.POINTER(wintypes.DWORD)
            ).contents.value = size
            return True

        api.WritePrinter.side_effect = write_printer
        payload = b"\x1b@Test"

        with mock.patch(
            "app.services.printing_service.ctypes.WinDLL",
            return_value=api,
            create=True
        ):
            spooler = printing_module._WindowsSpooler()
            spooler.send_raw("NexusPOS", payload)

        self.assertEqual(document_data_type["value"], "RAW")
        api.WritePrinter.assert_called_once()
        api.ClosePrinter.assert_called_once()

    def test_incomplete_windows_write_is_reported_and_printer_is_closed(self):
        api = mock.Mock()
        api.OpenPrinterW.return_value = True
        api.StartDocPrinterW.return_value = 1
        api.StartPagePrinter.return_value = True
        api.ClosePrinter.return_value = True

        def write_incomplete(handle, buffer, size, written):
            ctypes.cast(
                written,
                ctypes.POINTER(wintypes.DWORD)
            ).contents.value = 1
            return True

        api.WritePrinter.side_effect = write_incomplete
        with mock.patch(
            "app.services.printing_service.ctypes.WinDLL",
            return_value=api,
            create=True
        ):
            spooler = printing_module._WindowsSpooler()
            with self.assertRaisesRegex(OSError, "Envío incompleto"):
                spooler.send_raw("NexusPOS", b"receipt")

        api.ClosePrinter.assert_called_once()


class SalesTicketPrintingTests(unittest.TestCase):
    def setUp(self):
        self.ticket_data = {
            "sale": {"total": 20, "numero": 25},
            "items": [],
        }
        self.config = {
            "modo_impresora": PrintingService.MODE_WINDOWS,
            "impresora_windows": "NexusPOS",
            "com_impresora": "",
            "baud_impresora": "115200",
            "nombre_comercio": "Comercio",
        }
        self.config_patcher = mock.patch(
            "app.services.config_service.ConfigService.get",
            side_effect=lambda key, default="": self.config.get(key, default)
        )
        self.config_patcher.start()
        self.addCleanup(self.config_patcher.stop)

    def test_ticket_is_marked_printed_after_successful_send(self):
        events = []
        with mock.patch(
            "app.repositories.sales_repository.SalesRepository.get_ticket_data",
            return_value=self.ticket_data
        ), mock.patch(
            "app.repositories.sales_repository.SalesRepository.mark_non_fiscal_ticket",
            side_effect=lambda *args: events.append("marked")
        ), mock.patch(
            "app.services.printing_service.PrintingService.send_to_printer",
            side_effect=lambda *args, **kwargs: events.append("sent")
        ):
            SalesService.print_non_fiscal_ticket(25, "CAJA-1")

        self.assertEqual(events, ["sent", "marked"])

    def test_ticket_remains_unprinted_when_sending_fails(self):
        with mock.patch(
            "app.repositories.sales_repository.SalesRepository.get_ticket_data",
            return_value=self.ticket_data
        ), mock.patch(
            "app.repositories.sales_repository.SalesRepository.mark_non_fiscal_ticket"
        ) as mark_printed, mock.patch(
            "app.services.printing_service.PrintingService.send_to_printer",
            side_effect=OSError("printer unavailable")
        ):
            with self.assertRaisesRegex(OSError, "printer unavailable"):
                SalesService.print_non_fiscal_ticket(25, "CAJA-1")

        mark_printed.assert_not_called()

    def test_reprint_is_recorded_only_after_successful_send(self):
        with mock.patch(
            "app.repositories.sales_repository.SalesRepository.get_ticket_data",
            return_value=self.ticket_data
        ), mock.patch(
            "app.repositories.sales_repository.SalesRepository.reprint_ticket"
        ) as mark_reprinted, mock.patch(
            "app.services.printing_service.PrintingService.send_to_printer",
            side_effect=OSError("printer unavailable")
        ):
            with self.assertRaisesRegex(OSError, "printer unavailable"):
                SalesService.print_non_fiscal_ticket(
                    25,
                    "CAJA-1",
                    ticket_id=3
                )

        mark_reprinted.assert_not_called()

    def test_successful_reprint_updates_reprint_history(self):
        events = []
        with mock.patch(
            "app.repositories.sales_repository.SalesRepository.get_ticket_data",
            return_value=self.ticket_data
        ), mock.patch(
            "app.repositories.sales_repository.SalesRepository.reprint_ticket",
            side_effect=lambda *args: events.append("marked")
        ), mock.patch(
            "app.services.printing_service.PrintingService.send_to_printer",
            side_effect=lambda *args, **kwargs: events.append("sent")
        ):
            SalesService.print_non_fiscal_ticket(
                25,
                "CAJA-1",
                ticket_id=3
            )

        self.assertEqual(events, ["sent", "marked"])


class TicketPrintHistoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.execute(
            """
            CREATE TABLE tickets_emitidos(
                id INTEGER PRIMARY KEY,
                venta_id INTEGER,
                numero_venta INTEGER,
                tipo TEXT,
                impreso INTEGER,
                fecha_impresion TEXT,
                terminal TEXT
            )
            """
        )
        self.connection.execute(
            "CREATE TABLE ventas(id INTEGER PRIMARY KEY, numero INTEGER)"
        )
        self.connection.execute(
            """
            INSERT INTO tickets_emitidos(
                id, numero_venta, tipo, impreso
            )
            VALUES(1, 25, 'sin_definir', 0)
            """
        )
        self.connection.commit()
        self.connection_patcher = mock.patch(
            "app.repositories.sales_repository.get_connection",
            return_value=self.connection
        )
        self.connection_patcher.start()
        self.addCleanup(self.connection_patcher.stop)
        self.addCleanup(self.connection.close)

    def test_selecting_non_fiscal_does_not_mark_ticket_printed(self):
        SalesRepository.set_non_fiscal_ticket_type(25)

        row = self.connection.execute(
            "SELECT tipo, impreso FROM tickets_emitidos WHERE id=1"
        ).fetchone()
        self.assertEqual(row["tipo"], "no_fiscal")
        self.assertEqual(row["impreso"], 0)

    def test_successful_print_updates_history(self):
        SalesRepository.mark_non_fiscal_ticket(25, "CAJA-1")

        row = self.connection.execute(
            """
            SELECT tipo, impreso, fecha_impresion, terminal
            FROM tickets_emitidos WHERE id=1
            """
        ).fetchone()
        self.assertEqual(row["tipo"], "no_fiscal")
        self.assertEqual(row["impreso"], 1)
        self.assertIsNotNone(row["fecha_impresion"])
        self.assertEqual(row["terminal"], "CAJA-1")

    def test_successful_print_creates_missing_history_row(self):
        self.connection.execute(
            "INSERT INTO ventas(id, numero) VALUES(99, 26)"
        )
        SalesRepository.mark_non_fiscal_ticket(26, "CAJA-1")

        row = self.connection.execute(
            """
            SELECT tipo, impreso, fecha_impresion, terminal
            FROM tickets_emitidos WHERE numero_venta=26
            """
        ).fetchone()
        self.assertEqual(row["tipo"], "no_fiscal")
        self.assertEqual(row["impreso"], 1)
        self.assertIsNotNone(row["fecha_impresion"])
        self.assertEqual(row["terminal"], "CAJA-1")


if __name__ == "__main__":
    unittest.main()
