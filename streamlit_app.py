import streamlit as st
from fpdf import FPDF
from pypdf import PdfReader
import textwrap

st.set_page_config(page_title="Legal Draft Generator - PRO", layout="wide")
st.title("⚖️ Legal Draft Generator - PRO")
st.markdown("India ke liye Professional Legal Drafting Tool")

def safe(t):
    return t.encode('latin-1', 'replace').decode('latin-1')

def create_pdf(text):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    for line in text.split("\n"):
        line = safe(line)
        if line.strip() == "":
            pdf.ln(4)
            continue
        # Lambi line ko 90 character ke tukdo me todo
        wrapped = textwrap.wrap(line, width=90, break_long_words=True, break_on_hyphens=True)
        if not wrapped:
            pdf.ln(4)
        for w in wrapped:
            pdf.multi_cell(0, 7, w)
    return bytes(pdf.output())

st.sidebar.header("📄 Reference PDF (Optional)")
uploaded_pdf = st.sidebar.file_uploader("Purana Draft / Format Upload Karo", type=["pdf"])
ref_text = ""
if uploaded_pdf is not None:
    try:
        reader = PdfReader(uploaded_pdf)
        for i, page in enumerate(reader.pages):
            if i >= 3:
                break
            ref_text += (page.extract_text() or "") + "\n"
        st.sidebar.success(f"PDF Read Ho Gaya! {len(reader.pages)} pages")
        if ref_text:
            st.sidebar.text_area("Reference Preview", ref_text[:1000], height=150)
    except Exception as e:
        st.sidebar.error(f"PDF Error: {e}")

st.sidebar.header("⚙️ Settings")
agreement_type = st.sidebar.selectbox("Agreement Type", ["Rent Agreement", "Sale Deed", "Partnership Deed", "Loan Agreement", "Employment Agreement", "NDA - Non Disclosure", "Service Agreement", "Will / Vasiyat"])
language = st.sidebar.selectbox("Language", ["English", "Hindi + English Mix", "Hinglish"])

st.header("📝 Party Details")
col1, col2 = st.columns(2)
with col1:
    party1 = st.text_input("Party 1 - Naam (e.g. Ramesh Kumar)")
    party1_addr = st.text_area("Party 1 - Address")
    party1_aadhar = st.text_input("Party 1 - Aadhar / PAN")
with col2:
    party2 = st.text_input("Party 2 - Naam (e.g. Suresh Sharma)")
    party2_addr = st.text_area("Party 2 - Address")
    party2_aadhar = st.text_input("Party 2 - Aadhar / PAN")

st.header("📋 Agreement Details")
property_details = st.text_area("Property / Subject Details", placeholder="e.g. Flat No. 101, Mumbai, 500 sq ft")
amount = st.text_input("Amount / Rent (e.g. Rs. 15000 per month)")
duration = st.text_input("Duration (e.g. 11 Months)")
start_date = st.date_input("Start Date")
extra = st.text_area("Extra Clauses / Special Conditions", placeholder="e.g. 1 month notice, No pets allowed")

if st.button("✨ Draft Banao", type="primary", use_container_width=True):
    if not party1 or not party2:
        st.warning("Pehle dono Party ke Naam bharo!")
    else:
        lang_note = "in English" if language == "English" else "in Hindi + English Mix" if language == "Hindi + English Mix" else "in Hinglish"
        draft = f"""{agreement_type.upper()}
This Agreement is made on {start_date} {lang_note}

BETWEEN
{party1}
Address: {party1_addr}
Aadhar/PAN: {party1_aadhar}
(Hereinafter called FIRST PARTY)

AND
{party2}
Address: {party2_addr}
Aadhar/PAN: {party2_aadhar}
(Hereinafter called SECOND PARTY)

WHEREAS the parties have agreed as follows:

1. SUBJECT MATTER:
{property_details}

2. CONSIDERATION / AMOUNT:
{amount}

3. DURATION:
This agreement shall be valid for {duration} starting from {start_date}.

4. TERMS AND CONDITIONS:
{extra}

5. REFERENCE FORMAT NOTE:
"""
        if ref_text:
            draft += f"Draft has been prepared keeping in mind the reference format provided.\n\n"
        else:
            draft += "Standard Indian legal format followed.\n\n"
        draft += """6. GENERAL CLAUSES:
a) Both parties shall abide by the laws of India.
b) Any dispute shall be subject to jurisdiction of local courts.
c) This agreement can be amended only in writing with mutual consent.

IN WITNESS WHEREOF, both parties have signed this agreement.

FIRST PARTY: _________________
SECOND PARTY: _________________
Name: """ + party1 + " / " + party2 + """

WITNESS 1: _________________
WITNESS 2: _________________
"""
        st.success("Draft Taiyaar Hai!")
        st.text_area("Your Draft", draft, height=500)
        st.download_button("📥 Draft TXT Download", draft, file_name="draft.txt")
        try:
            pdf_bytes = create_pdf(draft)
            st.download_button("📄 Draft PDF Download", data=pdf_bytes, file_name="draft.pdf", mime="application/pdf")
        except Exception as e:
            st.error(f"PDF banane me error: {e}")
