import streamlit as st

NAVY = "#14253B"
SLATE = "#49698B"
TEAL = "#087F76"
RED = "#C64F55"
AMBER = "#C18C39"
BACKGROUND = "#F3F6FA"

def apply_theme():
    st.html("""
<style>
.stApp {background:#F3F6FA;color:#18283D;}
.block-container {padding:1.4rem 2rem 2rem;max-width:1700px;}
h1 {font-size:2rem!important;font-weight:750!important;letter-spacing:-1.15px;}
h2,h3 {letter-spacing:-.4px;color:#18283D;}
[data-testid="stSidebar"] {background:#14253B;}
@media (min-width:1100px) {
  [data-testid="stSidebar"][aria-expanded="true"] {
    width:260px!important;min-width:260px!important;max-width:260px!important;
  }
}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top:0;}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {padding:1rem .85rem;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:.45rem;}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] label,
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3 {color:#C4D1E2!important;}
[data-testid="stSidebar"] .st-key-zip_navigation [data-testid="stVerticalBlock"] {gap:2px!important;}
[data-testid="stSidebar"] .st-key-zip_navigation .stButton button {
  width:100%;display:flex!important;justify-content:flex-start!important;align-items:center!important;
  text-align:left!important;min-height:35px!important;padding:6px 9px!important;
  gap:10px!important;border:1px solid transparent!important;border-left:3px solid transparent!important;
  border-radius:7px!important;background:transparent!important;color:#C4D1E2!important;
  font-size:13px!important;font-weight:500!important;box-shadow:none!important;
}
[data-testid="stSidebar"] .st-key-zip_navigation .stButton button > div {
  justify-content:flex-start!important;align-items:center!important;text-align:left!important;
}
[data-testid="stSidebar"] .st-key-zip_navigation .stButton button [data-testid="stMarkdownContainer"] {
  flex:1;text-align:left!important;
}
[data-testid="stSidebar"] .st-key-zip_navigation .stButton button p {
  color:inherit!important;text-align:left!important;margin:0!important;font-size:13px!important;
}
[data-testid="stSidebar"] .st-key-zip_navigation .stButton button span[data-testid="stIconMaterial"] {
  color:#93A9C3;font-size:19px!important;
}
[data-testid="stSidebar"] .st-key-zip_navigation .stButton button:hover {
  background:#20394F!important;color:white!important;
}
[data-testid="stSidebar"] .st-key-zip_navigation .stButton button[kind="primary"],
[data-testid="stSidebar"] .st-key-zip_navigation .stButton button[data-testid="stBaseButton-primary"] {
  background:#24485D!important;color:#fff!important;border-left-color:#39D0BD!important;
  font-weight:700!important;
}
[data-testid="stSidebar"] .st-key-zip_navigation .stButton button[kind="primary"] span[data-testid="stIconMaterial"],
[data-testid="stSidebar"] .st-key-zip_navigation .stButton button[data-testid="stBaseButton-primary"] span[data-testid="stIconMaterial"] {color:#6EE7D8;}
[data-testid="stSidebar"] .st-key-zip_navigation .stButton button:focus-visible {outline:2px solid #6EE7D8!important;outline-offset:1px;}
.zip-brand {display:flex;gap:10px;align-items:center;padding:5px 3px 15px;border-bottom:1px solid #34475E;margin-bottom:2px;}
.zip-logo {background:#0D9488;color:white;font-size:26px;font-weight:800;border-radius:11px;width:42px;height:42px;display:grid;place-items:center;flex:none;}
.zip-brand strong {display:block;font-size:23px;letter-spacing:-1px;color:white;}
.zip-brand small {display:block;font-size:9px;color:#9CB2C9;letter-spacing:.65px;}
.zip-nav-label {font-size:10px;color:#9AB0C6;letter-spacing:1px;font-weight:700;padding:12px 10px 4px;}
.zip-sidebar-status {border-top:1px solid #34475E;padding:14px 7px 4px;margin-top:14px;color:#A7B8CB;line-height:1.6;font-size:11px;}
.zip-sidebar-status b {display:block;color:#5EEAD4;font-size:11px;margin-bottom:5px;}
.zip-topbar {background:white;border:1px solid #DEE6EE;border-radius:9px;padding:13px 17px;margin-bottom:6px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;font-size:12px;color:#66788C;}
.zip-verified {color:#087F76;font-weight:650;}
.zip-footer {padding:12px 0;border-top:1px solid #DEE6EE;font-size:11px;color:#8191A2;margin-top:20px;}
[data-testid="stMetric"] {background:white;border:1px solid #DEE6EE;border-radius:12px;padding:14px;box-shadow:0 2px 5px #213C5408;}
[data-testid="stMetricValue"] {font-size:clamp(1.15rem,1.9vw,1.65rem);font-weight:750;}
[data-testid="stMetricLabel"] {font-size:.8rem;color:#66788C;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:12px;background:white;}
[data-testid="stExpander"] {background:white;border-radius:9px;}
div.stButton > button[kind="primary"] {background:#087F76;color:white;border:none;border-radius:8px;font-weight:650;}
.zip-kpi {background:#fff;border:1px solid #DEE6EE;border-radius:12px;padding:14px 13px;min-height:107px;box-shadow:0 2px 5px #213C5408;}
.zip-kpi-label {color:#617488;font-size:12px;font-weight:650;line-height:1.3;}
.zip-kpi-value {font-size:clamp(1.1rem,1.65vw,1.65rem);font-weight:750;letter-spacing:-.7px;margin:8px 0 4px;overflow-wrap:anywhere;}
.zip-kpi-note {color:#748496;font-size:10.5px;line-height:1.35;}
.hero {background:#142B40;border-radius:16px;padding:35px 36px;color:white;text-align:left;}
.hero h1 {font-size:clamp(2rem,3.6vw,3.3rem)!important;line-height:1.07;color:white!important;margin:12px 0 16px;letter-spacing:-1.9px;}
.hero p {color:#C8D9E6;max-width:830px;font-size:1rem;line-height:1.6;}
.eyebrow {font-size:.72rem;font-weight:700;letter-spacing:1.5px;color:#6DD6C8;}
.zip-flow {display:flex;align-items:center;gap:10px;flex-wrap:wrap;}
.zip-flow-cell {flex:1;min-width:145px;background:#F4F7FA;border:1px solid #DEE6EE;border-radius:8px;padding:15px;}
.zip-flow-cell strong {display:block;font-size:24px;letter-spacing:-.6px;color:#18283D;}
.zip-flow-cell small {display:block;color:#66788C;font-size:11px;line-height:1.45;}
.zip-flow-arrow {font-size:22px;color:#8191A2;}
.zip-insight {padding:12px 14px;border-left:3px solid #087F76;background:#E5F3F0;color:#1D544E;border-radius:7px;font-size:13px;line-height:1.5;margin-bottom:4px;}
.zip-insight.red {background:#FCE8E7;border-color:#C64F55;color:#83363C;}
.zip-insight.amber {background:#FFF3DD;border-color:#C18C39;color:#7D591C;}
.zip-insight strong {display:block;margin-bottom:4px;}
.zip-store {border-bottom:1px solid #E4E9EF;padding:10px 0;}
.zip-store:last-child {border:0;}
.zip-store-head {display:flex;justify-content:space-between;gap:8px;align-items:center;font-size:14px;}
.zip-store-meta {display:flex;justify-content:space-between;gap:8px;color:#66788C;font-size:12px;margin:6px 0;}
.zip-badge {background:#E5F3F0;color:#087F76;padding:3px 7px;border-radius:15px;font-size:10px;}
.zip-badge.grey {background:#ECF0F5;color:#66788C;}
.zip-track {height:6px;border-radius:5px;background:#E6EDF2;overflow:hidden;}
.zip-fill {height:6px;border-radius:5px;}
.zip-action {display:flex;justify-content:space-between;gap:12px;align-items:center;padding:13px 0;border-bottom:1px solid #E4E9EF;}
.zip-action small {display:block;color:#66788C;font-size:12px;}
.zip-action label {padding:7px 9px;border-radius:7px;font-size:11px;font-weight:650;background:#E5F3F0;color:#087F76;}
.zip-action label.amber {background:#FFF3DD;color:#936626;}
.zip-action label.red {background:#FCE8E7;color:#B3444C;}
[data-testid="stTabs"] [role="tablist"] {gap:10px;}

/* Executive brief: compact and intentionally different from the welcome hero. */
.exec-head {padding:20px 22px;border:1px solid #D5E3E8;border-left:5px solid #087F76;
  border-radius:12px;background:#fff;display:flex;justify-content:space-between;gap:16px;align-items:center;}
.exec-head h2 {font-size:clamp(1.28rem,2vw,1.85rem)!important;line-height:1.2;margin:4px 0 7px!important;}
.exec-head .exec-sub {color:#526779;font-size:13px;line-height:1.5;max-width:870px;}
.exec-status {white-space:nowrap;background:#FFF2D9;color:#825614;border:1px solid #F3D9AB;border-radius:8px;padding:8px 12px;font-size:12px;font-weight:700;}
.exec-eyebrow {color:#087F76;font-size:10px;font-weight:750;letter-spacing:1px;text-transform:uppercase;}
.exec-panel {background:#fff;border:1px solid #DEE6EE;border-radius:12px;padding:15px 17px;height:100%;}
.exec-panel h3 {font-size:1.06rem!important;letter-spacing:-.3px;margin:0 0 3px!important;}
.exec-panel p {font-size:12px;line-height:1.5;margin:6px 0 0;color:#526779;}
.exec-panel .exec-note {font-size:11px;color:#66788C;}
.exec-claim {display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:9px;}
.exec-label {font-size:11px;font-weight:700;border-radius:6px;padding:4px 8px;white-space:nowrap;}
.exec-label.supported {color:#AD3D44;background:#FCE8E7;}
.exec-label.partial {color:#895B22;background:#FFF2D9;}
.exec-kpi {font-size:clamp(1.25rem,2vw,1.75rem);font-weight:750;letter-spacing:-.5px;}
.exec-row {display:grid;grid-template-columns:minmax(76px,.75fr) minmax(106px,1fr) minmax(118px,1.25fr);gap:9px;align-items:center;padding:9px 0;border-bottom:1px solid #E7EDF2;}
.exec-row:last-child {border-bottom:0;}
.exec-city {font-weight:700;font-size:12px;color:#18283D;}
.exec-row .exec-mval {font-size:12px;font-weight:700;text-align:right;}
.exec-meter {height:5px;margin-top:4px;background:#EBEEF2;border-radius:4px;overflow:hidden;display:flex;justify-content:flex-end;}
.exec-meter span {display:block;height:5px;border-radius:4px;}
.exec-action {font-size:11px;line-height:1.3;color:#38516B;font-weight:600;}
.exec-plan {display:grid;grid-template-columns:28px 1fr;gap:8px;align-items:start;padding:8px 0;border-bottom:1px solid #E7EDF2;}
.exec-plan:last-child {border-bottom:0;}
.exec-week {background:#E5F3F0;color:#087F76;font-size:11px;font-weight:750;border-radius:6px;width:27px;height:27px;display:grid;place-items:center;}
.exec-plan strong {display:block;font-size:12px;}
.exec-plan small {display:block;font-size:11px;color:#66788C;line-height:1.4;margin-top:3px;}
.exec-gate {border-radius:10px;background:#E5F3F0;border:1px solid #C7E5DF;padding:14px 17px;color:#1A554F;font-size:12px;line-height:1.6;}
.exec-gate b {font-size:13px;}
@media(max-width:700px) {.exec-head {align-items:flex-start;flex-direction:column;}.exec-row {grid-template-columns:1fr 1fr;}.exec-row .exec-action {grid-column:1/-1;}.exec-status{white-space:normal;}}
</style>
""")
