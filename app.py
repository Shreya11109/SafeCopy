import json, uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
import streamlit as st
from config.settings import APP_BASE_URL
from integrations import require_owner, generate_copy_id, create_share, show_dashboard, IntegrationUnavailable, make_share_data, confirm_uncommitted, stable_expiry, process_recipient_copy, make_recipient_draft
from frontend.upload import validate_upload, new_document_id
from frontend.preview import review_fields, map_preview_rect
from frontend.s3_storage import upload_to_s3, delete_from_s3
from frontend.preview import approve_draft, is_approved, show_exposure, draft_fingerprint
from common.constants import ALLOWED_PURPOSES
from frontend.theme import apply_theme, brand_sidebar, page_heading

st.set_page_config(page_title="SafeCopy | Private document workspace",page_icon="🔒",layout="wide")
apply_theme()
try: owner_id=require_owner()
except (IntegrationUnavailable,PermissionError) as exc:
 st.title("🔒 SafeCopy owner workspace"); st.error(f"Owner authentication unavailable: {exc}"); st.stop()
if not owner_id:
 st.stop()
brand_sidebar()
st.markdown("<div class='sc-brand'>🔒 SafeCopy</div><div class='sc-subtitle'>Private document workspace · owner authenticated</div>",unsafe_allow_html=True)
state=st.session_state
state.setdefault("docs",[]); state.setdefault("copies",[])
pages=["Home / Workspace","Upload Document","Prepare Document","Review and Approve","My Shared Documents","Owner Dashboard"]
icons={"Home / Workspace":"⌂","Upload Document":"↑","Prepare Document":"▤","Review and Approve":"✓","My Shared Documents":"▣","Owner Dashboard":"◫"}
page=st.sidebar.radio("Navigation",pages,format_func=lambda item:f"{icons[item]}  {item}",label_visibility="collapsed")
if page=="Home / Workspace":
 page_heading("OVERVIEW","Your document workspace","Prepare, review and issue recipient-specific protected copies.")
 a,b=st.columns(2); a.metric("Documents",len(state.docs)); b.metric("Recipient copies",len(state.copies))
 st.markdown("### Your workflow")
 cols=st.columns(3)
 for col,num,title,description in zip(cols,["01","02","03"],["Upload","Prepare","Review"],["Validate a fictional PNG or JPEG document.","Select sensitive fields and prepare a recipient copy.","Inspect the final image and approve it before sharing."]):
  with col: st.markdown(f"<div class='sc-card'><div class='sc-eyebrow'>STEP {num}</div><h3>{title}</h3><div class='sc-subtitle'>{description}</div></div>",unsafe_allow_html=True)
 st.info("Your original stays in this session. Only an approved flattened PNG can be stored for sharing.")
elif page=="Upload Document":
 page_heading("DOCUMENT INTAKE","Upload a document","Start with a fictional identity image. SafeCopy validates and normalizes it before preparation.")
 st.markdown("<div class='sc-eyebrow'>SECURE FILE INTAKE</div>",unsafe_allow_html=True)
 f=st.file_uploader("Drop your document here or browse files",type=["png","jpg","jpeg"],help="Supported formats: PNG, JPG and JPEG · Maximum size: 5 MiB")
 st.caption("Supported: PNG or JPEG · Maximum file size: 5 MiB")
 left,right=st.columns(2)
 with left: purpose=st.selectbox("Document purpose",ALLOWED_PURPOSES)
 with right: recipient=st.text_input("Recipient name",placeholder="e.g. Asha Realty")
 selected=st.multiselect("Suggested fields to mask",["aadhaar","pan","phone","dob","email","address"],help="Select fields you want M2 to review for masking.")
 st.caption("Field selection is a request; M2 must confirm which fields were actually masked.")
 if st.button("Validate upload",type="primary",use_container_width=True):
  if not f: st.error("Choose an image.")
  else:
   try:
    original=f.getvalue(); normalized=validate_upload(original); doc={"document_id":new_document_id(),"original_bytes":original,"image_bytes":normalized,"purpose":purpose,"selected_fields":selected,"recipient":recipient,"detections":[],"manual":[],"copies":[]}; state.docs.append(doc); st.success(f"Validated {doc['document_id']} as normalized PNG.")
   except ValueError as e: st.error(str(e))
