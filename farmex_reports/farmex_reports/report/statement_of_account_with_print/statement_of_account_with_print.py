import frappe

# ========================================================
# MAIN EXECUTE FUNCTION
# ========================================================

def execute(filters=None):
    filters = filters or {}

    show_sales_person = filters.get("show_sales_person")

    columns = get_columns(show_sales_person)
    data = []

    report_date = frappe.utils.getdate(
        filters.get("report_date") or frappe.utils.nowdate()
    )

    invoices = get_invoices(filters, show_sales_person)
    payments_map = get_payments_map(invoices)

    for inv in invoices:

        inv_amount = inv.grand_total or 0
        paid_amount = payments_map.get(inv.name, {}).get("paid_amount", 0)
        outstanding = inv_amount - paid_amount

        age_days = frappe.utils.date_diff(report_date, inv.posting_date)
        bucket = get_bucket(age_days)

        future_ref, future_amount = get_future_payments(inv.name)

        row = {
            "posting_date": inv.posting_date,
            "reference": inv.name,
            "customer": inv.customer,
            "invoiced_amount": inv_amount,
        }

        if show_sales_person:
            row["sales_person"] = inv.custom_sales_person or ""

        row.update({
            "lpo_ref": inv.po_no or "",
            "delivery_notes": ",".join(get_delivery_notes(inv.name)),
            "paid_amount": paid_amount,
            "outstanding_amount": outstanding,
            "remaining_balance": outstanding,

            "dec_0_30": outstanding if bucket == "0-30" else 0,
            "nov_31_60": outstanding if bucket == "31-60" else 0,
            "oct_61_90": outstanding if bucket == "61-90" else 0,
            "sep_91_120": outstanding if bucket == "91-120" else 0,
            "aug_121_180": outstanding if bucket == "121-180" else 0,
            "jul_181_above": outstanding if bucket == "181-above" else 0,

            "future_ref": future_ref,
            "future_amount": future_amount,
            "final_balance": outstanding - future_amount
        })

        data.append(row)

    return columns, data


# ========================================================
# FETCH INVOICES — FIXED FILTERS
# ========================================================

def get_invoices(filters, show_sales_person=False):

    conditions = "si.docstatus = 1"

    if filters.get("company"):
        conditions += " AND si.company = %(company)s"
    if filters.get("party"):
        conditions += " AND si.customer = %(party)s"
    if filters.get("party_account"):
        conditions += " AND si.debit_to = %(party_account)s"
    if filters.get("customer_group"):
        conditions += " AND si.customer_group = %(customer_group)s"
    if filters.get("sales_person"):
        conditions += " AND si.custom_sales_person = %(sales_person)s"

    extra_field = ", si.custom_sales_person" if show_sales_person else ""

    return frappe.db.sql(f"""
        SELECT
            si.name,
            si.posting_date,
            si.customer,
            si.po_no,
            si.grand_total
            {extra_field}
        FROM `tabSales Invoice` si
        WHERE {conditions}
        ORDER BY si.posting_date ASC
    """, filters, as_dict=True)


# ========================================================
# PAYMENT ENTRY MAPPING
# ========================================================

def get_payments_map(invoices):
    if not invoices:
        return {}

    invoice_names = tuple(d.name for d in invoices)

    if len(invoice_names) == 1:
        invoice_names = f"('{invoice_names[0]}')"

    pe_refs = frappe.db.sql(f"""
        SELECT
            per.reference_name AS invoice,
            per.allocated_amount AS paid
        FROM tabPayment Entry Reference per
        JOIN tabPayment Entry pe ON pe.name = per.parent
        WHERE per.reference_name IN {invoice_names}
          AND pe.docstatus = 1
    """, as_dict=True)

    payment_map = {}

    for p in pe_refs:
        payment_map.setdefault(p.invoice, {"paid_amount": 0})
        payment_map[p.invoice]["paid_amount"] += p.paid or 0

    return payment_map


# ========================================================
# AGEING BUCKET
# ========================================================

def get_bucket(days):
    if days <= 30:
        return "0-30"
    if 31 <= days <= 60:
        return "31-60"
    if 61 <= days <= 90:
        return "61-90"
    if 91 <= days <= 120:
        return "91-120"
    if 121 <= days <= 180:
        return "121-180"
    if days >= 181:
        return "181-above"
    return "future"


# ========================================================
# DELIVERY NOTES LINKED TO INVOICE
# ========================================================

def get_delivery_notes(invoice):
    dn = frappe.db.sql("""
        SELECT DISTINCT dni.parent
        FROM tabDelivery Note Item dni
        WHERE dni.against_sales_invoice = %s
    """, invoice)

    return [d[0] for d in dn]


# ========================================================
# FUTURE PAYMENT — WILL EXTEND LATER
# ========================================================

def get_future_payments(invoice):
    return "", 0


# ========================================================
# REPORT COLUMNS
# ========================================================

