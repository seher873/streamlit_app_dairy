import streamlit as st
import sqlite3
from fpdf import FPDF
from datetime import datetime
import os

from PIL import Image, ImageDraw, ImageFont

# ---------------------------
# Database Operations Class
# ---------------------------
class DairyDB:
    def __init__(self, db_name="dairy.db"):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.create_table()

    def create_table(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                date TEXT,
                shift TEXT,
                mound REAL,
                kg REAL,
                rate REAL
            )
        """)
        # Add new columns if they don't exist
        self.add_column_if_not_exists("records", "mandi_rate", "REAL")
        self.add_column_if_not_exists("records", "avg_rate", "REAL")
        self.add_column_if_not_exists("records", "remaining_amount", "REAL")
        self.add_column_if_not_exists("records", "paid_amount", "REAL")
        self.add_column_if_not_exists("records", "bandi", "REAL")
        self.add_column_if_not_exists("records", "rent", "REAL") # New column for rent
        self.add_column_if_not_exists("records", "commission", "REAL")
        self.add_column_if_not_exists("records", "total", "REAL")
        self.conn.commit()

    def add_column_if_not_exists(self, table_name, column_name, column_type):
        cursor = self.conn.cursor()
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = [col[1] for col in cursor.fetchall()]
        if column_name not in columns:
            self.conn.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}")

    def add_record(self, name, date, shift, mound, kg, rate, mandi_rate, avg_rate, remaining_amount, paid_amount, bandi, rent, commission, total):
        self.conn.execute("INSERT INTO records (name, date, shift, mound, kg, rate, mandi_rate, avg_rate, remaining_amount, paid_amount, bandi, rent, commission, total) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                          (name, date, shift, mound, kg, rate, mandi_rate, avg_rate, remaining_amount, paid_amount, bandi, rent, commission, total))
        self.conn.commit()

    def get_records(self, name, date):
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM records WHERE name = ? AND date = ?", (name, date))
        return cur.fetchall()

    def get_all_records(self, name):
        cur = self.conn.cursor()
        cur.execute("SELECT id, name, date, shift, mound, kg, rate, mandi_rate, avg_rate, remaining_amount, paid_amount, bandi, rent, commission,total FROM records WHERE name = ? ORDER BY date", (name,))
        return cur.fetchall()

    def get_record_count(self, name):
        cur = self.conn.cursor()
        cur.execute("SELECT COUNT(*) FROM records WHERE name = ?", (name,))
        return cur.fetchone()[0]

    def get_monthly_records(self, name, month, year):
        cur = self.conn.cursor()
        cur.execute("""
            SELECT id, name, date, shift, mound, kg, rate, mandi_rate, avg_rate, remaining_amount, paid_amount, bandi, rent, commission,total
            FROM records
            WHERE name = ? AND strftime('%Y-%m', date) = ?
            ORDER BY date
        """, (name, f"{year}-{month:02d}"))
        return cur.fetchall()

    def delete_record(self, record_id):
        self.conn.execute("DELETE FROM records WHERE id = ?", (record_id,))
        self.conn.commit()

    def update_record(self, record_id, name, date, shift, mound, kg, rate, mandi_rate, avg_rate, remaining_amount, paid_amount, bandi, rent, commission, total):
        self.conn.execute("""
            UPDATE records
            SET name = ?, date = ?, shift = ?, mound = ?, kg = ?, rate = ?,
                mandi_rate = ?, avg_rate = ?, remaining_amount = ?,
                paid_amount = ?, bandi = ?, rent = ?, commission = ?, total = ?
            WHERE id = ?
        """, (name, date, shift, mound, kg, rate, mandi_rate, avg_rate, remaining_amount, paid_amount, bandi, rent, commission, total, record_id))
        self.conn.commit()

    def get_all_records_unfiltered(self):
        cur = self.conn.cursor()
        cur.execute("SELECT id, name, date, shift, mound, kg, rate, mandi_rate, avg_rate, remaining_amount, paid_amount, bandi, commission ,total FROM records ORDER BY name, date")
        return cur.fetchall()

# ---------------------------
# PDF Export Function
# ---------------------------
def export_pdf(name, records):
    try:
        logo_path = "nn_app_dairy/nnnn/logo.jpeg"  # Changed to JPEG
        
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", "B", 16)
        pdf.set_text_color(0, 51, 102)  # Dark blue color

        if os.path.exists(logo_path):
            pdf.image(logo_path, x=10, y=8, w=40) # Adjusted width
        
        # Title & Name at top
        pdf.set_y(40) # Move down to avoid overlapping the logo
        pdf.cell(0, 10, "Malik Obaid Dairy Record", ln=True, align="C")
        pdf.set_font("Arial", size=12)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(0, 10, f"Customer Name: {name}", ln=True, align="C")
        pdf.ln(10)

        headers = ["Date", "Shift", "Mound", "Kg", "Rate", "Total"]
        col_widths = [30, 30, 25, 25, 25, 25]

        # Header row with background color
        pdf.set_fill_color(200, 220, 255)
        for i, header in enumerate(headers):
            pdf.cell(col_widths[i], 10, header, border=1, fill=True, align='C')
        pdf.ln()

        total_mound = 0
        total_kg = 0
        total_amount = 0
        paid_amount =0
        renaining_amount =0

        for rec in records:
            rec_id, _, rec_date, shift, mound, kg, rate, _, _, remaining_amount_val, paid_amount_val, bandi, commission, total_val, rec_rent = rec # Unpack all fields, including total and rent
            # Use total_val from the database, or calculate if None
            total = total_val if total_val is not None else (mound * rate if rate else 0)
            total_mound += mound
            total_kg += kg
            total_amount += total # This line is already updated

            pdf.cell(col_widths[0], 10, str(rec_date), border=1)
            pdf.cell(col_widths[1], 10, str(shift), border=1)
            pdf.cell(col_widths[2], 10, f"{mound:.2f}", border=1, align='R')
            pdf.cell(col_widths[3], 10, f"{kg:.2f}", border=1, align='R')
            pdf.cell(col_widths[4], 10, f"{rate:.2f}" if rate is not None else "N/A", border=1, align='R')
            pdf.cell(col_widths[5], 10, f"{total:.2f}" if total is not None else "N/A", border=1, align='R')
            pdf.ln()

        pdf.ln(5)
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, f"Total Mound: {total_mound:.2f}", ln=True)
        pdf.cell(0, 10, f"Total Kg: {total_kg:.2f}", ln=True)
        pdf.cell(0, 10, f"Total Amount: {total_amount:.2f}", ln=True)
        # Add Paid Amount, Remaining Amount and Rent to the PDF
        # Use the unpacked remaining_amount_val and paid_amount_val
        pdf.cell(0, 10, f"Paid Amount: {paid_amount_val:.2f}", ln=True)
        pdf.cell(0, 10, f"Remaining Amount: {remaining_amount_val:.2f}", ln=True)
        pdf.cell(0, 10, f"Rent: {rec_rent:.2f}", ln=True) # Display Rent in PDF

        # Save PDF to a local folder "exports"
        output_folder = "exports"
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)

        file_name = f"{name}_dairy.pdf".replace(" ", "_")
        file_path = os.path.join(output_folder, file_name)
        pdf.output(file_path)
        return file_path
    except Exception as e:
        st.error(f"PDF export failed: {e}")
        return None

def export_monthly_pdf(name, records, month, year):
    try:
        logo_path = "nn_app_dairy/nnnn/logo.jpeg"
        
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", "B", 16)
        pdf.set_text_color(0, 51, 102)  # Dark blue color

        if os.path.exists(logo_path):
            pdf.image(logo_path, x=10, y=8, w=40)
        
        pdf.set_y(40)
        pdf.cell(0, 10, "Malik Obaid Dairy Monthly Report", ln=True, align="C")
        pdf.set_font("Arial", size=12)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(0, 10, f"Customer Name: {name}", ln=True, align="C")
        pdf.cell(0, 10, f"Month: {month}/{year}", ln=True, align="C")
        pdf.ln(10)

        headers = ["Date", "Shift", "Mound", "Kg", "Rate", "Total"]
        col_widths = [30, 30, 25, 25, 25, 25]

        pdf.set_fill_color(200, 220, 255)
        for i, header in enumerate(headers):
            pdf.cell(col_widths[i], 10, header, border=1, fill=True, align='C')
        pdf.ln()

        total_mound = 0
        total_kg = 0
        total_amount = 0

        for rec in records:
            rec_id, _, rec_date, shift, mound, kg, rate, _, _, remaining_amount_val, paid_amount_val, bandi, commission, total_val, rec_rent = rec # Unpack all fields, including total and rent
            total = total_val if total_val is not None else (mound * rate if rate else 0)
            total_mound += mound
            total_kg += kg
            total_amount += total

            pdf.cell(col_widths[0], 10, str(rec_date), border=1)
            pdf.cell(col_widths[1], 10, str(shift), border=1)
            pdf.cell(col_widths[2], 10, f"{mound:.2f}", border=1, align='R')
            pdf.cell(col_widths[3], 10, f"{kg:.2f}", border=1, align='R')
            pdf.cell(col_widths[4], 10, f"{rate:.2f}" if rate is not None else "N/A", border=1, align='R')
            pdf.cell(col_widths[5], 10, f"{total:.2f}" if total is not None else "N/A", border=1, align='R')
            pdf.ln()

        pdf.ln(5)
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 10, f"Total Mound: {total_mound:.2f}", ln=True)
        pdf.cell(0, 10, f"Total Kg: {total_kg:.2f}", ln=True)
        pdf.cell(0, 10, f"Total Amount: {total_amount:.2f}", ln=True)
        # Add Paid Amount and Remaining Amount to the monthly PDF
        pdf.cell(0, 10, f"Paid Amount: {paid_amount_val:.2f}", ln=True)
        pdf.cell(0, 10, f"Remaining Amount: {remaining_amount_val:.2f}", ln=True)
        pdf.cell(0, 10, f"Rent: {rec_rent:.2f}", ln=True) # Display Rent in Monthly PDF

        output_folder = "exports"
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)

        file_name = f"{name}_{year}-{month:02d}_monthly_dairy.pdf".replace(" ", "_")
        file_path = os.path.join(output_folder, file_name)
        pdf.output(file_path)
        return file_path
    except Exception as e:
        st.error(f"Monthly PDF export failed: {e}")
        return None

# ---------------------------
# Streamlit UI
# ---------------------------
st.title(" Dairy Entry App")

db = DairyDB()

def number_input_with_buttons(label, min_value, format_str, value, key):
    # Initialize session state for the number input if it doesn't exist
    if f'{key}_num' not in st.session_state:
        st.session_state[f'{key}_num'] = value

    col_minus10, col_minus5, col_minus1, col_num, col_plus1, col_plus5, col_plus10 = st.columns([0.1, 0.1, 0.1, 0.4, 0.1, 0.1, 0.1])
    
    with col_num:
        # Display the number input, its value is controlled by session state
        new_num_value = st.number_input(label, min_value=min_value, format=format_str, value=st.session_state[f'{key}_num'], key=f"{key}_raw_num")
        # Update session state if the number input itself is changed
        if new_num_value != st.session_state[f'{key}_num']:
            st.session_state[f'{key}_num'] = new_num_value

    # Define a callback function for button clicks
    def update_num_value(change_amount):
        st.session_state[f'{key}_num'] = max(min_value, st.session_state[f'{key}_num'] + change_amount)
        
    with col_minus10:
        st.button("-10", key=f"{key}_minus10", on_click=update_num_value, args=(-10,))
    with col_minus5:
        st.button("-5", key=f"{key}_minus5", on_click=update_num_value, args=(-5,))
    with col_minus1:
        st.button("-1", key=f"{key}_minus1", on_click=update_num_value, args=(-1,))
    with col_plus1:
        st.button("+1", key=f"{key}_plus1", on_click=update_num_value, args=(1,))
    with col_plus5:
        st.button("+5", key=f"{key}_plus5", on_click=update_num_value, args=(5,))
    with col_plus10:
        st.button("+10", key=f"{key}_plus10", on_click=update_num_value, args=(10,))
        
    return st.session_state[f'{key}_num']

def display_and_edit_record_ui(records, key_prefix):
    if records:
        record_options = [f"ID: {rec[0]} | Date: {rec[2]} | Shift: {rec[3]} | Mound: {rec[4]:.2f} | Kg: {rec[5]:.2f}" for rec in records]
        selected_record_option = st.selectbox("Select a record to view/edit", record_options, key=f"{key_prefix}select_record")

        if selected_record_option:
            selected_record_id = int(selected_record_option.split('|')[0].split(':')[1].strip())
            selected_record = next((rec for rec in records if rec[0] == selected_record_id), None)

            if selected_record:
                st.subheader(f"Edit Record ID: {selected_record_id}")
                rec_id, rec_name, rec_date, rec_shift, rec_mound, rec_kg, rec_rate, rec_mandi_rate, rec_avg_rate, rec_remaining_amount, rec_paid_amount, rec_bandi, rec_rent, rec_commission, rec_total = selected_record

                edit_name = st.text_input("Customer Name", value=rec_name, key=f"{key_prefix}edit_name_{rec_id}")
                edit_date = st.date_input("Date", value=datetime.strptime(rec_date, "%Y-%m-%d"), key=f"{key_prefix}edit_date_{rec_id}").strftime("%Y-%m-%d")
                edit_shift = st.selectbox("Shift", ["Morning", "Evening"], index=["Morning", "Evening"].index(rec_shift), key=f"{key_prefix}edit_shift_{rec_id}")

                edit_mound = number_input_with_buttons("Mound", min_value=0.0, format_str="%.2f", value=rec_mound, key=f"{key_prefix}edit_mound_{rec_id}")
                edit_kg = number_input_with_buttons("Kg", min_value=0.0, format_str="%.2f", value=rec_kg, key=f"{key_prefix}edit_kg_{rec_id}")
                edit_rate = number_input_with_buttons("Rate (optional)", min_value=0.0, format_str="%.2f", value=rec_rate if rec_rate is not None else 0.0, key=f"{key_prefix}edit_rate_{rec_id}")
                edit_mandi_rate = number_input_with_buttons("Mandi Rate", min_value=0.0, format_str="%.2f", value=rec_mandi_rate if rec_mandi_rate is not None else 0.0, key=f"{key_prefix}edit_mandi_rate_{rec_id}")
                edit_avg_rate = number_input_with_buttons("Average Rate", min_value=0.0, format_str="%.2f", value=rec_avg_rate if rec_avg_rate is not None else 0.0, key=f"{key_prefix}edit_avg_rate_{rec_id}")
                edit_remaining_amount = number_input_with_buttons("Remaining Amount", min_value=0.0, format_str="%.2f", value=rec_remaining_amount if rec_remaining_amount is not None else 0.0, key=f"{key_prefix}edit_remaining_amount_{rec_id}")
                edit_paid_amount = number_input_with_buttons("Paid Amount", min_value=0.0, format_str="%.2f", value=rec_paid_amount if rec_paid_amount is not None else 0.0, key=f"{key_prefix}edit_paid_amount_{rec_id}")
                edit_bandi = number_input_with_buttons("Bandi", min_value=0.0, format_str="%.2f", value=rec_bandi if rec_bandi is not None else 0.0, key=f"{key_prefix}edit_bandi_{rec_id}")
                edit_rent = number_input_with_buttons("Rent", min_value=0.0, format_str="%.2f", value=rec_rent if rec_rent is not None else 0.0, key=f"{key_prefix}edit_rent_{rec_id}") # New input for rent
                edit_commission = number_input_with_buttons("Commission", min_value=0.0, format_str="%.2f", value=rec_commission if rec_commission is not None else 0.0, key=f"{key_prefix}edit_commission_{rec_id}")
                edit_total = number_input_with_buttons("Total", min_value=0.0, format_str="%.2f", value=rec_total if rec_total is not None else 0.0, key=f"{key_prefix}edit_total_{rec_id}")

                if st.button(f"Update Entry {rec_id}", key=f"{key_prefix}update_{rec_id}"):
                    try:
                        db.update_record(rec_id, edit_name, edit_date, edit_shift, edit_mound, edit_kg, edit_rate, edit_mandi_rate, edit_avg_rate, edit_remaining_amount, edit_paid_amount, edit_bandi, edit_rent, edit_commission, edit_total)
                        st.success(f"Record {rec_id} updated successfully.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to update record: {e}")

                if st.button(f"Delete Entry {rec_id}", key=f"{key_prefix}delete_{rec_id}"):
                    try:
                        db.delete_record(rec_id)
                        st.success(f"Record {rec_id} deleted successfully.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to delete record: {e}")

                st.subheader("Milkman Calculations")
                # If a specific calculation for Mandi Rate is needed in the future, add it here.
                st.write(f"**Mandi Rate:** {rec_mandi_rate:.2f}" if rec_mandi_rate is not None else "**Mandi Rate:** N/A")
                st.write(f"**Average Rate:** {rec_avg_rate:.2f}" if rec_avg_rate is not None else "**Average Rate:** N/A")
                st.write(f"**Remaining Amount:** {rec_remaining_amount:.2f}" if rec_remaining_amount is not None else "**Remaining Amount:** N/A")
                st.write(f"**Paid Amount:** {rec_paid_amount:.2f}" if rec_paid_amount is not None else "**Paid Amount:** N/A")
                st.write(f"**Bandi:** {rec_bandi:.2f}" if rec_bandi is not None else "**Bandi:** N/A")
                st.write(f"**Rent:** {rec_rent:.2f}" if rec_rent is not None else "**Rent:** N/A") # Display Rent
                st.write(f"**Commission:** {rec_commission:.2f}" if rec_commission is not None else "**Commission:** N/A")
                st.write(f"**Total:** {rec_total:.2f}" if rec_total is not None else "**Total:** N/A")
            
        if st.button("📄 Export PDF", key=f"{key_prefix}export_pdf"):
            # The export_pdf function expects a single customer name and its records.
            # For 'All Dairy Records' view, if we have a selected record, we export that customer's records.
            # If no specific record is selected (e.g., in monthly report context), we need to decide what to export.
            # For now, let's assume this button is only relevant when a customer is identified.
            if len(set(rec[1] for rec in records)) == 1: # Check if all records belong to one customer
                customer_name_for_pdf = records[0][1]
                path = export_pdf(customer_name_for_pdf, records)
                if path:
                    with open(path, "rb") as file:
                        st.download_button(label="Download PDF", data=file, file_name=os.path.basename(path), key=f"{key_prefix}download_pdf")
            else:
                st.warning("PDF export is available for a single customer's records only.")
    else:
        st.info("No records found for this selection.")

show_all_entries = st.sidebar.checkbox("Show All Entries")

# Add Entry Form
with st.sidebar.expander("➕ Add New Entry"):
    name = st.text_input("Customer Name", key="add_name")
    date = st.date_input("Date", value=datetime.today(), key="add_date").strftime("%Y-%m-%d")
    shift = st.selectbox("Shift", ["Morning", "Evening"], key="add_shift")

    mound = number_input_with_buttons("Mound", min_value=0.0, format_str="%.2f", value=0.0, key="add_mound")
    kg = number_input_with_buttons("Kg", min_value=0.0, format_str="%.2f", value=0.0, key="add_kg")
    rate = number_input_with_buttons("Rate (optional)", min_value=0.0, format_str="%.2f", value=0.0, key="add_rate")
    mandi_rate = number_input_with_buttons("Mandi Rate", min_value=0.0, format_str="%.2f", value=0.0, key="add_mandi_rate")
    avg_rate = number_input_with_buttons("Average Rate", min_value=0.0, format_str="%.2f", value=0.0, key="add_avg_rate")
    remaining_amount = number_input_with_buttons("Remaining Amount", min_value=0.0, format_str="%.2f", value=0.0, key="add_remaining_amount")
    paid_amount = number_input_with_buttons("Paid Amount", min_value=0.0, format_str="%.2f", value=0.0, key="add_paid_amount")
    bandi = number_input_with_buttons("Bandi", min_value=0.0, format_str="%.2f", value=0.0, key="add_bandi")
    rent = number_input_with_buttons("Rent", min_value=0.0, format_str="%.2f", value=0.0, key="add_rent") # New input for rent
    commission = number_input_with_buttons("Commission", min_value=0.0, format_str="%.2f", value=0.0, key="add_commission")

    if st.button("Add Entry", key="add_entry_button"):
        if not name.strip():
            st.error("Please enter a customer name.")
        else:
            try:
                # Need to calculate total here if not provided
                calculated_total = (mound * rate) if (mound is not None and rate is not None) else 0.0
                db.add_record(name, date, shift, mound, kg, rate, mandi_rate, avg_rate, remaining_amount, paid_amount, bandi, rent, commission, calculated_total)
                st.success("Record added successfully.")
                st.rerun()
            except Exception as e:
                st.error(f"Failed to add record: {e}")

records = [] # Initialize records here
customer_name_for_view = "" # Initialize globally to avoid NameError

if not show_all_entries:
    customer_name_for_view = st.sidebar.text_input("Enter Customer Name to View Records", key="view_name")
    if customer_name_for_view.strip(): # Only fetch records if a name is provided
        st.subheader(f"Saved Records for {customer_name_for_view}")
        records = db.get_all_records(customer_name_for_view)
        record_count = db.get_record_count(customer_name_for_view)
        st.write(f"Total entries for {customer_name_for_view}: **{record_count}**")
        display_and_edit_record_ui(records, "filtered_")
    else:
        st.info("Please enter a customer name to see records.")

else: # show_all_entries is True
    st.subheader("All Dairy Records")
    all_records_unfiltered = db.get_all_records_unfiltered()
    if all_records_unfiltered:
        customer_names = sorted(list(set(rec[1] for rec in all_records_unfiltered)))
        selected_customer_for_all = st.selectbox("Select Customer to View All Records", customer_names, key="all_records_customer_select")
        
        if selected_customer_for_all:
            customer_name_for_view = selected_customer_for_all # Update for Monthly Report
            records_for_selected_customer = db.get_all_records(selected_customer_for_all)
            record_count = db.get_record_count(selected_customer_for_all)
            st.subheader(f"All Records for {selected_customer_for_all}")
            st.write(f"Total entries for {selected_customer_for_all}: **{record_count}**")
            display_and_edit_record_ui(records_for_selected_customer, "all_filtered_")
    else:
        st.info("No records found in the database.")

# Monthly Report section
st.sidebar.subheader("Monthly Report")
col1, col2 = st.sidebar.columns(2)
with col1:
    month_selection = st.sidebar.selectbox("Select Month", range(1, 13), index=datetime.today().month - 1, key="month_select")
with col2:
    year_selection = st.sidebar.selectbox("Select Year", range(2020, datetime.today().year + 1), index=datetime.today().year - 2020, key="year_select")

if st.sidebar.button("📈 Generate Monthly Report PDF"):
    if customer_name_for_view.strip():
        monthly_records = db.get_monthly_records(customer_name_for_view, month_selection, year_selection)
        if monthly_records:
            monthly_pdf_path = export_monthly_pdf(customer_name_for_view, monthly_records, month_selection, year_selection)
            if monthly_pdf_path:
                with open(monthly_pdf_path, "rb") as file:
                    st.download_button(label="Download Monthly PDF", data=file, file_name=os.path.basename(monthly_pdf_path), key="download_monthly_pdf")
        else:
            st.info(f"No records found for {customer_name_for_view} in {month_selection}/{year_selection}.")
    else:
        st.error("Please enter a customer name to generate a monthly report.")
