from io import BytesIO
from PIL import Image
import pytest
from frontend.upload import validate_upload,new_document_id
from frontend.preview import review_fields
from integrations import generate_copy_id

def png():
 b=BytesIO(); Image.new("RGB",(20,10)).save(b,"PNG"); return b.getvalue()
def test_contract_upload_returns_normalized_png():
 out=validate_upload(png()); assert Image.open(BytesIO(out)).format=="PNG"
def test_document_ids_unique(): assert new_document_id()!=new_document_id()
def test_review_fields_accepts_valid_pixel_box(): assert review_fields(png(),[{"field_id":"manual-001","field_type":"manual","box":[1,2,5,8]}])[0]["field_type"]=="manual"
def test_review_rejects_invalid_box():
 with pytest.raises(ValueError): review_fields(png(),[{"field_id":"x","field_type":"manual","box":[1,2,25,8]}])
def test_merged_m3_generates_unique_contract_copy_ids():
 first, second = generate_copy_id(), generate_copy_id()
 assert first.startswith("COPY-") and second.startswith("COPY-")
 assert first != second

def test_share_payload_exact_keys_and_validation():
 from integrations import make_share_data
 from datetime import datetime,timedelta,timezone
 expiry=(datetime.now(timezone.utc)+timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
 d=make_share_data("D","C","R","PG","protected/u/C.png",["dob","dob"],expiry,3)
 assert set(d)=={"document_id","copy_id","recipient_name","purpose","s3_key","masked_fields","expires_at","max_views"}
 assert d["masked_fields"]==["dob"]
def test_share_cleanup_only_if_absence_confirmed(monkeypatch):
 import integrations as i
 deleted=[]; data={"copy_id":"C","s3_key":"k"}
 monkeypatch.setattr(i,"create_share",lambda data: (_ for _ in ()).throw(RuntimeError("failed")))
 monkeypatch.setattr(i,"confirm_uncommitted",lambda _:True)
 try:i.share_with_cleanup(object(),data,deleted.append)
 except RuntimeError:pass
 assert deleted==["k"]
 deleted.clear(); monkeypatch.setattr(i,"confirm_uncommitted",lambda _:None)
 try:i.share_with_cleanup(object(),data,deleted.append)
 except RuntimeError:pass
 assert deleted==[]
def test_manual_box_boundaries():
 f={"field_id":"manual-001","field_type":"manual","box":[0,0,20,10]}
 assert review_fields(png(),[f])==[f]

def test_expiry_fingerprint_is_stable_across_reruns():
 from frontend.preview import approve_draft,is_approved
 data=validate_upload(png()); terms={"recipient":"A","expires_at":"2030-01-01T00:00:00Z","max_views":3}; approval=approve_draft(data,terms); rerun_terms=dict(terms); assert is_approved(approval,data,rerun_terms)
def test_any_approval_term_change_invalidates():
 from frontend.preview import approve_draft,is_approved
 data=validate_upload(png()); base={"recipient":"A","purpose":"P","fields":["dob"],"rectangles":[],"copy_id":"C1","expires_at":"2030-01-01T00:00:00Z","max_views":3}; approval=approve_draft(data,base)
 for k,v in [("recipient","B"),("purpose","Q"),("fields",["pan"]),("rectangles",[{"box":[0,0,2,2]}]),("copy_id","C2"),("expires_at","2030-01-02T00:00:00Z"),("max_views",4)]:
  edited=dict(base); edited[k]=v; assert not is_approved(approval,data,edited)
def test_different_recipient_copy_ids_unique():
 from integrations import generate_copy_id
 # mocked backend contract implementation
 import integrations
 old=integrations.import_module
 class Share: n=0
 def fake(name):
  class Mod:
   @staticmethod
   def generate_copy_id(): Share.n+=1; return f"COPY-{Share.n}"
  return Mod
 integrations.import_module=fake
 try: assert generate_copy_id()!=generate_copy_id()
 finally: integrations.import_module=old

def test_resized_preview_coordinate_mapping():
 from frontend.preview import map_preview_rect
 assert map_preview_rect(100,50,200,100,400,200,1600,800)==[400,200,1200,600]
def test_expiry_state_survives_rerun_until_setting_changes():
 from integrations import stable_expiry
 from datetime import datetime,timezone
 state={}; t=datetime(2030,1,1,tzinfo=timezone.utc); first=stable_expiry(state,24,now=t); second=stable_expiry(state,24,now=t.replace(day=2)); assert first==second
 assert stable_expiry(state,48,now=t)!=first
def test_m2_mask_and_watermark_exact_contract(monkeypatch):
 import integrations,sys,types
 processing=types.ModuleType("processing"); processing.__path__=[]
 mask=types.ModuleType("processing.masking"); watermark=types.ModuleType("processing.watermark"); calls=[]
 mask.mask_document=lambda image,fields: calls.append(("mask",image,fields)) or b"masked"
 watermark.add_watermark=lambda image,recipient,purpose,copy_id: calls.append(("watermark",image,recipient,purpose,copy_id)) or b"final"
 monkeypatch.setitem(sys.modules,"processing",processing); monkeypatch.setitem(sys.modules,"processing.masking",mask); monkeypatch.setitem(sys.modules,"processing.watermark",watermark)
 assert integrations.process_recipient_copy(b"orig","R","P",["fields"],"C")==b"final"
 assert calls==[("mask",b"orig",["fields"]),("watermark",b"masked","R","P","C")]
def test_m4_gets_owner_id(monkeypatch):
 import integrations,sys,types
 dashboard=types.ModuleType("dashboard"); dashboard.__path__=[]; module=types.ModuleType("dashboard.dashboard"); seen=[]; module.show_dashboard=lambda owner:seen.append(owner)
 monkeypatch.setitem(sys.modules,"dashboard",dashboard); monkeypatch.setitem(sys.modules,"dashboard.dashboard",module)
 integrations.show_dashboard("owner-7"); assert seen==["owner-7"]
