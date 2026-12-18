import hashlib,json
from common.schemas import ApprovalResult
def review_fields(image_bytes,fields):
 from io import BytesIO
 from PIL import Image
 with Image.open(BytesIO(image_bytes)) as im: w,h=im.size
 result=[]
 for f in fields:
  box=f.get("box")
  if not isinstance(box,(list,tuple)) or len(box)!=4: raise ValueError("Box must be [left, top, right, bottom]")
  l,t,r,b=box
  if not all(isinstance(x,(int,float)) for x in box) or l<0 or t<0 or r>w or b>h or r<=l or b<=t: raise ValueError("Empty or out-of-bounds box")
  result.append(dict(f))
 return result
def draft_fingerprint(png,terms): return hashlib.sha256(png).hexdigest(),hashlib.sha256(json.dumps(terms,sort_keys=True,default=str).encode()).hexdigest()
def approve_draft(png,terms):
 d,t=draft_fingerprint(png,terms); return ApprovalResult(True,d,t)
def reject_draft(png,terms):
 d,t=draft_fingerprint(png,terms); return ApprovalResult(False,d,t)
def is_approved(result,png,terms):
 d,t=draft_fingerprint(png,terms); return isinstance(result,ApprovalResult) and result.matches(d,t)
def show_exposure(stats):
 import streamlit as st
 keys=("masked_fields","visible_fields","partial_fields","unreviewed_fields")
 if not isinstance(stats,dict) or not any(k in stats for k in keys):
  st.info("Privacy statistics are currently unavailable. Please review the protected copy carefully.")
  return
 c=st.columns(4)
 for col,label,key in zip(c,["Fully masked","Visible","Partially visible","Unreviewed"],keys):
  value=stats.get(key)
  if isinstance(value,int) and not isinstance(value,bool) and value>=0: col.metric(label,value)
  else: col.metric(label,"Unavailable")

def map_preview_rect(left,top,width,height,preview_width,preview_height,original_width,original_height):
    """Map canvas rectangle coordinates to original normalized PNG pixel box."""
    if min(preview_width,preview_height,original_width,original_height)<=0: raise ValueError("Image dimensions must be positive")
    if width<=0 or height<=0 or left<0 or top<0 or left+width>preview_width or top+height>preview_height: raise ValueError("Preview rectangle is empty or out of bounds")
    x1=round(left*original_width/preview_width); y1=round(top*original_height/preview_height)
    x2=round((left+width)*original_width/preview_width); y2=round((top+height)*original_height/preview_height)
    if x2<=x1 or y2<=y1: raise ValueError("Rectangle collapses after coordinate mapping")
    return [x1,y1,x2,y2]