elif page=="Prepare Document":
 page_heading("PREPARATION","Prepare a recipient copy","Review suggestions, add missed regions and create an independently watermarked copy.")
 if not state.docs: st.info("Upload a document first.")
 else:
  doc=state.docs[st.selectbox("Document",range(len(state.docs)),format_func=lambda n:state.docs[n]["document_id"])]
  st.image(doc["image_bytes"],caption="Orientation-corrected original preview")
  det_path=Path("sample_data/detection.json")
  if det_path.exists():
   try: doc["detections"]=json.loads(det_path.read_text()).get("fields",[]); st.caption("Sample detection fixture (not OCR output).")
   except Exception: st.warning("Detection fixture could not be read.")
  else: st.info("M2 detection unavailable and sample_data/detection.json was not found.")
  st.write("Field suggestions",doc["detections"])
  doc["recipient"]=st.text_input("Recipient for this copy",doc["recipient"],key=f"prep_recipient_{doc['document_id']}")
  doc["purpose"]=st.selectbox("Purpose for this copy",ALLOWED_PURPOSES,index=ALLOWED_PURPOSES.index(doc["purpose"]),key=f"prep_purpose_{doc['document_id']}")
  requested_fields=st.multiselect("Fields to mask",["aadhaar","pan","phone","dob","email","address"],default=doc["selected_fields"],key=f"fields_{doc['document_id']}")
  if requested_fields != doc["selected_fields"]:
   doc["selected_fields"]=list(requested_fields); doc["manual"] = list(doc.get("manual",[])); doc["approval"]=None
  st.subheader("Draw manual rectangles")
  from PIL import Image, ImageDraw
  from io import BytesIO
  im=Image.open(BytesIO(doc["image_bytes"])).convert("RGB"); width,height=im.size
  display_w=min(850,width); display_h=round(height*display_w/width)
  preview=im.resize((display_w,display_h)); overlay=preview.copy(); draw=ImageDraw.Draw(overlay)
  for f in doc["manual"]:
   l,t,rr,bb=f["box"]; draw.rectangle((l*display_w/width,t*display_h/height,rr*display_w/width,bb*display_h/height),outline="red",width=3)
  try:
   from streamlit_drawable_canvas import st_canvas
   result=st_canvas(background_image=overlay,fill_color="rgba(8,127,140,0.25)",stroke_color="#087f8c",stroke_width=3,update_streamlit=True,height=display_h,width=display_w,drawing_mode="rect",key=f"canvas_{doc['document_id']}_{len(doc['manual'])}")
   if st.button("Add drawn regions") and result.json_data:
    shapes=[x for x in result.json_data.get("objects",[]) if x.get("type")=="rect"]
    added=[]
    for shape in shapes:
     box=map_preview_rect(shape["left"],shape["top"],shape["width"],shape["height"],display_w,display_h,width,height)
     added.append({"field_id":f"manual-{uuid.uuid4().hex[:8]}","field_type":"manual","box":box})
    doc["manual"]=review_fields(doc["image_bytes"],doc["manual"]+added); doc["approval"]=None; st.rerun()
  except ImportError: st.error("Install streamlit-drawable-canvas to use rectangle drawing.")
  for idx,field in enumerate(list(doc["manual"])):
   cols=st.columns([4,1]); cols[0].write(field)
   if cols[1].button("Remove",key=f"remove_{field['field_id']}"):
    doc["manual"].remove(field); doc["approval"]=None; st.rerun()
  try:
   from processing.ocr import extract_text
   from processing.privacy_rules import detect_sensitive_fields
   from integrations import process_recipient_copy
   if st.button("Load M2 field suggestions"):
    doc["ocr_data"]=extract_text(doc["image_bytes"]); doc["detections"]=detect_sensitive_fields(doc["ocr_data"]); st.success("M2 suggestions loaded.")
   selected_fields=st.multiselect("Confirmed detected fields",[f.get("field_type") for f in doc["detections"]],default=[f.get("field_type") for f in doc["detections"] if f.get("field_type") in doc["selected_fields"]],key="confirmed_detected")
   confirmed=[f for f in doc["detections"] if f.get("field_type") in selected_fields]+doc["manual"]
   if st.button("Process recipient copy with M2"):
    copy_id=generate_copy_id(); final_png=process_recipient_copy(doc["image_bytes"],doc["recipient"],doc["purpose"],confirmed,copy_id); draft=make_recipient_draft(copy_id,doc["recipient"],doc["purpose"],list(selected_fields)+["manual" for _ in doc["manual"]],doc["manual"],final_png,[f["field_type"] for f in confirmed if f["field_type"]!="manual"],None); doc.setdefault("drafts",[]).append(draft); st.success(f"Recipient copy {copy_id} prepared. Earlier recipient copies are retained.")
  except ImportError:
   st.info("M2 processing is unavailable. Add processing.ocr, processing.privacy_rules, processing.masking and processing.watermark. Sample detection is not a protection result.")
  except Exception as e: st.error(f"M2 processing failed: {e}")
