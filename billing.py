"""Folio mathematics, menu, coupons, and receipt exports for The Aurelia Grand."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from html import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

TWOPLACES = Decimal("0.01")
SERVICE_RATE = Decimal("10")
CGST_RATE = Decimal("9")
SGST_RATE = Decimal("9")

HOTEL_NAME = "The Aurelia Grand"
HOTEL_LINE = "Marine Drive, Mumbai"
HOTEL_PHONE = "+91 22 4000 1800"
HOTEL_GSTIN = "27AUREL1234F1Z5"


def money(value: Decimal | int | str) -> Decimal:
    """Round half-up to paise."""
    if isinstance(value, Decimal):
        amount = value
    else:
        amount = Decimal(str(value))
    return amount.quantize(TWOPLACES, rounding=ROUND_HALF_UP)


def percent_of(base: Decimal, rate: Decimal) -> Decimal:
    return (base * rate / Decimal("100")).quantize(TWOPLACES, rounding=ROUND_HALF_UP)


def money_sum(amounts: list[Decimal]) -> Decimal:
    total = Decimal("0.00")
    for amount in amounts:
        total += amount
    return money(total)


def format_inr(amount: Decimal) -> str:
    """Format a paise-rounded amount in Indian grouping, e.g. ₹12,34,567.89."""
    quantized = money(amount)
    sign = "-" if quantized < 0 else ""
    whole, frac = f"{abs(quantized):.2f}".split(".")
    if len(whole) > 3:
        last3 = whole[-3:]
        rest = whole[:-3]
        groups: list[str] = []
        while rest:
            groups.append(rest[-2:])
            rest = rest[:-2]
        whole = ",".join(reversed(groups)) + "," + last3
    return f"{sign}₹{whole}.{frac}"


def unit_word(unit: str, qty: int) -> str:
    if qty == 1:
        return unit
    if unit == "guest":
        return "guests"
    return f"{unit}s"


def csv_safe(value: str) -> str:
    text = value.replace("\r", " ").replace("\n", " ").strip()
    if text.startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


@dataclass(frozen=True)
class MenuItem:
    id: str
    category: str
    name: str
    price: Decimal
    unit: str
    detail: str
    sac: str


MENU: tuple[MenuItem, ...] = (
    MenuItem(
        "presidential",
        "Luxury Rooms",
        "Presidential Suite",
        money(45000),
        "night",
        "Private pool, butler, and a full-floor city panorama.",
        "996311",
    ),
    MenuItem(
        "royal",
        "Luxury Rooms",
        "Royal Suite",
        money(28000),
        "night",
        "Separate lounge, dressing room, and a marble bath.",
        "996311",
    ),
    MenuItem(
        "horizon",
        "Luxury Rooms",
        "Horizon Deluxe",
        money(18500),
        "night",
        "Floor-to-ceiling harbour view with a club lounge.",
        "996311",
    ),
    MenuItem(
        "pavilion",
        "Luxury Rooms",
        "Pavilion Villa",
        money(32000),
        "night",
        "Standalone villa with a plunge pool and garden court.",
        "996311",
    ),
    MenuItem(
        "executive",
        "Luxury Rooms",
        "Executive King",
        money(12500),
        "night",
        "Work lounge, club access, and a king bed.",
        "996311",
    ),
    MenuItem(
        "courtyard",
        "Luxury Rooms",
        "Garden Courtyard Room",
        money(9800),
        "night",
        "Private sit-out opening onto the inner courtyard.",
        "996311",
    ),
    MenuItem(
        "caviar",
        "Fine Dining Food",
        "Caviar Blinis",
        money(4800),
        "portion",
        "Oscietra caviar, warm blinis, and crème fraîche.",
        "996331",
    ),
    MenuItem(
        "risotto",
        "Fine Dining Food",
        "Truffle Risotto",
        money(2850),
        "portion",
        "Carnaroli rice, aged parmesan, and black truffle.",
        "996331",
    ),
    MenuItem(
        "biryani",
        "Fine Dining Food",
        "Saffron Dum Biryani",
        money(1950),
        "portion",
        "Sealed dum biryani with saffron and raita.",
        "996331",
    ),
    MenuItem(
        "lobster",
        "Fine Dining Food",
        "Lobster Thermidor",
        money(5600),
        "portion",
        "Gratinated lobster, cognac cream, and gruyère.",
        "996331",
    ),
    MenuItem(
        "wagyu",
        "Fine Dining Food",
        "Wagyu Tenderloin",
        money(6800),
        "portion",
        "A5-style tenderloin, smoked bone marrow, and jus.",
        "996331",
    ),
    MenuItem(
        "seabass",
        "Fine Dining Food",
        "Pan-Seared Sea Bass",
        money(3400),
        "portion",
        "Line-caught bass, fennel, and citrus beurre blanc.",
        "996331",
    ),
    MenuItem(
        "tasting",
        "Fine Dining Food",
        "Chef's Tasting Menu",
        money(8500),
        "guest",
        "Seven courses from the evening's market list.",
        "996331",
    ),
    MenuItem(
        "souffle",
        "Fine Dining Food",
        "Dark Chocolate Soufflé",
        money(980),
        "portion",
        "Valrhona soufflé with vanilla crème anglaise.",
        "996331",
    ),
    MenuItem(
        "grandcru",
        "Fine Dining Food",
        "Grand Cru by the Glass",
        money(2400),
        "glass",
        "Sommelier's pour from the reserve list.",
        "996331",
    ),
    MenuItem(
        "mocktail",
        "Fine Dining Food",
        "Aurelia Signature Mocktail",
        money(720),
        "glass",
        "Kokum, elderflower, and smoked citrus.",
        "996331",
    ),
    MenuItem(
        "hammam",
        "Spa Services",
        "Royal Hammam",
        money(8200),
        "session",
        "Ninety-minute steam, cleanse, and gold-oil massage.",
        "999723",
    ),
    MenuItem(
        "goldfacial",
        "Spa Services",
        "24K Gold Facial",
        money(5500),
        "session",
        "Sixty-minute facial with a 24-karat leaf finish.",
        "999723",
    ),
    MenuItem(
        "deeptissue",
        "Spa Services",
        "Deep Tissue Massage",
        money(4600),
        "session",
        "Sixty-minute remedial massage.",
        "999723",
    ),
    MenuItem(
        "couples",
        "Spa Services",
        "Couples Ritual",
        money(12500),
        "session",
        "Two-hour ritual in a private spa suite.",
        "999723",
    ),
    MenuItem(
        "aroma",
        "Spa Services",
        "Aromatherapy Journey",
        money(3900),
        "session",
        "Seventy-five minutes with a bespoke oil blend.",
        "999723",
    ),
    MenuItem(
        "saltscrub",
        "Spa Services",
        "Himalayan Salt Scrub",
        money(3200),
        "session",
        "Forty-five-minute polish and warm-oil finish.",
        "999723",
    ),
    MenuItem(
        "manipedi",
        "Spa Services",
        "Signature Mani-Pedi",
        money(2600),
        "session",
        "Seventy-five-minute manicure and pedicure.",
        "999723",
    ),
)

MENU_BY_ID: dict[str, MenuItem] = {item.id: item for item in MENU}
CATEGORIES: tuple[str, ...] = ("Luxury Rooms", "Fine Dining Food", "Spa Services")


@dataclass(frozen=True)
class Coupon:
    code: str
    label: str
    kind: str
    value: Decimal
    category: str | None = None
    minimum: Decimal = Decimal("0.00")
    minimum_scope: str = "folio"


COUPONS: dict[str, Coupon] = {
    coupon.code: coupon
    for coupon in (
        Coupon("AURELIA10", "10% courtesy on the folio", "percent", Decimal("10")),
        Coupon("ROYAL15", "15% royal courtesy on the folio", "percent", Decimal("15")),
        Coupon(
            "SPA20",
            "20% courtesy on spa services",
            "category_percent",
            Decimal("20"),
            category="Spa Services",
        ),
        Coupon(
            "DINE12",
            "12% courtesy on fine dining",
            "category_percent",
            Decimal("12"),
            category="Fine Dining Food",
        ),
        Coupon(
            "LUXE1000",
            "₹1,000 courtesy on folios of ₹15,000 or more",
            "flat",
            Decimal("1000"),
            minimum=money(15000),
        ),
        Coupon(
            "STAY2000",
            "₹2,000 courtesy on room charges of ₹10,000 or more",
            "category_flat",
            Decimal("2000"),
            category="Luxury Rooms",
            minimum=money(10000),
            minimum_scope="category",
        ),
    )
}


@dataclass(frozen=True)
class Line:
    item_id: str
    category: str
    name: str
    unit: str
    qty: int
    rate: Decimal
    sac: str

    @property
    def amount(self) -> Decimal:
        return money(self.rate * self.qty)


@dataclass(frozen=True)
class Quote:
    lines: tuple[Line, ...]
    subtotal: Decimal
    coupon_code: str
    coupon_label: str
    discount: Decimal
    coupon_message: str
    coupon_applied: bool
    net: Decimal
    service_charge: Decimal
    cgst: Decimal
    sgst: Decimal
    grand_total: Decimal

    @property
    def service_and_tax(self) -> Decimal:
        return money_sum([self.service_charge, self.cgst, self.sgst])

    def category_total(self, category: str) -> Decimal:
        return money_sum([line.amount for line in self.lines if line.category == category])


def lines_from_cart(cart: dict[str, int]) -> list[Line]:
    lines: list[Line] = []
    for item_id, qty in cart.items():
        item = MENU_BY_ID.get(item_id)
        if item is None or qty <= 0:
            continue
        lines.append(
            Line(
                item_id=item.id,
                category=item.category,
                name=item.name,
                unit=item.unit,
                qty=int(qty),
                rate=item.price,
                sac=item.sac,
            )
        )
    return lines


def _category_base(lines: list[Line], category: str) -> Decimal:
    return money_sum([line.amount for line in lines if line.category == category])


def apply_coupon(lines: list[Line], code: str) -> tuple[str, str, Decimal, str, bool]:
    """Return code, label, discount, message, and whether the coupon applied."""
    cleaned = code.strip().upper()
    if not cleaned:
        return "", "", money(0), "", False
    coupon = COUPONS.get(cleaned)
    if coupon is None:
        return cleaned, "", money(0), "That coupon is not recognised.", False
    if not lines:
        return cleaned, coupon.label, money(0), "Add items before applying a coupon.", False

    subtotal = money_sum([line.amount for line in lines])
    category = coupon.category or ""
    category_base = _category_base(lines, category) if category else money(0)

    if coupon.minimum_scope == "category":
        if category_base <= 0:
            return (
                cleaned,
                coupon.label,
                money(0),
                f"{cleaned} applies to {category}. Add that category to the folio.",
                False,
            )
        if category_base < coupon.minimum:
            return (
                cleaned,
                coupon.label,
                money(0),
                f"{cleaned} needs at least {format_inr(coupon.minimum)} in {category}.",
                False,
            )
    elif subtotal < coupon.minimum:
        return (
            cleaned,
            coupon.label,
            money(0),
            f"{cleaned} needs a folio of at least {format_inr(coupon.minimum)}.",
            False,
        )

    if coupon.kind == "percent":
        discount = percent_of(subtotal, coupon.value)
    elif coupon.kind == "flat":
        discount = min(money(coupon.value), subtotal)
    elif coupon.kind == "category_percent":
        discount = percent_of(category_base, coupon.value)
    elif coupon.kind == "category_flat":
        discount = min(money(coupon.value), category_base)
    else:
        discount = money(0)

    discount = min(discount, subtotal)
    if discount <= 0:
        return cleaned, coupon.label, money(0), "This coupon does not reduce the folio.", False
    return cleaned, coupon.label, discount, coupon.label, True


def build_quote(cart: dict[str, int], coupon_code: str) -> Quote:
    """Price a cart.

    Discount is taken off the rack subtotal. Service charge is 10% of the
    discounted subtotal. CGST and SGST are each 9% of discounted subtotal
    plus service charge.
    """
    lines = lines_from_cart(cart)
    subtotal = money_sum([line.amount for line in lines])
    code, label, discount, message, applied = apply_coupon(lines, coupon_code)
    net = money(subtotal - discount)
    service_charge = percent_of(net, SERVICE_RATE)
    taxable = money(net + service_charge)
    cgst = percent_of(taxable, CGST_RATE)
    sgst = percent_of(taxable, SGST_RATE)
    grand_total = money_sum([net, service_charge, cgst, sgst])
    return Quote(
        lines=tuple(lines),
        subtotal=subtotal,
        coupon_code=code if applied or code else "",
        coupon_label=label,
        discount=discount,
        coupon_message=message,
        coupon_applied=applied,
        net=net,
        service_charge=service_charge,
        cgst=cgst,
        sgst=sgst,
        grand_total=grand_total,
    )


@dataclass(frozen=True)
class Guest:
    bill_no: str
    guest_name: str
    room: str
    phone: str
    bill_date: str
    check_in: str
    check_out: str
    payment: str
    billed_by: str
    opened_at: str

    @property
    def display_name(self) -> str:
        name = self.guest_name.strip()
        return name or "Walk-in guest"

    @property
    def display_room(self) -> str:
        room = self.room.strip()
        return room or "Unassigned"


def _rule(width: int = 56) -> str:
    return "-" * width


def _pair(left: str, right: str, width: int = 56) -> str:
    gap = width - len(left) - len(right)
    if gap < 1:
        keep = max(1, width - len(right) - 1)
        left = left[:keep]
        gap = width - len(left) - len(right)
    return f"{left}{' ' * gap}{right}"


def build_receipt(guest: Guest, quote: Quote, printed_at: datetime | None = None) -> str:
    printed = printed_at or datetime.now()
    printed_text = printed.strftime("%d %b %Y, %H:%M")
    rows = [
        HOTEL_NAME.center(56),
        "FIVE-STAR HOTEL".center(56),
        HOTEL_LINE.center(56),
        HOTEL_PHONE.center(56),
        f"GSTIN {HOTEL_GSTIN} (illustrative)".center(56),
        _rule(),
        _pair("Folio", guest.bill_no),
        _pair("Guest", guest.display_name),
        _pair("Room", guest.display_room),
        _pair("Phone", guest.phone.strip() or "—"),
        _pair("Bill date", guest.bill_date),
        _pair("Stay", f"{guest.check_in} to {guest.check_out}"),
        _pair("Payment", guest.payment),
        _pair("Billed by", guest.billed_by.strip() or "Front Office"),
        _pair("Folio opened", guest.opened_at),
        _pair("Printed", printed_text),
        _rule(),
        _pair("Description", "Qty          Amount"),
    ]
    current_category = ""
    if not quote.lines:
        rows.append("No charges on this folio.")
    for line in quote.lines:
        if line.category != current_category:
            current_category = line.category
            rows.append("")
            rows.append(current_category.upper())
        qty = str(line.qty).rjust(3)
        amount = format_inr(line.amount).rjust(14)
        rows.append(_pair(line.name, f"{qty}  {amount}"))
        rows.append(f"  {format_inr(line.rate)} / {line.unit}   SAC {line.sac}")
    rows.extend(
        [
            _rule(),
            _pair("Subtotal", format_inr(quote.subtotal)),
        ]
    )
    if quote.discount > 0:
        rows.append(_pair(f"Discount {quote.coupon_code}", format_inr(-quote.discount)))
        rows.append(_pair("Net", format_inr(quote.net)))
    rows.extend(
        [
            _pair("Service charge (10%)", format_inr(quote.service_charge)),
            _pair("CGST (9%)", format_inr(quote.cgst)),
            _pair("SGST (9%)", format_inr(quote.sgst)),
            _rule(),
            _pair("AMOUNT DUE", format_inr(quote.grand_total)),
            _rule(),
            "Service charge is 10% of the discounted subtotal.",
            "CGST and SGST are each 9% of that net plus service charge.",
            "Rack rates are exclusive of service charge and GST.",
            "Illustrative folio for this demonstration property.",
            "Thank you for staying at The Aurelia Grand.",
        ]
    )
    return "\n".join(rows) + "\n"


def build_csv(guest: Guest, quote: Quote, printed_at: datetime | None = None) -> bytes:
    printed = printed_at or datetime.now()
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(["The Aurelia Grand", "Itemized folio"])
    writer.writerow(["Property", HOTEL_LINE])
    writer.writerow(["Phone", HOTEL_PHONE])
    writer.writerow(["GSTIN (illustrative)", HOTEL_GSTIN])
    writer.writerow(["Folio", csv_safe(guest.bill_no)])
    writer.writerow(["Guest", csv_safe(guest.display_name)])
    writer.writerow(["Room", csv_safe(guest.display_room)])
    writer.writerow(["Phone (guest)", csv_safe(guest.phone.strip())])
    writer.writerow(["Bill date", guest.bill_date])
    writer.writerow(["Check in", guest.check_in])
    writer.writerow(["Check out", guest.check_out])
    writer.writerow(["Payment", csv_safe(guest.payment)])
    writer.writerow(["Billed by", csv_safe(guest.billed_by)])
    writer.writerow(["Folio opened", guest.opened_at])
    writer.writerow(["Printed", printed.strftime("%d %b %Y %H:%M")])
    writer.writerow([])
    writer.writerow(
        [
            "Category",
            "Item",
            "SAC",
            "Unit",
            "Quantity",
            "Rate (INR)",
            "Amount (INR)",
        ]
    )
    for line in quote.lines:
        writer.writerow(
            [
                line.category,
                line.name,
                line.sac,
                line.unit,
                line.qty,
                f"{line.rate:.2f}",
                f"{line.amount:.2f}",
            ]
        )
    writer.writerow([])
    writer.writerow(["Summary", "Amount (INR)"])
    writer.writerow(["Subtotal", f"{quote.subtotal:.2f}"])
    writer.writerow(
        [
            f"Discount ({quote.coupon_code})" if quote.coupon_code else "Discount",
            f"{(-quote.discount):.2f}",
        ]
    )
    writer.writerow(["Net after discount", f"{quote.net:.2f}"])
    writer.writerow(["Service charge (10%)", f"{quote.service_charge:.2f}"])
    writer.writerow(["CGST (9%)", f"{quote.cgst:.2f}"])
    writer.writerow(["SGST (9%)", f"{quote.sgst:.2f}"])
    writer.writerow(["Amount due", f"{quote.grand_total:.2f}"])
    writer.writerow([])
    writer.writerow(
        [
            "Note",
            "Service charge is 10% of the discounted subtotal. "
            "CGST and SGST are each 9% of discounted subtotal plus service charge.",
        ]
    )
    return buffer.getvalue().encode("utf-8-sig")


def build_pdf(guest: Guest, quote: Quote, printed_at: datetime | None = None) -> bytes:
    """Build a formatted, printable PDF receipt for a finalized folio."""
    printed = printed_at or datetime.now()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=17 * mm,
        bottomMargin=18 * mm,
        title=f"Receipt {guest.bill_no}",
        author=HOTEL_NAME,
    )
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="HotelName",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#18302d"),
            alignment=TA_CENTER,
            spaceAfter=2,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReceiptSubtitle",
            parent=styles["Normal"],
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#66736f"),
            alignment=TA_CENTER,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReceiptCell",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            spaceAfter=0,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReceiptCellRight",
            parent=styles["ReceiptCell"],
            alignment=TA_RIGHT,
        )
    )

    def safe_text(value: object) -> str:
        # Core PDF fonts are WinAnsi; replace unsupported characters rather than failing.
        return escape(str(value).encode("cp1252", errors="replace").decode("cp1252"))

    def cell(value: object, right: bool = False, bold: bool = False) -> Paragraph:
        style = styles["ReceiptCellRight"] if right else styles["ReceiptCell"]
        text = safe_text(value)
        return Paragraph(f"<b>{text}</b>" if bold else text, style)

    def pdf_money(amount: Decimal) -> str:
        return format_inr(amount).replace("₹", "INR ")

    story = [
        Paragraph(safe_text(HOTEL_NAME), styles["HotelName"]),
        Paragraph(
            f"{safe_text(HOTEL_LINE)}<br/>{safe_text(HOTEL_PHONE)}"
            f"<br/>GSTIN {safe_text(HOTEL_GSTIN)} (illustrative)",
            styles["ReceiptSubtitle"],
        ),
        Spacer(1, 7 * mm),
    ]

    details = [
        [
            cell("Folio", bold=True),
            cell(guest.bill_no),
            cell("Bill date", bold=True),
            cell(guest.bill_date),
        ],
        [
            cell("Guest", bold=True),
            cell(guest.display_name),
            cell("Room", bold=True),
            cell(guest.display_room),
        ],
        [
            cell("Phone", bold=True),
            cell(guest.phone.strip() or "Not provided"),
            cell("Payment", bold=True),
            cell(guest.payment),
        ],
        [
            cell("Stay", bold=True),
            cell(f"{guest.check_in} to {guest.check_out}"),
            cell("Billed by", bold=True),
            cell(guest.billed_by.strip() or "Front Office"),
        ],
        [
            cell("Folio opened", bold=True),
            cell(guest.opened_at),
            cell("Printed", bold=True),
            cell(printed.strftime("%d %b %Y, %H:%M")),
        ],
    ]
    details_table = Table(details, colWidths=[25 * mm, 59 * mm, 24 * mm, 58 * mm])
    details_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f3f5f4")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LINEBELOW", (0, 0), (-1, -2), 0.35, colors.HexColor("#dce2df")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#dce2df")),
            ]
        )
    )
    story.extend([details_table, Spacer(1, 7 * mm)])

    item_rows = [
        [
            cell("Item / SAC", bold=True),
            cell("Qty", True, True),
            cell("Rate", True, True),
            cell("Amount", True, True),
        ]
    ]
    current_category = ""
    for line in quote.lines:
        if line.category != current_category:
            current_category = line.category
            item_rows.append([cell(current_category, bold=True), "", "", ""])
        item_rows.append(
            [
                Paragraph(
                    f"{safe_text(line.name)}<br/><font color='#66736f'>"
                    f"SAC {safe_text(line.sac)} / {safe_text(line.unit)}</font>",
                    styles["ReceiptCell"],
                ),
                cell(line.qty, True),
                cell(pdf_money(line.rate), True),
                cell(pdf_money(line.amount), True),
            ]
        )
    if not quote.lines:
        item_rows.append([cell("No charges on this folio"), "", "", ""])

    items_table = Table(
        item_rows,
        colWidths=[90 * mm, 15 * mm, 34 * mm, 35 * mm],
        repeatRows=1,
        hAlign="LEFT",
    )
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#18302d")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LINEBELOW", (0, 0), (-1, 0), 0.7, colors.HexColor("#18302d")),
                ("LINEBELOW", (0, 1), (-1, -1), 0.35, colors.HexColor("#e2e7e5")),
            ]
        )
    )
    # Category rows span the table, and their positions vary with the folio contents.
    category_rows = [
        index for index, row in enumerate(item_rows[1:], start=1)
        if all(not value for value in row[1:])
    ]
    if category_rows:
        items_table.setStyle(
            TableStyle(
                [
                    ("SPAN", (0, row), (-1, row))
                    for row in category_rows
                ]
                + [
                    ("BACKGROUND", (0, row), (-1, row), colors.HexColor("#edf1ef"))
                    for row in category_rows
                ]
                + [
                    ("LINEBELOW", (0, row), (-1, row), 0, colors.white)
                    for row in category_rows
                ]
            )
        )
    story.extend([items_table, Spacer(1, 5 * mm)])

    discount_label = (
        f"Discount ({quote.coupon_code})" if quote.coupon_code else "Discount"
    )
    summary_rows = [
        [cell("Subtotal"), cell(pdf_money(quote.subtotal), True)],
        [cell(discount_label), cell(pdf_money(-quote.discount), True)],
        [cell("Net after discount"), cell(pdf_money(quote.net), True)],
        [cell("Service charge (10%)"), cell(pdf_money(quote.service_charge), True)],
        [cell("CGST (9%)"), cell(pdf_money(quote.cgst), True)],
        [cell("SGST (9%)"), cell(pdf_money(quote.sgst), True)],
        [cell("AMOUNT DUE", bold=True), cell(pdf_money(quote.grand_total), True, True)],
    ]
    summary_table = Table(summary_rows, colWidths=[100 * mm, 45 * mm], hAlign="RIGHT")
    summary_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LINEABOVE", (0, -1), (-1, -1), 1, colors.HexColor("#18302d")),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#edf1ef")),
                ("TEXTCOLOR", (0, -1), (-1, -1), colors.HexColor("#18302d")),
            ]
        )
    )
    story.extend(
        [
            summary_table,
            Spacer(1, 6 * mm),
            Paragraph(
                "Service charge is 10% of the discounted subtotal. CGST and SGST "
                "are each 9% of the discounted subtotal plus service charge. "
                "Rack rates are exclusive of service charge and GST.",
                styles["ReceiptSubtitle"],
            ),
            Spacer(1, 2 * mm),
            Paragraph("Thank you for staying at The Aurelia Grand.", styles["ReceiptSubtitle"]),
        ]
    )

    def footer(canvas, _doc) -> None:
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#dce2df"))
        canvas.line(18 * mm, 13 * mm, A4[0] - 18 * mm, 13 * mm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#66736f"))
        canvas.drawString(18 * mm, 8 * mm, "Illustrative folio for this demonstration property")
        canvas.drawRightString(A4[0] - 18 * mm, 8 * mm, f"Page {_doc.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()


def items_in_category(category: str) -> tuple[MenuItem, ...]:
    return tuple(item for item in MENU if item.category == category)
