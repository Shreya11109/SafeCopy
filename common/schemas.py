from dataclasses import dataclass
from typing import Any
@dataclass(frozen=True)
class UploadInfo:
    document_id: str
    document_type: str
    image_bytes: bytes
    image_format: str
    purpose: str = "CUSTOM"
    recipient_name: str = ""
    selected_fields: tuple[str, ...] = ()
@dataclass(frozen=True)
class ApprovalResult:
    approved: bool
    draft_hash: str
    terms_hash: str
    def matches(self, draft_hash: str, terms_hash: str) -> bool:
        return self.approved and self.draft_hash == draft_hash and self.terms_hash == terms_hash
