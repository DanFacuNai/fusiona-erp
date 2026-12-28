import ctypes
import os
import textwrap
from ctypes import wintypes
from datetime import datetime

from app.utils.formatters import format_money, format_qty


class _PrinterInfo4W(ctypes.Structure):
    _fields_ = [
        ("printer_name", wintypes.LPWSTR),
        ("server_name", wintypes.LPWSTR),
        ("attributes", wintypes.DWORD),
    ]


class _DocInfo1W(ctypes.Structure):
    _fields_ = [
        ("document_name", wintypes.LPWSTR),
        ("output_file", wintypes.LPWSTR),
        ("data_type", wintypes.LPWSTR),
    ]


class _DocInfo1GdiW(ctypes.Structure):
    _fields_ = [
        ("cb_size", wintypes.DWORD),
        ("document_name", wintypes.LPWSTR),
        ("output_file", wintypes.LPWSTR),
        ("data_type", wintypes.LPWSTR),
        ("fw_type", wintypes.DWORD),
    ]


class PrintingService:
    MODE_COM = "COM"
    MODE_WINDOWS = "WINDOWS"
    PAPER_WIDTH = 32
    LARGE_PRINT_WIDTH = 16
    TICKET_BORDER_WIDTH = 20

    @staticmethod
    def get_paper_width_chars(paper_width_mm):
        try:
            width_mm = int(paper_width_mm)
        except (TypeError, ValueError):
            width_mm = 58
        if width_mm >= 80:
            return 48
        if width_mm >= 76:
            return 42
        if width_mm <= 57:
            return 32
        return 32

    @staticmethod
    def _border_width(paper_width_mm):
        paper_chars = PrintingService.get_paper_width_chars(paper_width_mm)
        inner_width = paper_chars // 2
        return inner_width + 4

    @staticmethod
    def list_windows_printers():
        return PrintingService._load_windows_spooler().list_printers()

    @staticmethod
    def send_to_printer(
        mode,
        payload,
        windows_printer="",
        com_port="",
        baud_rate=115200
    ):
        if not isinstance(payload, bytes) or not payload:
            raise ValueError("El contenido de impresión está vacío o no es válido.")

        if mode == PrintingService.MODE_WINDOWS:
            if not windows_printer:
                raise ValueError("Seleccioná una impresora instalada en Windows.")
            PrintingService._send_to_windows(windows_printer, payload)
            return

        if mode == PrintingService.MODE_COM:
            if not com_port:
                raise ValueError("Indicá el puerto COM de la impresora.")
            try:
                baud_rate = int(baud_rate)
            except (TypeError, ValueError) as exc:
                raise ValueError("La velocidad configurada no es válida.") from exc
            if baud_rate <= 0:
                raise ValueError("La velocidad configurada debe ser mayor que cero.")
            PrintingService._send_to_serial(com_port, baud_rate, payload)
            return

        raise ValueError(f"Modo de impresión no reconocido: {mode}")

    @staticmethod
    def build_test_page(
        app_name,
        mode,
        windows_printer="",
        com_port="",
        baud_rate=115200,
        paper_width_mm=58
    ):
        if mode == PrintingService.MODE_WINDOWS:
            connection = f"Impresora: {windows_printer or 'sin seleccionar'}"
        else:
            connection = f"Puerto: {com_port or 'sin configurar'}"
            connection += f"\nVelocidad: {baud_rate}"

        lines = [
            app_name,
            "PAGINA DE PRUEBA",
            "-" * PrintingService._border_width(paper_width_mm),
            "Impresora configurada correctamente",
            *connection.splitlines(),
            "-" * PrintingService._border_width(paper_width_mm),
            "Prueba de impresion ESC/POS",
        ]
        text = "\n".join(
            wrapped
            for line in lines
            for wrapped in PrintingService._wrap(
                line,
                PrintingService.get_paper_width_chars(paper_width_mm)
            )
        )
        return PrintingService._encode_receipt(
            text,
            esc_pos=mode != PrintingService.MODE_WINDOWS
        )

    @staticmethod
    def format_non_fiscal_ticket(
        ticket_data,
        numero=None,
        store_name="",
        paper_width_mm=58
    ):
        sale = ticket_data.get("sale") if ticket_data else None
        items = ticket_data.get("items") if ticket_data else None
        if not sale or items is None:
            raise ValueError("No se encontraron los datos completos del ticket.")

        sale_number = numero if numero is not None else sale.get("numero", "")
        paper_chars = PrintingService.get_paper_width_chars(paper_width_mm)
        inner_width = paper_chars // 2
        border_width = inner_width + 4
        lines = [
            "-" * border_width,
        ]
        if store_name:
            lines.extend(
                PrintingService._bordered_lines(
                    PrintingService._wrap(store_name, inner_width),
                    inner_width
                )
            )
        lines.extend([
            *PrintingService._bordered_lines(
                PrintingService._wrap(
                    f"VENTA N. {sale_number}",
                    inner_width
                ),
                inner_width
            ),
            *PrintingService._bordered_lines(
                ["TICKET NO FISCAL"],
                inner_width
            ),
            *PrintingService._bordered_lines(
                PrintingService._wrap(
                    f"HORA: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}",
                    inner_width
                ),
                inner_width
            ),
            "-" * border_width,
        ])

        for index, item in enumerate(items, start=1):
            lines.extend([
                "-" * border_width,
                *PrintingService._bordered_lines(
                    [f"PRODUCTO {index}"],
                    inner_width
                ),
            ])
            lines.extend(
                PrintingService._bordered_lines(
                    PrintingService._wrap(
                        item.get("descripcion", "Producto"),
                        inner_width
                    ),
                    inner_width
                )
            )
            quantity = format_qty(item.get("cantidad", 0))
            unit = item.get("unidad") or "u"
            lines.extend(PrintingService._bordered_lines(
                PrintingService._wrap(
                    f"CANTIDAD: {quantity} {unit}",
                    inner_width
                ),
                inner_width
            ))
            lines.extend(PrintingService._bordered_lines(
                PrintingService._wrap(
                    f"IMPORTE: {format_money(item.get('subtotal', 0))}",
                    inner_width
                ),
                inner_width
            ))
        lines.append("-" * border_width)

        lines.extend([
            *PrintingService._bordered_lines(
                PrintingService._wrap(
                    f"TOTAL: {format_money(sale.get('total', 0))}",
                    inner_width
                ),
                inner_width
            ),
            "-" * border_width,
            *PrintingService._bordered_lines(
                ["OBSERVACIONES"],
                inner_width
            ),
            "-" * border_width,
            *[
                "| " + (" " * inner_width) + " |"
                for _ in range(8)
            ],
            "-" * border_width,
        ])
        return "\n".join(lines)

    @staticmethod
    def build_non_fiscal_ticket(
        ticket_data,
        numero=None,
        store_name="",
        mode=None,
        paper_width_mm=58
    ):
        text = PrintingService.format_non_fiscal_ticket(
            ticket_data,
            numero=numero,
            store_name=store_name,
            paper_width_mm=paper_width_mm
        )
        return PrintingService._encode_receipt(
            text,
            esc_pos=mode != PrintingService.MODE_WINDOWS
            if mode is not None
            else True
        )

    @staticmethod
    def _wrap(value, width=None):
        return textwrap.wrap(
            str(value),
            width=width or PrintingService.PAPER_WIDTH,
            break_long_words=True,
            break_on_hyphens=False
        ) or [""]

    @staticmethod
    def _bordered_lines(lines, inner_width=None):
        width = inner_width or PrintingService.LARGE_PRINT_WIDTH
        return [
            "| " + str(line).ljust(width)[:width] + " |"
            for line in lines
        ]

    @staticmethod
    def _encode_receipt(text, esc_pos=True):
        plain = (text + "\n\n\n").encode("cp850", errors="replace")
        if not esc_pos:
            return plain
        return b"\x1b@\x1b!\x30" + plain + b"\x1b!\x00\x1dV\x00"

    @staticmethod
    def _send_to_serial(port, baud_rate, payload):
        try:
            import serial
        except ImportError as exc:
            raise RuntimeError(
                "Falta pyserial para imprimir por puerto COM."
            ) from exc

        with serial.Serial(port, baudrate=baud_rate, timeout=2) as printer:
            bytes_written = printer.write(payload)
            printer.flush()
        if bytes_written != len(payload):
            raise OSError(
                f"Envío COM incompleto: se enviaron {bytes_written} de "
                f"{len(payload)} bytes."
            )

    @staticmethod
    def _send_to_windows(printer_name, payload):
        PrintingService._load_windows_spooler().send_raw(
            printer_name,
            payload
        )

    @staticmethod
    def _load_windows_spooler():
        if os.name != "nt":
            raise RuntimeError(
                "La impresión por cola de Windows solo está disponible en Windows."
            )
        return _WindowsSpooler()


