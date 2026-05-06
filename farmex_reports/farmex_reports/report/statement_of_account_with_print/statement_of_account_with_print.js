frappe.query_reports["Statement Of Account With Print"] = {
	"filters": [
		{
			fieldname: "company",
			label: "Company",
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
			reqd: 1
		},
		{
			fieldname: "report_date",
			label: "Report Date",
			fieldtype: "Date",
			default: frappe.datetime.get_today()
		},
		{
			fieldname: "cost_center",
			label: "Cost Center",
			fieldtype: "Link",
			options: "Cost Center"
		},
		{
			fieldname: "party",
			label: "Customer",
			fieldtype: "Link",
			options: "Customer"
		},
		{
			fieldname: "party_account",
			label: "Receivable Account",
			fieldtype: "Link",
			options: "Account"
		},
		{
			fieldname: "ageing_based_on",
			label: "Ageing Based On",
			fieldtype: "Select",
			options: ["Due Date", "Posting Date"],
			default: "Posting Date"
		},
		{
			fieldname: "customer_group",
			label: "Customer Group",
			fieldtype: "Link",
			options: "Customer Group"
		},
		{
			fieldname: "sales_person",
			label: "Sales Person",
			fieldtype: "Link",
			options: "Sales Person"
		},
		{
			fieldname: "group_by_party",
			label: "Group By Customer",
			fieldtype: "Check"
		},
		{
			fieldname: "show_sales_person",
			label: "Show Sales Person",
			fieldtype: "Check"
		},
		{
			fieldname: "for_revaluation_journals",
			label: "Revaluation Journals",
			fieldtype: "Check"
		},
		{
			fieldname: "in_party_currency",
			label: "In Party Currency",
			fieldtype: "Check"
		}
	],
	onload: function (report) {
		report.page.add_inner_button("Print Outstanding", function () {
			let filters = report.get_values();
			frappe.call({
				method: "farmex_reports.farmex_reports.report.statement_of_account_with_print.statement_of_account_with_print.print_outstanding",
				args: { filters: filters },
				callback: function (r) {
					if (r.message) {
						window.open(r.message);  // opens PDF directly
					}
				}
			});
		});
	}
};