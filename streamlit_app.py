import os
from datetime import date

import streamlit as st
from fpdf import FPDF
from fpdf.enums import XPos, YPos
from pypdf import PdfReader

# --------------------------------------------------------------------------
# Page setup
# --------------------------------------------------------------------------
st.set_page_config(page_title="Legal Draft Generator - PRO", page_icon="⚖️", layout="wide")
st.title("⚖️ Legal Draft Generator - PRO")
st.caption("Upload a reference draft, enter the client details, and get an editable draft and a downloadable PDF.")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_REGULAR = os.path.join(BASE_DIR, "fonts", "DraftFont-Regular.ttf")
FONT_BOLD = os.path.join(BASE_DIR, "fonts", "DraftFont-Bold.ttf")
NOTES_MARKER = "===DRAFTING NOTES==="

DOC_TYPES = [
    "Rent / Leave & Licence Agreement",
    "Sale Deed",
    "Partnership Deed",
    "Loan Agreement",
    "Employment Agreement",
    "NDA - Non Disclosure Agreement",
    "Service Agreement",
    "Will",
    "Power of Attorney",
    "Affidavit",
    "Legal Notice",
    "Other (describe in extra instructions)",
]

PROVIDERS = {
    "Claude (Anthropic)": {
        "models": ["claude-sonnet-5-5", "claude-opus-5-5", "claude-haiku-5-5"],
        "env": "ANTHROPIC_API_KEY",
    },
    "Gemini (Google)": {
        "models": ["gemini-3.5-flash"],  # check AI Studio for the latest model names
        "env": "GEMINI_API_KEY",
    },
}

SYSTEM_PROMPT = """You are a careful drafting assistant for an Indian advocate.
You prepare first drafts of legal documents under Indian law.

Rules:
1. Use ONLY the facts supplied by the user. Never invent names, addresses, amounts, dates, property
   details, ID numbers or registration numbers. Where a needed fact is missing, write a blank like [__________].
2. If a REFERENCE DRAFT is supplied, treat it as a guide to structure, clause order, tone and style only.
   Do NOT copy any party names, amounts, addresses or facts from it into the new draft.
3. Use the correct Indian legal framework for the document type (for example Transfer of Property Act 1882,
   Registration Act 1908, Indian Stamp Act 1899 / the applicable State stamp law, Indian Contract Act 1872,
   Indian Partnership Act 1932, Indian Succession Act 1925), but only cite provisions you are confident about.
4. Output PLAIN TEXT only. No markdown symbols such as ** or #.
   - Title in CAPITAL LETTERS on the first line.
   - Recitals starting with WHEREAS where appropriate.
   - Numbered clauses (1., 2., 3.) with sub-clauses (a), (b), (c). Clause headings in CAPITAL LETTERS.
   - End with an execution clause, signature blocks for the parties and two witness blocks.
5. After the draft, output a line containing exactly ===DRAFTING NOTES=== and then short bullet points
   (starting with "- ") for the advocate: missing information, stamp duty / registration points,
   and anything that needs verification before signing.
"""


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def get_api_key(typed_key: str, env_name: str) -> str:
    if typed_key:
        return typed_key
    try:
        if env_name in st.secrets:
            return st.secrets[env_name]
    except Exception:
        pass
    return os.environ.get(env_name, "")


def extract_reference(files, max_pages: int, max_chars: int = 25000):
    """Read text from one or more uploaded PDFs. Returns (text, messages)."""
    text, msgs = "", []
    for f in files:
        try:
            reader = PdfReader(f)
            total = len(reader.pages)
            got = ""
            for i, page in enumerate(reader.pages):
                if i >= max_pages:
                    break
                got += (page.extract_text() or "") + "\n"
            if not got.strip():
                msgs.append(("warning", f"{f.name}: no text found. It looks like a scanned PDF, so it needs OCR first."))
            else:
                msgs.append(("success", f"{f.name}: read {min(total, max_pages)} of {total} pages."))
                text += f"\n--- {f.name} ---\n{got}"
        except Exception as e:
            msgs.append(("error", f"{f.name}: could not read PDF ({e})"))
    return text[:max_chars], msgs