def get_columns(show_sales_person=False):

    columns = [
        {"label": "Posting Date", "fieldname": "posting_date", "fieldtype": "Date", "width": 110},
        {"label": "Reference", "fieldname": "reference", "fieldtype": "Link", "options": "Sales Invoice", "width": 140},
        {"label": "Customer", "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 160},
        {"label": "Invoiced Amount", "fieldname": "invoiced_amount", "fieldtype": "Currency", "width": 120},
    ]

    if show_sales_person:
        columns.append({
            "label": "Sales Person",
            "fieldname": "sales_person",
            "fieldtype": "Data",
            "width": 140
        })

    columns += [
        {"label": "LPO/REF No", "fieldname": "lpo_ref", "fieldtype": "Data", "width": 120},
        {"label": "Delivery Notes", "fieldname": "delivery_notes", "fieldtype": "Data", "width": 150},
        {"label": "Paid Amount", "fieldname": "paid_amount", "fieldtype": "Currency", "width": 120},
        {"label": "Outstanding Amount", "fieldname": "outstanding_amount", "fieldtype": "Currency", "width": 130},
        {"label": "Remaining Balance", "fieldname": "remaining_balance", "fieldtype": "Currency", "width": 130},

        {"label": "Dec (0–30)", "fieldname": "dec_0_30", "fieldtype": "Currency", "width": 110},
        {"label": "Nov (31–60)", "fieldname": "nov_31_60", "fieldtype": "Currency", "width": 110},
        {"label": "Oct (61–90)", "fieldname": "oct_61_90", "fieldtype": "Currency", "width": 110},
        {"label": "Sep (91–120)", "fieldname": "sep_91_120", "fieldtype": "Currency", "width": 110},
        {"label": "Aug (121–180)", "fieldname": "aug_121_180", "fieldtype": "Currency", "width": 110},
        {"label": "Jul (181+)", "fieldname": "jul_181_above", "fieldtype": "Currency", "width": 110},

        {"label": "Future Payment Ref", "fieldname": "future_ref", "fieldtype": "Data", "width": 130},
        {"label": "Future Payment Amount", "fieldname": "future_amount", "fieldtype": "Currency", "width": 130},

        {"label": "Final Remaining Balance", "fieldname": "final_balance", "fieldtype": "Currency", "width": 140},
    ]

    return columns


# ========================================================
# PRINT OUTSTANDING (STYLED PDF)
# ========================================================

@frappe.whitelist()
def print_outstanding(filters):
    import json
    from frappe.utils.pdf import get_pdf
    import base64
    if isinstance(filters, str):
        filters = json.loads(filters)

    cols, data = execute(filters)

    # Group by customer
    grouped = {}
    for d in data:
        grouped.setdefault(d["customer"], [])
        grouped[d["customer"]].append(d)

    # HTML with polished styling
    html = """
    <html>
    <head>
        <style>
            body {
                font-family: 'Helvetica', 'Arial', sans-serif;
                font-size: 12px;
                color: #333;
                margin: 25px;
            }
            h2 {
                font-size: 20px;
                color: #222;
                margin-bottom: 5px;
            }
            .page-break {
                page-break-before: always;
            }
            table {
                width: 100%;
                border-collapse: collapse;
                margin-top: 8px;
                margin-bottom: 20px;
            }
            th {
                background: #f3f4f6;
                padding: 8px;
                border: 1px solid #d1d5db;
                font-weight: bold;
                font-size: 12px;
                text-align: left;
            }
            td {
                padding: 7px;
                border: 1px solid #e5e7eb;
                font-size: 12px;
            }
            tr:nth-child(even) td {
                background: #fafafa;
            }
            .total-row td {
                font-weight: bold;
                background: #eef2ff;
            }
            .header-line {
                height: 2px;
                background: #4f46e5;
                margin-top: 5px;
                margin-bottom: 12px;
            }
        </style>
    </head>
    <body>
    """

    first = True
    for customer, rows in grouped.items():

        total_outstanding = sum(r['outstanding_amount'] for r in rows)

        html += f"""
            <div class="{'page-break' if not first else ''}">
                <h2>{customer}</h2>
                <div class="header-line"></div>

                <table>
                    <tr>
                        <th>Posting Date</th>
                        <th>Invoice No</th>
                        <th>Invoiced Amount</th>
                        <th>Paid Amount</th>
                        <th>Outstanding</th>
                    </tr>
        """

        for r in rows:
            html += f"""
                <tr>
                    <td>{r['posting_date']}</td>
                    <td>{r['reference']}</td>
                    <td>{frappe.utils.fmt_money(r['invoiced_amount'])}</td>
                    <td>{frappe.utils.fmt_money(r['paid_amount'])}</td>
                    <td>{frappe.utils.fmt_money(r['outstanding_amount'])}</td>
                </tr>
            """

        html += f"""
                <tr class="total-row">
                    <td colspan="4">Total Outstanding</td>
                    <td>{frappe.utils.fmt_money(total_outstanding)}</td>
                </tr>
                </table>
            </div>
        """

        first = False

    html += "</body></html>"

    # Convert HTML → PDF
    pdf = get_pdf(html)

    # Convert to Base64 for browser
    encoded = base64.b64encode(pdf).decode("utf-8")

    # Open PDF directly without saving
    return f"data:application/pdf;base64,{encoded}"