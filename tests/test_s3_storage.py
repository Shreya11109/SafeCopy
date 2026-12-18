from io import BytesIO
import pytest
from PIL import Image
import frontend.s3_storage as s
def png():
 b=BytesIO(); Image.new("RGB",(3,3)).save(b,"PNG"); return b.getvalue()
def test_local_store_retrieve_delete(tmp_path,monkeypatch):
 monkeypatch.setattr(s,"S3_BUCKET_NAME",""); monkeypatch.setattr(s,"SAFECOPY_ALLOW_LOCAL_STORAGE",True); monkeypatch.setattr(s,"LOCAL_STORAGE",str(tmp_path))
 original=png(); key=s.upload_to_s3(original,"owner","copy1"); assert key=="local:protected/owner/copy1.png"; assert s.get_from_s3(key)==original; s.delete_from_s3(key); assert not (tmp_path/"protected/owner/copy1.png").exists()
def test_unique_copy_keys(tmp_path,monkeypatch):
 monkeypatch.setattr(s,"S3_BUCKET_NAME",""); monkeypatch.setattr(s,"SAFECOPY_ALLOW_LOCAL_STORAGE",True); monkeypatch.setattr(s,"LOCAL_STORAGE",str(tmp_path))
 a=s.upload_to_s3(png(),"owner","copy-a"); b=s.upload_to_s3(png(),"owner","copy-b"); assert a!=b
def test_mock_aws(monkeypatch):
 store={}
 class Body:
  def read(self): return store["body"]
 class C:
  def put_object(self,**kw): store.update(key=kw["Key"],body=kw["Body"],enc=kw.get("ServerSideEncryption"))
  def get_object(self,**kw): return {"Body":Body()}
  def delete_object(self,**kw): store.clear()
 c=C(); monkeypatch.setattr(s,"S3_BUCKET_NAME","bucket"); monkeypatch.setattr(s,"_client",lambda:c)
 original=png(); key=s.upload_to_s3(original,"owner","copy"); assert key=="protected/owner/copy.png" and store["enc"]=="AES256" and store["body"]==original; assert s.get_from_s3(key)==original; s.delete_from_s3(key); assert not store
def test_storage_rejects_non_png(tmp_path,monkeypatch):
 monkeypatch.setattr(s,"S3_BUCKET_NAME",""); monkeypatch.setattr(s,"SAFECOPY_ALLOW_LOCAL_STORAGE",True); monkeypatch.setattr(s,"LOCAL_STORAGE",str(tmp_path))
 with pytest.raises(ValueError): s.upload_to_s3(b"not png","owner","copy")
def test_local_path_escape_rejected(monkeypatch,tmp_path):
 monkeypatch.setattr(s,"LOCAL_STORAGE",str(tmp_path))
 with pytest.raises(s.StorageError): s.get_from_s3("local:../../secret")