def build_user_prompt(d: dict, ref_text: str) -> str:
    p = f"""Prepare a {d['doc_type']}.

Language/style: {d['language']}
Place of execution: {d['place'] or '[__________]'}
Date of execution: {d['exec_date']}

FIRST PARTY
Name: {d['p1']}
Father's/Husband's name & age: {d['p1_rel'] or '[__________]'}
Address: {d['p1_addr'] or '[__________]'}
Aadhaar/PAN: {d['p1_id'] or '[__________]'}

SECOND PARTY
Name: {d['p2']}
Father's/Husband's name & age: {d['p2_rel'] or '[__________]'}
Address: {d['p2_addr'] or '[__________]'}
Aadhaar/PAN: {d['p2_id'] or '[__________]'}

Subject matter / property details: {d['subject'] or '[__________]'}
Amount / consideration / rent: {d['amount'] or '[__________]'}
Security deposit / advance: {d['deposit'] or '[__________]'}
Duration: {d['duration'] or '[__________]'}
Start date: {d['start_date']}
Governing law / court jurisdiction: {d['jurisdiction'] or '[__________]'}

Special conditions and extra instructions:
{d['extra'] or 'None'}
"""
    if ref_text:
        p += f"\nREFERENCE DRAFT (use for structure and style only, do not copy facts):\n\"\"\"\n{ref_text}\n\"\"\"\n"
    return p


def generate_with_ai(provider: str, api_key: str, model: str, prompt: str):
    if provider.startswith("Gemini"):
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                max_output_tokens=16000,  # Gemini counts its "thinking" tokens in this limit
            ),
        )
        out = (resp.text or "").strip()
    else:
        import anthropic

        client = anthropic.Anthropic(api_key=api_key)
        resp = client.messages.create(
            model=model,
            max_tokens=8000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )
        out = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
    if NOTES_MARKER in out:
        draft, notes = out.split(NOTES_MARKER, 1)
        return draft.strip(), notes.strip()
    return out, ""


def template_draft(d: dict, ref_text: str) -> str:
    """Offline fallback when no API key is available. Basic fixed template."""
    return f"""{d['doc_type'].upper()}

This Agreement is made at {d['place'] or '__________'} on {d['exec_date']}

BETWEEN

{d['p1']}, {d['p1_rel']}, residing at {d['p1_addr'] or '__________'}, Aadhaar/PAN: {d['p1_id'] or '__________'}
(hereinafter called the "FIRST PARTY", which expression shall include his/her heirs, executors, administrators and assigns)

AND

{d['p2']}, {d['p2_rel']}, residing at {d['p2_addr'] or '__________'}, Aadhaar/PAN: {d['p2_id'] or '__________'}
(hereinafter called the "SECOND PARTY", which expression shall include his/her heirs, executors, administrators and assigns)

WHEREAS the parties have agreed to the following terms:

1. SUBJECT MATTER
{d['subject'] or '__________'}

2. CONSIDERATION / AMOUNT
{d['amount'] or '__________'}
Security deposit / advance: {d['deposit'] or '__________'}

3. DURATION
This Agreement shall be valid for {d['duration'] or '__________'} commencing from {d['start_date']}.

4. SPECIAL TERMS AND CONDITIONS
{d['extra'] or 'None'}

5. GENERAL CLAUSES
(a) Both parties shall abide by the laws of India.
(b) Any dispute shall be subject to the jurisdiction of {d['jurisdiction'] or 'the competent courts at __________'}.
(c) This Agreement may be amended only in writing with the mutual consent of both parties.

IN WITNESS WHEREOF, the parties have signed this Agreement on the date first written above.

FIRST PARTY: ____________________
({d['p1']})

SECOND PARTY: ____________________
({d['p2']})

WITNESSES:
1. Name: ____________________  Signature: ____________________
2. Name: ____________________  Signature: ____________________
"""


