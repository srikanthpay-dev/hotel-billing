"""One-shot check of folio mathematics. Run with: python check_billing.py"""

from datetime import datetime
from decimal import Decimal

import billing


def check(name: str, got: object, expected: object) -> None:
    if got != expected:
        raise SystemExit(f"{name}: got {got!r} expected {expected!r}")
    print(f"OK {name} = {got}")


def main() -> None:
    check("fmt 980", billing.format_inr(billing.money(980)), "₹980.00")
    check("fmt 45000", billing.format_inr(billing.money(45000)), "₹45,000.00")
    check("fmt 100000", billing.format_inr(billing.money(100000)), "₹1,00,000.00")
    check("fmt neg", billing.format_inr(Decimal("-5860.00")), "-₹5,860.00")

    quote = billing.build_quote({"presidential": 1, "wagyu": 2}, "AURELIA10")
    check("sub", quote.subtotal, Decimal("58600.00"))
    check("disc", quote.discount, Decimal("5860.00"))
    check("net", quote.net, Decimal("52740.00"))
    check("sc", quote.service_charge, Decimal("5274.00"))
    check("cgst", quote.cgst, Decimal("5221.26"))
    check("sgst", quote.sgst, Decimal("5221.26"))
    check("grand", quote.grand_total, Decimal("68456.52"))
    check("applied", quote.coupon_applied, True)

    spa = billing.build_quote({"hammam": 1, "wagyu": 1}, "SPA20")
    check("spa disc", spa.discount, Decimal("1640.00"))
    check("spa net", spa.net, Decimal("13360.00"))

    stay_low = billing.build_quote({"courtyard": 1}, "STAY2000")
    check("stay blocked", stay_low.coupon_applied, False)
    stay_ok = billing.build_quote({"executive": 1}, "STAY2000")
    check("stay disc", stay_ok.discount, Decimal("2000.00"))

    luxe = billing.build_quote({"courtyard": 1}, "LUXE1000")
    check("luxe blocked", luxe.coupon_applied, False)
    unknown = billing.build_quote({"royal": 1}, "NOPE")
    check("unknown", unknown.coupon_message, "That coupon is not recognised.")
    empty = billing.build_quote({}, "")
    check("empty grand", empty.grand_total, Decimal("0.00"))

    guest = billing.Guest(
        "AUR-1",
        "=cmd",
        "1801",
        "+91 98",
        "10 Dec 2026",
        "10 Dec 2026",
        "11 Dec 2026",
        "Card",
        "Front Office",
        "10 Dec 2026, 21:00",
    )
    csv_text = billing.build_csv(guest, quote, datetime(2026, 12, 10, 21, 0)).decode("utf-8-sig")
    assert "68456.52" in csv_text
    assert "Presidential Suite" in csv_text
    assert "'=cmd" in csv_text
    receipt = billing.build_receipt(guest, quote, datetime(2026, 12, 10, 21, 0))
    assert "AMOUNT DUE" in receipt
    assert "₹68,456.52" in receipt
    assert "AURELIA10" in receipt
    pdf = billing.build_pdf(guest, quote, datetime(2026, 12, 10, 21, 0))
    assert pdf.startswith(b"%PDF-")
    assert pdf.rstrip().endswith(b"%%EOF")
    assert len(pdf) > 1000
    empty_pdf = billing.build_pdf(guest, empty, datetime(2026, 12, 10, 21, 0))
    assert empty_pdf.startswith(b"%PDF-")
    print("CSV, text receipt, and PDF receipt OK")
    print(receipt)


if __name__ == "__main__":
    main()
