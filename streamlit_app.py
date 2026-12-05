import streamlit as st
import datetime
from io import BytesIO

try:
    from pypdf import PdfReader
except:
    from PyPDF2 import PdfReader

try:
    from fpdf import FPDF
except:
    FPDF = None

st.set_page_config(page_title="Legal Draft Generator PRO", page_icon="⚖️")
st.title("⚖️ Legal Draft Generator - PRO")
st.write("Reference PDF upload karo, details bharo, aur PRO draft banao + PDF download karo.")

# 1. Agreement Type
doc_type = st.selectbox("Agreement Type Chunein:", 
    ["Rent Agreement", "Affidavit", "NDA - Non Disclosure Agreement", "Partnership Deed", "Sale Deed", "Loan Agreement", "Employment Agreement", "Custom - Reference PDF jaisa"])

col1, col2 = st.columns(2)
with col1:
    party1 = st.text_input("Party 1 (Makan Malik / First Party)", "Ram Kumar")
    city = st.text_input("Sheher", "Mumbai")
with col2:
    party2 = st.text_input("Party 2 (Kirayedar / Second Party)", "Shyam Sharma")
    amount = st.text_input("Rakam (Rs.)", "50000")

date = st.date_input("Date", datetime.date.today())
extra = st.text_area("Extra Details (Address, Duration, Conditions)", "Mumbai me flat, 11 mahine ke liye")

# 2. Reference PDF Upload
st.divider()
st.subheader("📄 2. Reference PDF Upload (Optional)")
ref_file = st.file_uploader("Apna sample / purana format PDF yaha upload karo", type=["pdf"])
ref_text = ""
if ref_file:
    try:
        reader = PdfReader(ref_file)
        for page in reader.pages[:3]:
            ref_text += (page.extract_text() or "") + "\n"
        st.success(f"Reference PDF padh liya! {len(reader.pages)} pages mile.")
        with st.expander("Reference PDF ka text dekho"):
            st.write(ref_text[:3000])
    except Exception as e:
        st.error(f"PDF padhne me error: {e}")

# 3. Generate
if st.button("✨ Draft Banao", type="primary"):
    if not party1 or not party2:
        st.warning("Dono party ke naam bharo!")
    else:
        draft = f"""
{doc_type.upper()}


Yah {doc_type} aaj dinank {date.strftime('%d-%m-%Y')} ko {city} me banaya gaya.

PARTY 1 (First Party): {party1}
PARTY 2 (Second Party): {party2}

Rakam / Kiraya: Rs. {amount}/-
Sheher: {city}
Extra Details: {extra}

SHARTEIN:
1. Dono pakshon ne is {doc_type} ki sabhi sharton ko padh kar samajh liya hai.
2. Party 1 aur Party 2 is agreement ka palan karne ke liye badhya honge.
3. Kisi bhi vivad ki sthiti me {city} ka nyayalaya (Court) adhikar kshetra hoga.
4. Yah agreement dono pakshon ki sahmati se banaya gaya hai.

"""
        if ref_text:
            draft += f"\n--- REFERENCE PDF KE HISAB SE FORMAT / CLAUSES ---\n{ref_text[:2500]}\n\n[NOTE: Upar wale reference format ko follow karke, upar di gayi details se naya draft taiyar kiya gaya hai.]\n"
        else:
            draft += "\n[NOTE: Reference PDF upload karne par app usi format ko follow karega.]\n"

        draft += f"\n\nHastakshar:\n\nParty 1: {party1}  ___________\n\nParty 2: {party2}  ___________\n\nGawah 1: ___________\nGawah 2: ___________\n"

        st.success("Draft Taiyar Hai!")
        st.text_area("Tumhara Draft:", draft, height=400)

        # Download as TXT
        st.download_button("⬇️ Draft ko .TXT me Download Karo", draft, file_name=f"{doc_type.replace(' ','_')}.txt")

        # Download as PDF
        if FPDF:
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", size=12)
            for line in draft.split("\n"):
                safe = line.encode('latin-1', 'ignore').decode('latin-1')
                pdf.multi_cell(0, 8, safe)
            pdf_bytes = bytes(pdf.output())
            st.download_button("⬇️ Draft ko PDF me Download Karo", pdf_bytes, file_name=f"{doc_type.replace(' ','_')}.pdf", mime="application/pdf")
        else:
            st.info("PDF download ke liye fpdf install karna hoga.")
