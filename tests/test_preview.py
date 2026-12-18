from io import BytesIO
from PIL import Image
from frontend.preview import approve_draft,reject_draft,is_approved

def image():
 b=BytesIO(); Image.new('RGB',(2,2)).save(b,'PNG'); return b.getvalue()
def test_approve_reject():
 p=image(); t={'purpose':'CUSTOM'}; assert is_approved(approve_draft(p,t),p,t); assert not is_approved(reject_draft(p,t),p,t)
def test_image_change_invalidates():
 p=image(); assert not is_approved(approve_draft(p,{}),p+b'x',{})
def test_terms_change_invalidates():
 p=image(); a=approve_draft(p,{'recipient':'A'}); assert not is_approved(a,p,{'recipient':'B'})