# --------------------------------------------------------------------------
# PDF
# --------------------------------------------------------------------------
def _latin1(t: str) -> str:
    repl = {"₹": "Rs.", "–": "-", "—": "-", "“": '"', "”": '"', "‘": "'", "’": "'", "•": "-", "\u00a0": " "}
    for k, v in repl.items():
        t = t.replace(k, v)
    return t.encode("latin-1", "replace").decode("latin-1")


def create_pdf(text: str) -> bytes:
    unicode_font = os.path.exists(FONT_REGULAR)
    pdf = FPDF(format="A4")
    pdf.set_margins(left=22, top=20, right=22)
    pdf.set_auto_page_break(auto=True, margin=18)

    if unicode_font:
        pdf.add_font("Draft", "", FONT_REGULAR)
        has_bold = os.path.exists(FONT_BOLD)
        if has_bold:
            pdf.add_font("Draft", "B", FONT_BOLD)
        try:
            pdf.set_text_shaping(True)  # needed for Hindi conjuncts (requires uharfbuzz)
        except Exception:
            pass
        family, bold_style = "Draft", ("B" if has_bold else "")
        clean = lambda s: s
    else:
        family, bold_style = "Helvetica", "B"
        clean = _latin1

    pdf.add_page()
    lines = text.replace("\r", "").split("\n")
    first_text_line = True

    for raw in lines:
        line = clean(raw).rstrip()
        stripped = line.strip()
        if not stripped:
            pdf.ln(3)
            continue

        letters = [c for c in stripped if c.isalpha()]
        is_caps = bool(letters) and stripped.upper() == stripped and len(stripped) < 90
        starts_number = stripped[:1].isdigit()

        if first_text_line and is_caps:
            pdf.set_font(family, bold_style, 14)
            pdf.multi_cell(0, 8, stripped, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.ln(2)
        elif is_caps and starts_number:
            pdf.set_font(family, bold_style, 11)
            pdf.multi_cell(0, 6.5, stripped, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        elif is_caps and len(stripped) < 40:
            pdf.set_font(family, bold_style, 11)
            pdf.multi_cell(0, 6.5, stripped, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        else:
            pdf.set_font(family, "", 11)
            align = "L" if "____" in stripped or len(stripped) < 60 else "J"
            pdf.multi_cell(0, 6.5, stripped, align=align, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        first_text_line = False

    return bytes(pdf.output())


# --------------------------------------------------------------------------
# Sidebar
# --------------------------------------------------------------------------
with st.sidebar:
    st.header("📄 Reference draft (optional)")
    ref_files = st.file_uploader(
        "Upload old draft / format (PDF)", type=["pdf"], accept_multiple_files=True
    )
    max_pages = st.slider("Pages to read per PDF", 1, 30, 10)
    ref_text = ""
    if ref_files:
        ref_text, msgs = extract_reference(ref_files, max_pages)
        for kind, m in msgs:
            getattr(st, kind)(m)
        if ref_text:
            with st.expander("Reference preview"):
                st.text(ref_text[:1500])

    st.header("⚙️ Settings")
    doc_type = st.selectbox("Document type", DOC_TYPES)
    language = st.selectbox("Language", ["English", "Hindi (Devanagari)", "Hinglish (Hindi in Roman script)"])
    st.header("🤖 AI drafting")
    provider = st.selectbox("AI provider", list(PROVIDERS.keys()))
    env_name = PROVIDERS[provider]["env"]
    typed_key = st.text_input(f"{provider} API key", type="password", help=f"Or set {env_name} as a secret / environment variable.")
    model = st.selectbox("Model", PROVIDERS[provider]["models"])
    api_key = get_api_key(typed_key, env_name)
    if api_key:
        st.success("AI drafting is on")
    else:
        st.info("No API key: a basic fixed template will be used.")

# --------------------------------------------------------------------------
# Form
# --------------------------------------------------------------------------
st.header("📝 Party details")
c1, c2 = st.columns(2)
with c1:
    st.subheader("First party")
    p1 = st.text_input("Name", key="p1")
    p1_rel = st.text_input("Father's / Husband's name and age", key="p1_rel")
    p1_addr = st.text_area("Address", key="p1_addr", height=90)
    p1_id = st.text_input("Aadhaar / PAN", key="p1_id")
with c2:
    st.subheader("Second party")
    p2 = st.text_input("Name", key="p2")
    p2_rel = st.text_input("Father's / Husband's name and age", key="p2_rel")
    p2_addr = st.text_area("Address", key="p2_addr", height=90)
    p2_id = st.text_input("Aadhaar / PAN", key="p2_id")

st.header("📋 Agreement details")
subject = st.text_area("Property / subject matter", placeholder="e.g. Flat No. 101, ABC Society, Andheri West, Mumbai, 500 sq ft carpet area")
a1, a2, a3 = st.columns(3)
with a1:
    amount = st.text_input("Amount / rent / consideration", placeholder="e.g. Rs. 25,000 per month")
    deposit = st.text_input("Security deposit / advance", placeholder="e.g. Rs. 1,50,000")
with a2:
    duration = st.text_input("Duration", placeholder="e.g. 11 months")
    start_date = st.date_input("Start date", value=date.today())
with a3:
    place = st.text_input("Place of execution", placeholder="e.g. Mumbai")
    exec_date = st.date_input("Date of execution", value=date.today())
jurisdiction = st.text_input("Governing law / court jurisdiction", placeholder="e.g. Courts at Mumbai, Maharashtra")
extra = st.text_area("Special conditions / extra instructions", placeholder="e.g. 1 month notice, no pets, lock-in period of 6 months")

# --------------------------------------------------------------------------
# Generate
# --------------------------------------------------------------------------
if st.button("✨ Generate draft", type="primary", use_container_width=True):
    if not p1.strip() or not p2.strip():
        st.warning("Please enter the names of both parties.")
    else:
        data = {
            "doc_type": doc_type, "language": language, "place": place,
            "exec_date": exec_date.strftime("%d %B %Y"), "start_date": start_date.strftime("%d %B %Y"),
            "p1": p1, "p1_rel": p1_rel, "p1_addr": p1_addr, "p1_id": p1_id,
            "p2": p2, "p2_rel": p2_rel, "p2_addr": p2_addr, "p2_id": p2_id,
            "subject": subject, "amount": amount, "deposit": deposit, "duration": duration,
            "jurisdiction": jurisdiction, "extra": extra,
        }
        notes = ""
        try:
            if api_key:
                with st.spinner("Drafting..."):
                    draft, notes = generate_with_ai(provider, api_key, model, build_user_prompt(data, ref_text))
            else:
                draft = template_draft(data, ref_text)
            st.session_state["draft_editor"] = draft
            st.session_state["notes"] = notes
            st.session_state["file_stub"] = f"{doc_type.split('/')[0].strip().lower().replace(' ', '_')}_{p1.split()[0].lower()}_{p2.split()[0].lower()}"
        except Exception as e:
            st.error(f"Could not generate the draft: {e}")

# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------
if st.session_state.get("draft_editor"):
    st.header("📄 Draft")
    st.caption("You can edit the text below. The PDF is built from whatever is in this box.")
    st.text_area("Draft", key="draft_editor", height=550, label_visibility="collapsed")

    if st.session_state.get("notes"):
        with st.expander("🧾 Drafting notes for the advocate", expanded=True):
            st.markdown(st.session_state["notes"])

    stub = st.session_state.get("file_stub", "draft")
    d1, d2 = st.columns(2)
    with d1:
        st.download_button("📥 Download TXT", st.session_state["draft_editor"], file_name=f"{stub}.txt", use_container_width=True)
    with d2:
        try:
            st.download_button(
                "📄 Download PDF", data=create_pdf(st.session_state["draft_editor"]),
                file_name=f"{stub}.pdf", mime="application/pdf", use_container_width=True,
            )
        except Exception as e:
            st.error(f"PDF error: {e}")

    if language.startswith("Hindi") and not os.path.exists(FONT_REGULAR):
        st.warning("For Hindi text in the PDF, add a Unicode font at fonts/DraftFont-Regular.ttf (see README).")
    st.caption("This is an AI-assisted first draft. Please review it and verify the stamp duty, registration and facts before signing.")
