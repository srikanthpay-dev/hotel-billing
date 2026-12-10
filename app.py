"""The PAYYAVULA SRIKANTH — five-star hotel billing and menu."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import streamlit as st

import billing

st.set_page_config(
    page_title="The PAYYAVULA SRIKANTH | Billing & Menu",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.25rem; max-width: 1220px; }
    .aurelia-kicker {
        letter-spacing: 0.28em;
        text-transform: uppercase;
        color: #d4b483;
        font-size: 0.78rem;
        margin-bottom: 0.15rem;
    }
    .aurelia-title {
        font-family: Georgia, "Palatino Linotype", Palatino, serif;
        font-weight: 600;
        font-size: 2.7rem;
        line-height: 0.95;
        color: #f7f3ea;
        margin: 0 0 0.35rem 0;
    }
    .aurelia-sub { color: #c9c1b2; font-size: 1.02rem; margin-bottom: 0.2rem; }
    .folio-panel {
        border: 1px solid rgba(212, 180, 131, 0.45);
        background: linear-gradient(180deg, rgba(212,180,131,0.08), rgba(255,255,255,0.02));
        border-radius: 14px;
        padding: 0.9rem 1rem 0.35rem 1rem;
        margin: 0.4rem 0 0.8rem 0;
    }
    .folio-row {
        display: flex;
        justify-content: space-between;
        gap: 1rem;
        padding: 0.28rem 0;
        color: #f7f3ea;
        border-bottom: 1px solid rgba(247, 243, 234, 0.08);
    }
    .folio-row.grand {
        border-bottom: 0;
        margin-top: 0.35rem;
        padding-top: 0.55rem;
        font-family: Georgia, "Palatino Linotype", Palatino, serif;
        font-size: 1.35rem;
        color: #f3e2c0;
    }
    .charge-note { color: #b7ad9c; font-size: 0.86rem; margin-top: 0.15rem; }
    div[data-testid="stMetric"] {
        background: #182033;
        border: 1px solid rgba(212, 180, 131, 0.28);
        padding: 0.65rem 0.8rem;
        border-radius: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _init_state() -> None:
    today = date.today()
    st.session_state.setdefault("cart", {})
    st.session_state.setdefault("coupon", "")
    st.session_state.setdefault("bill_no", _new_bill_no())
    st.session_state.setdefault("opened_at", datetime.now().strftime("%d %b %Y, %H:%M"))
    st.session_state.setdefault("guest_name", "")
    st.session_state.setdefault("room", "")
    st.session_state.setdefault("phone", "")
    st.session_state.setdefault("bill_date", today)
    st.session_state.setdefault("check_in", today)
    st.session_state.setdefault("check_out", today + timedelta(days=1))
    st.session_state.setdefault("payment", "Charge to room")
    st.session_state.setdefault("billed_by", "Front Office")
    st.session_state.setdefault("coupon_input", "")
    st.session_state.setdefault("flash", "")


def _new_bill_no() -> str:
    return "AUR-" + datetime.now().strftime("%Y%m%d-%H%M%S")


def _reset_folio() -> None:
    st.session_state.cart = {}
    st.session_state.coupon = ""
    st.session_state.coupon_input = ""
    st.session_state.bill_no = _new_bill_no()
    st.session_state.opened_at = datetime.now().strftime("%d %b %Y, %H:%M")
    st.session_state.flash = "Opened a new folio."
    for key in list(st.session_state.keys()):
        if key.startswith("line_qty_") or key.startswith("add_qty_"):
            del st.session_state[key]


def _load_sample() -> None:
    st.session_state.cart = {"presidential": 1, "wagyu": 2, "hammam": 1}
    st.session_state.coupon = "AURELIA10"
    st.session_state.coupon_input = "AURELIA10"
    st.session_state.guest_name = "Ananya Rao"
    st.session_state.room = "1801"
    st.session_state.phone = "9820098200"
    st.session_state.payment = "Charge to room"
    st.session_state.line_qty_presidential = 1
    st.session_state.line_qty_wagyu = 2
    st.session_state.line_qty_hammam = 1
    st.session_state.flash = "Loaded a sample folio with coupon AURELIA10."


def _add_item(item_id: str) -> None:
    qty = int(st.session_state.get(f"add_qty_{item_id}", 1))
    current = int(st.session_state.cart.get(item_id, 0))
    updated = min(current + qty, 99)
    st.session_state.cart[item_id] = updated
    st.session_state[f"line_qty_{item_id}"] = updated
    item = billing.MENU_BY_ID[item_id]
    st.session_state.flash = f"Added {qty} {billing.unit_word(item.unit, qty)} of {item.name}."


def _set_qty(item_id: str) -> None:
    qty = int(st.session_state.get(f"line_qty_{item_id}", 1))
    if qty <= 0:
        st.session_state.cart.pop(item_id, None)
    else:
        st.session_state.cart[item_id] = qty


def _remove_item(item_id: str) -> None:
    st.session_state.cart.pop(item_id, None)
    st.session_state.pop(f"line_qty_{item_id}", None)
    name = billing.MENU_BY_ID[item_id].name
    st.session_state.flash = f"Removed {name}."


def _apply_coupon() -> None:
    st.session_state.coupon = st.session_state.get("coupon_input", "").strip().upper()


def _clear_coupon() -> None:
    st.session_state.coupon = ""
    st.session_state.coupon_input = ""
    st.session_state.flash = "Coupon cleared."


def _guest() -> billing.Guest:
    def show_date(value: date | datetime) -> str:
        if isinstance(value, datetime):
            value = value.date()
        return value.strftime("%d %b %Y")

    return billing.Guest(
        bill_no=st.session_state.bill_no,
        guest_name=st.session_state.guest_name,
        room=st.session_state.room,
        phone=st.session_state.phone,
        bill_date=show_date(st.session_state.bill_date),
        check_in=show_date(st.session_state.check_in),
        check_out=show_date(st.session_state.check_out),
        payment=st.session_state.payment,
        billed_by=st.session_state.billed_by,
        opened_at=st.session_state.opened_at,
    )


def _summary_html(quote: billing.Quote) -> str:
    rows = [
        ("Subtotal", billing.format_inr(quote.subtotal)),
        (
            f"Discount ({quote.coupon_code})" if quote.coupon_applied else "Discount",
            billing.format_inr(-quote.discount) if quote.discount else billing.format_inr(quote.discount),
        ),
        ("Net", billing.format_inr(quote.net)),
        ("Service charge (10%)", billing.format_inr(quote.service_charge)),
        ("CGST (9%)", billing.format_inr(quote.cgst)),
        ("SGST (9%)", billing.format_inr(quote.sgst)),
    ]
    body = "".join(
        f'<div class="folio-row"><span>{label}</span><span>{amount}</span></div>'
        for label, amount in rows
    )
    grand = (
        f'<div class="folio-row grand"><span>Amount due</span>'
        f"<span>{billing.format_inr(quote.grand_total)}</span></div>"
    )
    return f'<div class="folio-panel">{body}{grand}</div>'


def _render_menu(category: str) -> None:
    for item in billing.items_in_category(category):
        on_folio = int(st.session_state.cart.get(item.id, 0))
        with st.container(border=True):
            info, action = st.columns([3.1, 1.5])
            with info:
                st.markdown(f"**{item.name}**")
                st.caption(item.detail)
                st.markdown(
                    f"{billing.format_inr(item.price)} / {item.unit}"
                    + (f"  ·  On folio: {on_folio}" if on_folio else "")
                )
            with action:
                st.number_input(
                    "Quantity",
                    min_value=1,
                    max_value=30,
                    value=1,
                    step=1,
                    key=f"add_qty_{item.id}",
                )
                st.button(
                    "Add to folio",
                    key=f"add_{item.id}",
                    type="primary",
                    use_container_width=True,
                    on_click=_add_item,
                    args=(item.id,),
                )


def _render_lines(quote: billing.Quote) -> None:
    if not quote.lines:
        st.info("The folio is empty. Add a suite, a table, or a treatment.")
        return
    current = ""
    for line in quote.lines:
        if line.category != current:
            current = line.category
            st.markdown(f"**{current}**")
        label, qty_col, remove_col = st.columns([3.2, 1.3, 0.9])
        with label:
            st.markdown(line.name)
            st.caption(
                f"{billing.format_inr(line.rate)} / {line.unit}"
                f"  ·  {billing.format_inr(line.amount)}"
            )
        with qty_col:
            st.number_input(
                "Quantity",
                min_value=1,
                max_value=99,
                value=line.qty,
                step=1,
                key=f"line_qty_{line.item_id}",
                on_change=_set_qty,
                args=(line.item_id,),
            )
        with remove_col:
            st.button(
                "Remove",
                key=f"remove_{line.item_id}",
                use_container_width=True,
                on_click=_remove_item,
                args=(line.item_id,),
            )


def _render_sidebar() -> None:
    with st.sidebar:
        st.markdown("##### Guest folio")
        st.caption(st.session_state.bill_no)
        st.text_input("Guest name", key="guest_name", placeholder="Walk-in guest")
        st.text_input("Room", key="room", placeholder="1801")
        st.text_input("Phone", key="phone", placeholder="10-digit mobile")
        st.date_input("Bill date", key="bill_date")
        stay_left, stay_right = st.columns(2)
        with stay_left:
            st.date_input("Check in", key="check_in")
        with stay_right:
            st.date_input("Check out", key="check_out")
        st.selectbox(
            "Payment",
            ["Charge to room", "Card", "UPI", "Cash", "City ledger"],
            key="payment",
        )
        st.text_input("Billed by", key="billed_by")
        st.divider()
        st.button("Load sample folio", use_container_width=True, on_click=_load_sample)
        st.button("New folio", use_container_width=True, on_click=_reset_folio)
        st.caption("New folio clears items and the coupon, and keeps the guest details.")
        st.divider()
        st.markdown("##### Charges")
        st.caption(
            "Rack rates are exclusive of a 10% service charge. "
            "CGST 9% and SGST 9% apply to the discounted subtotal plus service charge."
        )


def _render_header(quote: billing.Quote) -> None:
    st.markdown('<div class="aurelia-kicker">Five-star hotel</div>', unsafe_allow_html=True)
    st.markdown('<div class="aurelia-title">The Aurelia Grand</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="aurelia-sub">Billing and menu for rooms, dining, and the spa.</div>',
        unsafe_allow_html=True,
    )
    metric_cols = st.columns(4)
    metric_cols[0].metric("Subtotal", billing.format_inr(quote.subtotal))
    metric_cols[1].metric("Discount", billing.format_inr(quote.discount))
    metric_cols[2].metric("Service & GST", billing.format_inr(quote.service_and_tax))
    metric_cols[3].metric("Amount due", billing.format_inr(quote.grand_total))


def main() -> None:
    _init_state()
    if st.session_state.flash:
        st.toast(st.session_state.flash)
        st.session_state.flash = ""

    quote = billing.build_quote(st.session_state.cart, st.session_state.coupon)
    _render_sidebar()
    _render_header(quote)

    if st.session_state.check_out < st.session_state.check_in:
        st.warning("Check-out is before check-in. The folio can still be billed.")

    menu_col, bill_col = st.columns([1.15, 0.95], gap="large")
    with menu_col:
        st.subheader("Menu")
        rooms, dining, spa = st.tabs(list(billing.CATEGORIES))
        with rooms:
            st.caption("Per night. Add several nights as the quantity.")
            _render_menu("Luxury Rooms")
        with dining:
            st.caption("Per portion, glass, or guest. Add a quantity for each cover.")
            _render_menu("Fine Dining Food")
        with spa:
            st.caption("Per session. A couples ritual is one session for the suite.")
            _render_menu("Spa Services")

    with bill_col:
        st.subheader("Itemized folio")
        _render_lines(quote)
        st.markdown(_summary_html(quote), unsafe_allow_html=True)
        for category in billing.CATEGORIES:
            total = quote.category_total(category)
            if total > 0:
                st.caption(f"{category}: {billing.format_inr(total)}")

        st.markdown("**Coupon**")
        coupon_box, apply_box = st.columns([2.2, 1])
        with coupon_box:
            st.text_input(
                "Coupon code",
                key="coupon_input",
                placeholder="AURELIA10",
                label_visibility="collapsed",
            )
        with apply_box:
            st.button("Apply", use_container_width=True, on_click=_apply_coupon)
        if quote.coupon_applied:
            st.success(f"{quote.coupon_code}: {quote.coupon_label}")
            st.button("Remove coupon", on_click=_clear_coupon)
        elif quote.coupon_message and st.session_state.coupon:
            st.error(quote.coupon_message)
        with st.expander("Available coupons"):
            for coupon in billing.COUPONS.values():
                st.markdown(f"**{coupon.code}** — {coupon.label}")

        guest = _guest()
        csv_bytes = billing.build_csv(guest, quote)
        receipt = billing.build_receipt(guest, quote)
        pdf_bytes = billing.build_pdf(guest, quote)
        file_stem = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in guest.bill_no)
        pdf_col, csv_col, text_col = st.columns(3)
        with pdf_col:
            st.download_button(
                "Download PDF receipt",
                data=pdf_bytes,
                file_name=f"{file_stem}.pdf",
                mime="application/pdf",
                use_container_width=True,
                type="primary",
                disabled=not quote.lines,
            )
        with csv_col:
            st.download_button(
                "Download CSV",
                data=csv_bytes,
                file_name=f"{file_stem}.csv",
                mime="text/csv",
                use_container_width=True,
                disabled=not quote.lines,
            )
        with text_col:
            st.download_button(
                "Download text receipt",
                data=receipt.encode("utf-8"),
                file_name=f"{file_stem}.txt",
                mime="text/plain",
                use_container_width=True,
                disabled=not quote.lines,
            )
        with st.expander("Preview text receipt"):
            st.code(receipt, language=None)
        st.caption(
            "GSTIN 27AUREL1234F1Z5 is illustrative. "
            "This folio is for The Aurelia Grand demonstration property."
        )


main()
