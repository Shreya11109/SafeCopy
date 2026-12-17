"""Shared SafeCopy dark privacy-focused Streamlit theme."""
import streamlit as st


def apply_theme():
    st.markdown("""<style>
    :root{color-scheme:dark;--bg:#101412;--surface:#171d19;--surface-2:#1d2520;--border:#2b3730;--text:#edf4ef;--muted:#9eada3;--green:#5be39c;--green-dark:#163c2a;--danger:#ff827c;--warning:#f3c975}
    .stApp{background:var(--bg);color:var(--text)}
    [data-testid="stHeader"]{background:rgba(16,20,18,.94)}
    .block-container{max-width:1280px;padding:2.1rem 2.5rem 4rem}
    h1,h2,h3,h4,p,li,label{color:var(--text)}
    h1,h2,h3{letter-spacing:-.025em}
    h1{font-size:2.15rem!important;font-weight:700!important;margin-bottom:.35rem!important}
    h2{font-size:1.4rem!important;font-weight:650!important}
    h3{font-size:1.05rem!important;font-weight:650!important}
    [data-testid="stCaptionContainer"],.stCaption{color:var(--muted)!important}
    [data-testid="stSidebar"]{background:#121815;border-right:1px solid var(--border)}
    [data-testid="stSidebar"] > div:first-child{padding-top:1.5rem}
    [data-testid="stSidebar"] [data-testid="stRadio"] label{padding:.62rem .8rem;border-radius:10px;margin:.12rem 0;color:#c7d2ca!important}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){background:#203329;color:#77efad!important;border:1px solid #355842}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover{background:#1a241e}
    [data-testid="stVerticalBlockBorderWrapper"]{background:var(--surface);border:1px solid var(--border)!important;border-radius:16px;padding:1.1rem 1.2rem}
    [data-testid="stMetric"]{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:1rem 1.1rem}
    [data-testid="stMetricLabel"]{color:var(--muted)!important}
    [data-testid="stMetricValue"]{color:var(--text)!important}
    input,textarea,[data-baseweb="select"]>div{background:#151b17!important;color:var(--text)!important;border-color:#354139!important;border-radius:10px!important}
    [data-baseweb="select"] span{color:var(--text)!important}
    [data-testid="stFileUploader"] section{background:#141b16!important;border:1px dashed #496052!important;border-radius:14px!important}
    [data-testid="stFileUploader"] *{color:#dce8df!important}
    .stButton>button,.stDownloadButton>button{border-radius:10px;border:1px solid #3b4b40;background:#202923;color:var(--text);font-weight:600;min-height:2.55rem}
    .stButton>button:hover,.stDownloadButton>button:hover{border-color:var(--green);color:var(--green);background:#1b2a20}
    .stButton>button[kind="primary"]{background:var(--green)!important;color:#0d1911!important;border:0!important;font-weight:750!important}
    .stButton>button[kind="primary"]:hover{background:#7aefaf!important}
    [data-testid="stFormSubmitButton"] button[kind="primary"]{background:var(--green)!important;color:#0d1911!important;border:0!important;font-weight:750!important}
    [data-testid="stAlert"]{border-radius:12px;border:1px solid var(--border)}
    [data-testid="stProgress"] div[role="progressbar"]>div{background:var(--green)}
    [data-testid="stImage"] img{border-radius:12px;border:1px solid var(--border)}
    hr{border-color:var(--border)}
    .sc-brand{font-size:1.45rem;font-weight:800;letter-spacing:-.04em;color:#f2fff6;padding:.35rem 0 .25rem}
    .sc-brand span{color:var(--green)}
    .sc-tagline{font-size:.82rem;color:var(--muted);margin-bottom:1.3rem}
    .sc-eyebrow{color:#76e7a4;font-size:.73rem;font-weight:750;letter-spacing:.13em;text-transform:uppercase;margin-bottom:.45rem}
    .sc-subtitle{color:var(--muted);font-size:1rem;margin:.2rem 0 1.45rem}
    .sc-card{background:var(--surface);border:1px solid var(--border);border-radius:16px;padding:1.1rem 1.2rem;height:100%}
    .sc-status{color:var(--green);font-size:.8rem;font-weight:700}
    .st-key-safecopy-login-card{max-width:480px;margin:5vh auto!important;padding:1.45rem!important;width:100%}
    .st-key-safecopy-login-card [data-testid="stForm"]{max-width:100%;margin:0 auto}
    @media(max-width:760px){.st-key-safecopy-login-card{max-width:100%;margin:1rem auto!important;padding:1rem!important}}
    @media(max-width:760px){.block-container{padding:1.35rem 1rem 3rem}h1{font-size:1.7rem!important}}
    </style>""", unsafe_allow_html=True)


def brand_sidebar():
    st.sidebar.markdown("<div class='sc-brand'>🔒 Safe<span>Copy</span></div><div class='sc-tagline'>Private document workspace</div><div class='sc-eyebrow'>Workspace</div>", unsafe_allow_html=True)


def page_heading(section, title, description):
    st.markdown(f"<div class='sc-eyebrow'>{section}</div><h1>{title}</h1><div class='sc-subtitle'>{description}</div>", unsafe_allow_html=True)
