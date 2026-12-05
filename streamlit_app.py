import streamlit as st
from fpdf import FPDF
from pypdf import PdfReader
import textwrap
import google.generativeai as genai

st.set_page_config(page_title="Legal Draft Generator - AI PRO", layout="wide")
st.title("⚖️ Legal Draft Generator - AI PRO")

try:
    genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
    model = genai.GenerativeModel("gemini-3.5-flash-lite")
    ai_on = True
except:
    ai_on = False
    st.warning("Secrets me GEMINI_API_KEY nahi mili")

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
        wrapped = textwrap.wrap(line, width=90, break_long_words=True, break_on_hyphens=True)
        for w in wrapped:
            pdf.multi_cell(0, 7, w)
    return bytes(pdf.output())

st.sidebar.header("📄 Reference PDF")
uploaded_pdf = st.sidebar.file_uploader("Purana Draft Upload Karo", type=["pdf"])
ref_text = ""
if uploaded_pdf is not None:
    try:
        reader = PdfReader(uploaded_pdf)
        for i, page in enumerate(reader.pages):
            if i >= 2: break
            ref_text += (page.extract_text() or "") + "\n"
        st.sidebar.success("PDF Read Ho Gaya!")
    except Exception as e:
        st.sidebar.error(f"PDF Error: {e}")

st.sidebar.header("⚙️ Settings")
agreement_type = st.sidebar.selectbox("Agreement Type", ["Rent Agreement", "Sale Deed", "Partnership Deed", "Loan Agreement", "Employment Agreement", "NDA - Non Disclosure", "Service Agreement", "Will / Vasiyat"])
language = st.sidebar.selectbox("Language", ["English", "Hindi + English Mix", "Hinglish"])

st.header("📝 Party Details")
col1, col2 = st.columns(2)
with col1:
    party1 = st.text_input("Party 1 - Naam")
    party1_addr = st.text_area("Party 1 - Address")
with col2:
    party2 = st.text_input("Party 2 - Naam")
    party2_addr = st.text_area("Party 2 - Address")

property_details = st.text_area("Property / Subject Details")
amount = st.text_input("Amount / Rent")
duration = st.text_input("Duration")
start_date = st.date_input("Start Date")
extra = st.text_area("Extra Clauses")

if st.button("✨ AI se Draft Banao", type="primary", use_container_width=True):
    if not party1 or not party2:
        st.warning("Pehle dono Party ke Naam bharo!")
    elif not ai_on:
        st.error("Pehle Secrets me GEMINI_API_KEY dalo!")
    else:
        with st.spinner("Gemini AI Draft likh raha hai..."):
            prompt = f"""You are an expert Indian lawyer. Write a complete professional {agreement_type} in {language}. Party 1: {party1}, Address: {party1_addr} Party 2: {party2}, Address: {party2_addr} Property: {property_details}, Amount: {amount}, Duration: {duration}, Start Date: {start_date} Extra Clauses: {extra} Reference Format: {ref_text[:2000]} Write full legal draft with all clauses, witness section. Use Indian law format."""
            try:
                response = model.generate_content(prompt)
                draft = response.text
                st.success("AI Draft Taiyaar Hai!")
                st.text_area("Your AI Draft", draft, height=600)
                st.download_button("📥 TXT Download", draft, file_name="draft.txt")
                pdf_bytes = create_pdf(draft)
                st.download_button("📄 PDF Download", data=pdf_bytes, file_name="draft.pdf", mime="application/pdf")
            except Exception as e:
                st.error(f"AI Error: {e}")
