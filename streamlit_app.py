import streamlit as st

st.set_page_config(page_title="Legal Draft App", page_icon="⚖️")
st.title("⚖️ Legal Draft Generator")
st.write("Apna simple legal draft yaha banaiye")

party1 = st.text_input("Party 1 ka naam (e.g. Ram Kumar)")
party2 = st.text_input("Party 2 ka naam (e.g. Shyam Sharma)")
amount = st.text_input("Rakam (e.g. 50000)")
city = st.text_input("Sheher (e.g. Mumbai)")
date = st.date_input("Date")

draft_type = st.selectbox("Kaunsa draft chahiye?", ["Rent Agreement", "Loan Agreement", "Notice"])

if st.button("Draft Banao"):
    if party1 and party2:
        st.success("Draft taiyaar hai! Neeche se copy kar lijiye")
        draft = f"""
{ draft_type.upper() }

Date: {date}
Place: {city}

Ye agreement {party1} (Party 1) aur {party2} (Party 2) ke beech me hua hai.

1. Party 1 ne Party 2 ko Rs. {amount} ke liye ye agreement kiya hai.
2. Dono parties is agreement ki sharton ko maanne ke liye sehmat hain.
3. Kisi bhi vivad ki sthiti me, {city} ke nyayalaya ka adhikar kshetra hoga.

Hastakshar:
Party 1: {party1}
Party 2: {party2}
"""
        st.text_area("Aapka Draft", draft, height=350)
    else:
        st.warning("Pehle dono parties ke naam bharo")
