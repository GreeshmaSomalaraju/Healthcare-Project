import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from sqlalchemy import create_engine, text

# -------------------------------
# Database Connection
# -------------------------------
username = 'root'
password = 'Root'
host = 'localhost'
port = '3306'
database = 'healthcare_db'
engine = create_engine(f"mysql+pymysql://{username}:{password}@{host}:{port}/{database}")

st.set_page_config(page_title="Healthcare Insights Dashboard 1", layout="wide")
st.title("🏥 Healthcare Insights Dashboard")

# -------------------------------
# Summary Panel (Key Metrics)
# -------------------------------
st.subheader("📊 Key Metrics Overview")
col1, col2, col3, col4 = st.columns(4)

total_patients = pd.read_sql("SELECT COUNT(*) AS total FROM patients", con=engine)["total"][0]
avg_stay = pd.read_sql("SELECT ROUND(AVG(length_of_stay),2) AS avg_stay FROM patients", con=engine)["avg_stay"][0]
avg_bill = pd.read_sql("SELECT ROUND(AVG(billing_amount),2) AS avg_bill FROM patients", con=engine)["avg_bill"][0]
feedback_avg = pd.read_sql("SELECT ROUND(AVG(feedback),2) AS avg_feedback FROM patients WHERE feedback IS NOT NULL", con=engine)["avg_feedback"][0]

col1.metric("Total Patients", total_patients)
col2.metric("Avg Stay", f"{avg_stay} days")
col3.metric("Avg Billing", f"₹{avg_bill}")
col4.metric("Avg Feedback", feedback_avg)

st.markdown("---")

# -------------------------------
# Sidebar Navigation + Filters
# -------------------------------
st.sidebar.header("Navigation")
options = [
    "Admission Trends", "Top Diagnoses", "Bed Occupancy", "Stay Statistics",
    "Seasonal Admissions", "Yearly Avg Billing", "Top Doctors", "Feedback Distribution",
    "Diagnosis vs Stay", "Insurance vs Billing", "Billing by Bed Type",
    "Long Stay Cases", "Same Month Admission-Discharge", "Follow-up Trends", "Doctor Performance"
]
choice = st.sidebar.radio("Select a Report:", options)

# Example filter: year filter (applies to time-based queries)
years = pd.read_sql("SELECT DISTINCT admit_year FROM patients ORDER BY admit_year", con=engine)["admit_year"].tolist()
selected_year = st.sidebar.selectbox("Filter by Year", ["All"] + years)

# -------------------------------
# Queries (with optional filter for year)
# -------------------------------
queries = {
    "Admission Trends": f"""
        SELECT DATE_FORMAT(admit_date, '%Y-%m') AS month, COUNT(*) AS admissions
        FROM patients
        {"WHERE admit_year = " + str(selected_year) if selected_year != "All" else ""}
        GROUP BY month ORDER BY month;
    """,

    "Top Diagnoses": """
        SELECT diagnosis, COUNT(*) AS count
        FROM patients GROUP BY diagnosis ORDER BY count DESC LIMIT 5;
    """,

    "Bed Occupancy": """
        SELECT bed_occupancy, COUNT(*) AS count
        FROM patients GROUP BY bed_occupancy;
    """,

    "Stay Statistics": """
        SELECT AVG(length_of_stay) AS avg_stay, MAX(length_of_stay) AS max_stay
        FROM patients;
    """,

    "Seasonal Admissions": """
        SELECT MONTH(admit_date) AS month, COUNT(*) AS admissions
        FROM patients GROUP BY month ORDER BY month;
    """,

    "Yearly Avg Billing": """
        SELECT admit_year, ROUND(AVG(billing_amount), 2) AS avg_billing
        FROM patients GROUP BY admit_year ORDER BY admit_year;
    """,

    "Top Doctors": """
        SELECT doctor, COUNT(*) AS patients_seen
        FROM patients GROUP BY doctor ORDER BY patients_seen DESC LIMIT 5;
    """,

    "Feedback Distribution": """
        SELECT ROUND(feedback, 1) AS feedback_score, COUNT(*) AS count
        FROM patients WHERE feedback IS NOT NULL
        GROUP BY feedback_score ORDER BY feedback_score DESC;
    """,

    "Diagnosis vs Stay": """
        SELECT diagnosis, ROUND(AVG(length_of_stay), 2) AS avg_stay
        FROM patients GROUP BY diagnosis ORDER BY avg_stay DESC LIMIT 10;
    """,

    "Insurance vs Billing": """
        SELECT 
            ROUND(AVG(health_insurance_amount), 2) AS avg_insurance,
            ROUND(AVG(billing_amount), 2) AS avg_billing,
            ROUND(AVG(billing_amount - health_insurance_amount), 2) AS avg_out_of_pocket
        FROM patients;
    """,

    "Billing by Bed Type": """
        SELECT 
            bed_occupancy,
            ROUND(AVG(billing_amount), 2) AS avg_billing,
            ROUND(AVG(health_insurance_amount), 2) AS avg_insurance,
            ROUND(AVG(billing_amount - health_insurance_amount), 2) AS avg_out_of_pocket
        FROM patients GROUP BY bed_occupancy ORDER BY avg_billing DESC;
    """,

    "Long Stay Cases": """
        SELECT COUNT(*) AS long_stay_cases
        FROM patients WHERE length_of_stay > 10;
    """,

    "Same Month Admission-Discharge": """
        SELECT COUNT(*) AS same_month_cases
        FROM patients
        WHERE MONTH(admit_date) = MONTH(discharge_date) 
        AND YEAR(admit_date) = YEAR(discharge_date);
    """,

    "Follow-up Trends": """
        SELECT MONTH(followup_date) AS followup_month, COUNT(*) AS count
        FROM patients WHERE followup_date IS NOT NULL
        GROUP BY followup_month ORDER BY followup_month;
    """,

    "Doctor Performance": """
        SELECT doctor, ROUND(AVG(feedback), 2) AS avg_feedback, COUNT(*) AS patients
        FROM patients WHERE feedback IS NOT NULL
        GROUP BY doctor HAVING COUNT(*) > 5
        ORDER BY avg_feedback DESC LIMIT 10;
    """
}

# -------------------------------
# Display Selected Report
# -------------------------------
if choice in queries:
    query = queries[choice]
    df = pd.read_sql(text(query), con=engine)

    st.subheader(choice)
    st.dataframe(df, use_container_width=True)

    # Choose chart type based on data
    if "month" in df.columns or "admit_year" in df.columns:
        st.line_chart(df.set_index(df.columns[0]))
    elif "count" in df.columns and len(df) <= 15:
        # Pie chart for feedback distribution
        if choice == "Feedback Distribution":
            fig, ax = plt.subplots()
            ax.pie(df["count"], labels=df["feedback_score"], autopct='%1.1f%%')
            st.pyplot(fig)
        else:
            st.bar_chart(df.set_index(df.columns[0]))
    elif "avg_billing" in df.columns:
        st.bar_chart(df.set_index(df.columns[0]))

    # Insight text
    st.markdown(f"**Insight:** {choice} highlights trends and patterns useful for decision-making.")