class _WindowsSpooler:
    PRINTER_ENUM_LOCAL = 0x00000002
    PRINTER_ENUM_CONNECTIONS = 0x00000004

    def __init__(self):
        self.api = ctypes.WinDLL("winspool.drv", use_last_error=True)
        self._configure_functions()

    def _configure_functions(self):
        self.enum_printers = self.api.EnumPrintersW
        self.enum_printers.argtypes = [
            wintypes.DWORD,
            wintypes.LPWSTR,
            wintypes.DWORD,
            wintypes.LPVOID,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
            ctypes.POINTER(wintypes.DWORD),
        ]
        self.enum_printers.restype = wintypes.BOOL

        self.open_printer = self.api.OpenPrinterW
        self.open_printer.argtypes = [
            wintypes.LPWSTR,
            ctypes.POINTER(wintypes.HANDLE),
            wintypes.LPVOID,
        ]
        self.open_printer.restype = wintypes.BOOL

        self.close_printer = self.api.ClosePrinter
        self.close_printer.argtypes = [wintypes.HANDLE]
        self.close_printer.restype = wintypes.BOOL

        self.start_doc = self.api.StartDocPrinterW
        self.start_doc.argtypes = [
            wintypes.HANDLE,
            wintypes.DWORD,
            wintypes.LPVOID,
        ]
        self.start_doc.restype = wintypes.DWORD

        self.start_page = self.api.StartPagePrinter
        self.start_page.argtypes = [wintypes.HANDLE]
        self.start_page.restype = wintypes.BOOL

        self.write_printer = self.api.WritePrinter
        self.write_printer.argtypes = [
            wintypes.HANDLE,
            wintypes.LPVOID,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
        ]
        self.write_printer.restype = wintypes.BOOL

        self.end_page = self.api.EndPagePrinter
        self.end_page.argtypes = [wintypes.HANDLE]
        self.end_page.restype = wintypes.BOOL

        self.end_doc = self.api.EndDocPrinter
        self.end_doc.argtypes = [wintypes.HANDLE]
        self.end_doc.restype = wintypes.BOOL

    @staticmethod
    def _raise_last_error():
        raise ctypes.WinError(ctypes.get_last_error())

    def list_printers(self):
        flags = self.PRINTER_ENUM_LOCAL | self.PRINTER_ENUM_CONNECTIONS
        required = wintypes.DWORD()
        returned = wintypes.DWORD()
        self.enum_printers(
            flags,
            None,
            4,
            None,
            0,
            ctypes.byref(required),
            ctypes.byref(returned),
        )
        if not required.value:
            return []

        buffer = ctypes.create_string_buffer(required.value)
        if not self.enum_printers(
            flags,
            None,
            4,
            buffer,
            required.value,
            ctypes.byref(required),
            ctypes.byref(returned),
        ):
            self._raise_last_error()

        printer_info = ctypes.cast(
            buffer,
            ctypes.POINTER(_PrinterInfo4W)
        )
        return sorted(
            printer_info[index].printer_name
            for index in range(returned.value)
            if printer_info[index].printer_name
        )

    def send_raw(self, printer_name, payload):
        printer_handle = wintypes.HANDLE()
        if not self.open_printer(
            printer_name,
            ctypes.byref(printer_handle),
            None
        ):
            self._raise_last_error()

        document_started = False
        page_started = False
        try:
            document = _DocInfo1W(
                "FUSIONA - Ticket",
                None,
                "RAW"
            )
            if not self.start_doc(
                printer_handle,
                1,
                ctypes.cast(ctypes.byref(document), wintypes.LPVOID)
            ):
                self._raise_last_error()
            document_started = True

            if not self.start_page(printer_handle):
                self._raise_last_error()
            page_started = True

            written = wintypes.DWORD()
            data_buffer = ctypes.create_string_buffer(payload)
            if not self.write_printer(
                printer_handle,
                ctypes.cast(data_buffer, wintypes.LPVOID),
                len(payload),
                ctypes.byref(written)
            ):
                self._raise_last_error()
            if written.value != len(payload):
                raise OSError(
                    f"Envío incompleto a '{printer_name}': se enviaron "
                    f"{written.value} de {len(payload)} bytes."
                )

            if not self.end_page(printer_handle):
                self._raise_last_error()
            page_started = False
            if not self.end_doc(printer_handle):
                self._raise_last_error()
            document_started = False
        finally:
            try:
                if page_started and not self.end_page(printer_handle):
                    self._raise_last_error()
            finally:
                try:
                    if document_started and not self.end_doc(printer_handle):
                        self._raise_last_error()
                finally:
                    if not self.close_printer(printer_handle):
                        self._raise_last_error()


