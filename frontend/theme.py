"""Shared SafeCopy dark privacy-focused Streamlit theme."""
import streamlit as st


def apply_theme():
    st.markdown("""<style>
    :root{color-scheme:dark;--bg:#0d100f;--surface:#141917;--surface-2:#19211d;--border:#29332e;--text:#edf4ef;--muted:#9aa79f;--green:#52d992;--green-dark:#163c2a;--danger:#ff827c;--warning:#f3c975}
    .stApp{background:var(--bg);color:var(--text)}
    [data-testid="stHeader"]{background:rgba(13,16,15,.96)}
    .block-container{max-width:1480px;padding:1.45rem 2.25rem 3.5rem}
    h1,h2,h3,h4,p,li,label{color:var(--text)}
    h1,h2,h3{letter-spacing:-.025em}
    h1{font-size:1.85rem!important;font-weight:700!important;margin-bottom:.25rem!important}
    h2{font-size:1.3rem!important;font-weight:650!important}
    h3{font-size:1.05rem!important;font-weight:650!important}
    [data-testid="stCaptionContainer"],.stCaption{color:var(--muted)!important}
    [data-testid="stSidebar"]{background:#111614;border-right:1px solid var(--border);min-width:220px!important;max-width:245px!important}
    [data-testid="stSidebar"] > div:first-child{padding-top:1rem}
    [data-testid="stSidebar"] [data-testid="stRadio"] label{padding:.48rem .65rem;border-radius:7px;margin:.08rem 0;color:#b9c5bd!important;font-size:.91rem}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){background:#1a2820;color:#70e2a2!important;border-left:2px solid var(--green);border-radius:2px 7px 7px 2px}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover{background:#19211d}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:nth-of-type(5){border-top:1px solid var(--border);border-radius:0;padding-top:.85rem;margin-top:.6rem}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:nth-of-type(5)::before{content:"SHARING & INSIGHTS";display:block;color:#718077;font-size:.59rem;font-weight:750;letter-spacing:.14em;margin:0 0 .45rem .05rem}
    .sc-nav-group-label{font-size:.63rem;font-weight:750;letter-spacing:.15em;color:#718077;margin:.65rem 0 .2rem;padding-left:.35rem}
    [data-testid="stSidebar"] [data-testid="stRadio"]{margin-bottom:.1rem}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:focus-within{outline:2px solid #52d992;outline-offset:1px}
    .sc-account-label{border-top:1px solid var(--border);padding-top:.9rem;margin:.9rem 0 .45rem;color:#718077;font-size:.63rem;font-weight:750;letter-spacing:.15em}
    .sc-account-state{font-size:.72rem;color:var(--muted);margin-bottom:.4rem}
    .sc-account-state span{color:var(--green);margin-right:.25rem}
    [data-testid="stVerticalBlockBorderWrapper"]{background:var(--surface);border:1px solid var(--border)!important;border-radius:10px;padding:.8rem .9rem}
    [data-testid="stMetric"]{background:#151b18;border:1px solid var(--border);border-radius:8px;padding:.72rem .8rem}
    [data-testid="stMetricLabel"]{color:var(--muted)!important}
    [data-testid="stMetricValue"]{color:var(--text)!important}
    input,textarea,[data-baseweb="select"]>div{background:#151b17!important;color:var(--text)!important;border-color:#354139!important;border-radius:10px!important}
    [data-baseweb="select"] span{color:var(--text)!important}
    [data-testid="stFileUploader"] section{background:#141b16!important;border:1px dashed #496052!important;border-radius:14px!important}
    [data-testid="stFileUploader"] *{color:#dce8df!important}
    .stButton>button,.stDownloadButton>button{border-radius:7px;border:1px solid #36423b;background:#19201c;color:var(--text);font-weight:600;min-height:2.4rem;transition:background .15s ease,border-color .15s ease,color .15s ease}
    .stButton>button:hover,.stDownloadButton>button:hover{border-color:var(--green);color:var(--green);background:#1b2a20}
    .stButton>button[kind="primary"]{background:var(--green)!important;color:#0d1911!important;border:0!important;font-weight:750!important}
    .stButton>button[kind="primary"]:hover{background:#7aefaf!important}
    [data-testid="stFormSubmitButton"] button[kind="primary"]{background:var(--green)!important;color:#0d1911!important;border:0!important;font-weight:750!important}
    [data-testid="stAlert"]{border-radius:12px;border:1px solid var(--border)}
    [data-testid="stProgress"] div[role="progressbar"]>div{background:var(--green)}
    [data-testid="stImage"] img{border-radius:7px;border:1px solid var(--border)}
    hr{border-color:var(--border)}
    .sc-brand{font-size:1.32rem;font-weight:800;letter-spacing:-.04em;color:#f2fff6;padding:.2rem 0 .2rem}
    .sc-brand span{color:var(--green)}
    .sc-tagline{font-size:.76rem;color:var(--muted);margin-bottom:1.05rem}
    .sc-eyebrow{color:#74dba0;font-size:.68rem;font-weight:750;letter-spacing:.14em;text-transform:uppercase;margin-bottom:.4rem}
    .sc-subtitle{color:var(--muted);font-size:.92rem;margin:.2rem 0 1rem}
    .sc-page-header{display:flex;align-items:flex-start;justify-content:space-between;gap:1rem;border-bottom:1px solid var(--border);padding-bottom:.35rem;margin-bottom:1rem}
    .sc-page-context{white-space:nowrap;color:#aab7ae;font-size:.64rem;font-weight:700;letter-spacing:.11em;margin-top:.45rem}
    .sc-page-context span{color:var(--green);margin-right:.35rem}
    .sc-card{background:var(--surface);border:1px solid var(--border);border-radius:9px;padding:.9rem 1rem;height:100%}
    .sc-card{transition:border-color .16s ease,background-color .16s ease}
    .sc-card:hover{border-color:#42634e;background:#19221c}
    .sc-status{color:var(--green);font-size:.8rem;font-weight:700}
    .sc-status-muted{color:var(--muted);font-size:.8rem;font-weight:650}
    .sc-upload-hint{border:1px dashed #45614e;background:#141b16;border-radius:8px;padding:1rem 1.15rem;color:#c9d8cd;margin:.35rem 0 .7rem}
    .sc-inline-note{border-left:2px solid var(--green);padding:.45rem .7rem;background:#151e18;border-radius:0 5px 5px 0;color:#cbd9cf;font-size:.86rem}
    .sc-hero{padding:1.5rem 1.65rem 1.35rem;background:#141a17;border:1px solid #2b3831;border-left:3px solid var(--green);min-height:225px;display:flex;flex-direction:column;justify-content:center}
    .sc-hero-title{font-size:2.65rem;line-height:1.08;letter-spacing:-.055em;font-weight:740;color:#f0f7f2;margin:.2rem 0 .7rem}
    .sc-hero-text{color:#aab7ae;font-size:.98rem;max-width:560px;line-height:1.55;margin-bottom:1rem}
    .sc-hero-rail{border-top:1px solid var(--green);padding:.95rem .1rem .25rem;margin-top:.25rem}
    .sc-rail-head{font-size:1.1rem;font-weight:700;margin:.3rem 0}
    .sc-rail-copy{font-size:.83rem;color:var(--muted)}
    .sc-rail-rule{height:1px;background:var(--border);margin:1rem 0 .7rem}
    .sc-section-heading{display:flex;justify-content:space-between;align-items:baseline;gap:1rem;border-bottom:1px solid var(--border);padding:.1rem 0 .5rem;margin:1.3rem 0 .8rem;color:#76dca1;font-size:.68rem;font-weight:750;letter-spacing:.13em}
    .sc-section-heading span+span{font-size:.78rem;letter-spacing:0;text-transform:none;color:var(--muted);font-weight:500}
    .sc-empty{padding:1.4rem 1rem;border:1px dashed #35443a;background:#121815;text-align:center;margin:.4rem 0;color:var(--muted)}
    .sc-empty h3{margin:.2rem 0;color:var(--text)}
    .sc-empty p{font-size:.86rem;color:var(--muted);margin:.2rem 0}
    .sc-empty-mark{font-size:1.4rem;color:var(--green);margin-bottom:.3rem}
    .sc-upload-empty{padding:3.2rem 1.2rem;margin-top:.7rem}
    .sc-activity-empty,.sc-security-note{border-top:1px solid var(--border);padding:.8rem 0;color:var(--muted);font-size:.87rem}
    .sc-security-note{border-left:2px solid var(--green);padding:.7rem .8rem;background:#141a17}
    .sc-security-note p{font-size:.82rem;color:var(--muted);margin:.25rem 0}
    .sc-stage{background:#141a17;border-top:2px solid #334239;padding:.8rem .85rem .65rem;min-height:86px;display:flex;flex-direction:column;gap:.25rem}
    .sc-stage.is-done{border-color:var(--green)}
    .sc-stage span{font-size:.65rem;color:var(--green);letter-spacing:.12em}
    .sc-stage b{font-size:.95rem}
    .sc-stage small{font-size:.75rem;color:var(--muted)}
    .sc-stage-connector{height:2px;background:#334239;margin-top:2.6rem}
    .sc-review-note{border-left:2px solid var(--green);padding:.6rem .8rem;color:#bfccc3;background:#141a17;font-size:.85rem;margin-top:.6rem}
    [data-testid="stDataFrame"],[data-testid="stTable"]{border:1px solid var(--border);border-radius:12px;overflow:hidden}
    [data-testid="stExpander"]{border:1px solid var(--border)!important;border-radius:12px!important;background:var(--surface)}
    [data-testid="stTabs"] button[aria-selected="true"]{color:var(--green)!important;border-bottom-color:var(--green)!important}
    [data-testid="stFileUploader"] button{border-radius:9px}
    .stLinkButton a{border-radius:10px!important}
    @media(max-width:900px){[data-testid="stHorizontalBlock"]{gap:.8rem}}
    @media(max-width:640px){[data-testid="stHorizontalBlock"]{flex-wrap:wrap}[data-testid="stHorizontalBlock"]>[data-testid="column"]{min-width:100%!important}}
    .st-key-safecopy-login-card{max-width:480px;margin:5vh auto!important;padding:1.45rem!important;width:100%}
    .st-key-safecopy-login-card [data-testid="stForm"]{max-width:100%;margin:0 auto}
    @media(max-width:760px){.st-key-safecopy-login-card{max-width:100%;margin:1rem auto!important;padding:1rem!important}}
    @media(max-width:760px){.block-container{padding:1.2rem .9rem 2.5rem}h1{font-size:1.55rem!important}.sc-hero-title{font-size:2rem}.sc-section-heading{flex-wrap:wrap}.sc-page-header{flex-direction:column;gap:.2rem}.sc-page-context{margin-top:0}}
    </style>""", unsafe_allow_html=True)


def brand_sidebar():
    st.sidebar.markdown("<div class='sc-brand'>🔒 Safe<span>Copy</span></div><div class='sc-tagline'>DOCUMENT SECURITY</div><div class='sc-eyebrow'>Navigate</div>", unsafe_allow_html=True)


def page_heading(section, title, description):
    st.markdown(
        f"<div class='sc-page-header'><div><div class='sc-eyebrow'>{section}</div>"
        f"<h1>{title}</h1><div class='sc-subtitle'>{description}</div></div>"
        "<div class='sc-page-context'><span>●</span> PRIVATE SESSION</div></div>",
        unsafe_allow_html=True,
    )
