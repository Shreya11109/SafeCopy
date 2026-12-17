"""Strict optional adapters. Missing team modules remain unavailable, never simulated."""
from importlib import import_module
class IntegrationUnavailable(RuntimeError): pass
def require_owner():
 try: return import_module("backend.auth").require_owner()
 except ImportError as e: raise IntegrationUnavailable("M3 owner authentication is not connected") from e
def generate_copy_id():
 try: return import_module("backend.sharing").generate_copy_id()
 except ImportError as e: raise IntegrationUnavailable("M3 copy ID service is not connected") from e
def create_share(share_data):
 try: return import_module("backend.sharing").create_share(share_data)
 except ImportError as e: raise IntegrationUnavailable("M3 sharing is not connected") from e
def confirm_uncommitted(share_data):
 """Use only an explicitly configured M3 lookup; absent contract means unknown."""
 import os
 dotted=os.getenv("M3_SHARE_LOOKUP_FUNCTION","").strip()
 if not dotted: return None
 try:
  module_name,func_name=dotted.rsplit(".",1)
  lookup=getattr(import_module(module_name),func_name)
  return lookup(share_data["copy_id"]) is None
 except Exception: return None
def show_dashboard(owner_id):
 try: return import_module("dashboard.dashboard").show_dashboard(owner_id)
 except ImportError as e: raise IntegrationUnavailable("M4 dashboard is not connected") from e

# Backward-compatible names used by the existing app during migration.
def build_approved_copy(info,copy_id,s3_key,approved,masked_fields,privacy_statistics,**terms):
 if not approved: raise ValueError("Approval required")
 return {"document_id":info.document_id,"copy_id":copy_id,"recipient_name":info.recipient_name,"purpose":info.purpose,"s3_key":s3_key,"approved":True,"masked_fields":list(masked_fields),"privacy_statistics":dict(privacy_statistics),**terms}
def request_share(m3_adapter,approved_copy):
 if m3_adapter is None: return None
 return m3_adapter.create_share(approved_copy)
def display_share_result(result):
 import streamlit as st
 st.write(result)
def m4_dashboard_entrypoint(adapter=None):
 if adapter is None: return None
 return adapter.show_dashboard(None)

def make_share_data(document_id,copy_id,recipient_name,purpose,s3_key,masked_fields,expires_at,max_views):
 from datetime import datetime, timezone
 if not isinstance(max_views,int) or isinstance(max_views,bool) or max_views<=0: raise ValueError("max_views must be a positive integer")
 try: expiry=datetime.fromisoformat(expires_at.replace("Z","+00:00"))
 except Exception as e: raise ValueError("expires_at must be an ISO UTC timestamp") from e
 if expiry.tzinfo is None or expiry<=datetime.now(timezone.utc): raise ValueError("expires_at must be a future timezone-aware timestamp")
 return {"document_id":document_id,"copy_id":copy_id,"recipient_name":recipient_name,"purpose":purpose,"s3_key":s3_key,"masked_fields":sorted(set(masked_fields)),"expires_at":expires_at,"max_views":max_views}
def share_with_cleanup(adapter,share_data,delete_object):
 try: return create_share(adapter,share_data)
 except Exception:
  status=confirm_uncommitted(share_data)
  if status is True: delete_object(share_data["s3_key"])
  raise

def stable_expiry(state,hours,now=None):
 """Persist expiry until the selected duration changes."""
 from datetime import datetime,timedelta,timezone
 if state.get("hours")!=hours:
  now=now or datetime.now(timezone.utc)
  state.update(hours=hours,expires=(now+timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ"))
 return state["expires"]
def process_recipient_copy(image_bytes,recipient_name,purpose,selected_fields,copy_id):
 """Invoke the exact M2 signatures in DATA_CONTRACT.md."""
 from importlib import import_module
 mask=import_module("processing.masking").mask_document(image_bytes,selected_fields)
 return import_module("processing.watermark").add_watermark(mask,recipient_name,purpose,copy_id)