class _WindowsGdiPrinter:
    MM_TEXT = 1

    def __init__(self):
        self.gdi = ctypes.WinDLL("gdi32.dll", use_last_error=True)
        self._configure_functions()

    def _configure_functions(self):
        self.create_dc = self.gdi.CreateDCW
        self.create_dc.argtypes = [
            wintypes.LPWSTR,
            wintypes.LPWSTR,
            wintypes.LPWSTR,
            wintypes.LPVOID,
        ]
        self.create_dc.restype = wintypes.HANDLE

        self.set_map_mode = self.gdi.SetMapMode
        self.set_map_mode.argtypes = [wintypes.HDC, ctypes.c_int]
        self.set_map_mode.restype = ctypes.c_int

        self.start_doc = self.gdi.StartDocW
        self.start_doc.argtypes = [wintypes.HDC, wintypes.LPVOID]
        self.start_doc.restype = ctypes.c_int

        self.start_page = self.gdi.StartPage
        self.start_page.argtypes = [wintypes.HDC]
        self.start_page.restype = ctypes.c_int

        self.text_out = self.gdi.TextOutW
        self.text_out.argtypes = [
            wintypes.HDC,
            ctypes.c_int,
            ctypes.c_int,
            wintypes.LPCWSTR,
            ctypes.c_int,
        ]
        self.text_out.restype = wintypes.BOOL

        self.end_page = self.gdi.EndPage
        self.end_page.argtypes = [wintypes.HDC]
        self.end_page.restype = ctypes.c_int

        self.end_doc = self.gdi.EndDoc
        self.end_doc.argtypes = [wintypes.HDC]
        self.end_doc.restype = ctypes.c_int

        self.delete_dc = self.gdi.DeleteDC
        self.delete_dc.argtypes = [wintypes.HDC]
        self.delete_dc.restype = wintypes.BOOL

    @staticmethod
    def _plain_text(payload):
        text = payload.decode("cp850", errors="replace")
        lines = []
        for line in text.splitlines():
            printable = "".join(
                char for char in line
                if ord(char) >= 32 or char in "\t"
            )
            printable = "".join(
                char for char in printable
                if not (0x1B <= ord(char) <= 0x1F)
            )
            lines.append(printable)
        return lines

    def send_text(self, printer_name, payload):
        dc = self.create_dc("WINSPOOL", printer_name, None, None)
        if not dc:
            raise ctypes.WinError(ctypes.get_last_error())

        document_started = False
        page_started = False
        try:
            self.set_map_mode(dc, self.MM_TEXT)
            document = _DocInfo1GdiW(
                ctypes.sizeof(_DocInfo1GdiW),
                "FUSIONA - Ticket",
                None,
                "TEXT",
                0
            )
            if self.start_doc(
                dc,
                ctypes.cast(ctypes.byref(document), wintypes.LPVOID)
            ) <= 0:
                raise ctypes.WinError(ctypes.get_last_error())
            document_started = True

            if self.start_page(dc) <= 0:
                raise ctypes.WinError(ctypes.get_last_error())
            page_started = True

            y = 20
            line_height = 20
            for line in self._plain_text(payload):
                if not self.text_out(
                    dc,
                    20,
                    y,
                    ctypes.c_wchar_p(line),
                    len(line)
                ):
                    raise ctypes.WinError(ctypes.get_last_error())
                y += line_height

            if self.end_page(dc) <= 0:
                raise ctypes.WinError(ctypes.get_last_error())
            page_started = False
            if self.end_doc(dc) <= 0:
                raise ctypes.WinError(ctypes.get_last_error())
            document_started = False
        finally:
            if page_started:
                self.end_page(dc)
            if document_started:
                self.end_doc(dc)
            self.delete_dc(dc)