elif page=="Review and Approve":
 page_heading("FINAL REVIEW","Review and approve","Approval is tied to this exact recipient copy and its sharing terms.")
 drafts=[(d,x) for d in state.docs for x in d.get("drafts",[]) if not x.get("issued")]
 if not drafts: st.info("Prepare an M2-processed copy first.")
 else:
  labels=[f"{x['recipient']} · {x['copy_id']}" for _,x in drafts]
  doc,draft=drafts[st.selectbox("Recipient copy",range(len(drafts)),format_func=lambda n:labels[n])]
  recipient=st.text_input("Recipient",draft["recipient"],key=f"recipient_{draft['copy_id']}")
  purpose=st.selectbox("Purpose",ALLOWED_PURPOSES,index=ALLOWED_PURPOSES.index(draft["purpose"]),key=f"purpose_{draft['copy_id']}")
  expiry_hours=st.selectbox("Expiry (hours)",[1,6,24,72],index=2,key=f"expiry_{draft['copy_id']}"); max_views=st.number_input("Maximum views",1,100,3,key=f"views_{draft['copy_id']}")
  if recipient!=draft["recipient"] or purpose!=draft["purpose"]:
   draft["approval"]=None; draft["invalidated"]=True
   st.warning("Recipient or purpose changed. Return to Prepare Document and generate a new copy ID, watermark and preview before approval.")
  if draft.get("invalidated"):
   st.info("This draft cannot be approved because its stamped PNG no longer matches the terms.")
   st.stop()
  expiry_state=draft.setdefault("expiry_state",{})
  previous_hours=expiry_state.get("hours")
  expires=stable_expiry(expiry_state,expiry_hours)
  if previous_hours is not None and previous_hours!=expiry_hours: draft["approval"]=None
  terms={"recipient":recipient,"purpose":purpose,"fields":draft["fields"],"manual":draft["manual"],"copy_id":draft["copy_id"],"expires_at":expires,"max_views":max_views}
  st.image(draft["processed_png"],caption="Exact final PNG for review"); show_exposure(draft.get("stats",{}))
  if st.button("Approve this exact copy",key=f"approve_{draft['copy_id']}"): draft["approval"]=approve_draft(draft["processed_png"],terms)
  if draft.get("approval") and is_approved(draft["approval"],draft["processed_png"],terms) and st.button("Store and create private share",key=f"share_{draft['copy_id']}",type="primary"):
   key=None; payload=make_share_data(doc["document_id"],draft["copy_id"],recipient,purpose,"pending",draft["confirmed_masked_fields"],expires,max_views)
   try:
    key=upload_to_s3(draft["processed_png"],owner_id,draft["copy_id"]); payload["s3_key"]=key; url=create_share(payload); state.copies.append({**payload,"url":url}); draft["issued"]=True; st.success("Private share created."); st.code(url)
   except Exception as exc:
    if key:
     status=confirm_uncommitted(payload)
     if status is True: delete_from_s3(key)
     elif status is None: st.error("Share write status unknown; object preserved.")
    st.error(f"Share creation failed: {exc}")
elif page=="My Shared Documents":
 page_heading("SHARED COPIES","My shared documents","Issued copies for your recipients. Private storage keys stay hidden.")
 for cp in state.copies:
  with st.container(border=True):
   st.markdown(f"**{cp['recipient_name']}** · {cp['purpose']}")
   st.caption(f"Copy {cp['copy_id']} · Expires {cp['expires_at']} · Maximum {cp['max_views']} views")
   st.link_button("Open private share",cp["url"])
 if not state.copies: st.info("No copies yet. Prepare and approve a recipient copy to see it here.")
elif page=="Owner Dashboard":
 page_heading("OWNER INSIGHTS","Owner dashboard","Your owner-scoped activity and sharing overview.")
 try: show_dashboard(owner_id)
 except IntegrationUnavailable as e: st.warning(str(e))
