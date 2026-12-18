import importlib,sys,types
from datetime import datetime,timedelta,timezone
import pytest
import integrations

def test_auth_calls_login_before_returning_unauthenticated(
    monkeypatch
):
    calls = []

    m = types.ModuleType("backend.cognito_auth")

    m.show_login_page = lambda: calls.append("login")
    m.require_owner = lambda: None

    monkeypatch.setitem(
        sys.modules,
        "backend.cognito_auth",
        m
    )

    assert integrations.require_owner() is None
    assert calls == ["login"]


def test_auth_returns_authenticated_owner_without_login(
    monkeypatch
):
    calls = []

    m = types.ModuleType("backend.cognito_auth")

    m.show_login_page = lambda: calls.append("login")
    m.require_owner = lambda: "owner-1"

    monkeypatch.setitem(
        sys.modules,
        "backend.cognito_auth",
        m
    )

    assert integrations.require_owner() == "owner-1"
    assert calls == []
def test_shared_settings_import_has_both_m1_m3_settings():
 from config import settings
 for name in ("LOCAL_STORAGE","AWS_PROFILE","OWNER_ID","OWNER_USERNAME","OWNER_PASSWORD_HASH","DYNAMODB_SHARES_TABLE","DYNAMODB_EVENTS_TABLE"): assert hasattr(settings,name)
def test_profile_can_be_disabled(monkeypatch):
 import config.settings as settings
 monkeypatch.setenv("AWS_PROFILE",""); importlib.reload(settings); assert settings.AWS_PROFILE is None
def test_share_rejects_local_keys():
 expiry=(datetime.now(timezone.utc)+timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
 with pytest.raises(ValueError): integrations.make_share_data("D","C","R","P","local:protected/u/c.png",[],expiry,3)
def test_recipient_drafts_are_isolated():
 from integrations import make_recipient_draft
 fields=["dob"]; rect=[{"field_id":"m1","box":[1,2,3,4]}]
 a=make_recipient_draft("C1","A","P",fields,rect,b"pngA",["dob"]); b=make_recipient_draft("C2","B","Q",fields,rect,b"pngB",["phone"]); a["fields"].append("phone"); a["manual"][0]["box"][0]=9
 assert b["fields"]==["dob"] and b["manual"][0]["box"]==[1,2,3,4] and b["processed_png"]==b"pngB"
def test_share_data_has_only_contract_fields():
 expiry=(datetime.now(timezone.utc)+timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
 data=integrations.make_share_data("D","C","R","P","protected/owner/C.png",["dob","dob"],expiry,3)
 assert set(data)=={"document_id","copy_id","recipient_name","purpose","s3_key","masked_fields","expires_at","max_views"}; assert data["masked_fields"]==["dob"]
