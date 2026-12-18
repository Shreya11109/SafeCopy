# SafeCopy M1

M1 provides authenticated owner-page gating, normalized PNG upload, document intake, sample detection fallback, manual visual rectangle selection, per-recipient draft preparation, approval fingerprints, and private S3/local storage.

## Run

Python 3.12 recommended. Create and activate `.venv`, install `python -m pip install -r requirements.txt`, then `streamlit run app.py`. Tests: `python -m pytest -q`. The Streamlit server starts without M3 installed but owner routes fail closed and show the missing auth integration.

## Shared AWS settings

Copy `.env.example` to `.env`. Use AWS_PROFILE=safecopy, AWS_DEFAULT_REGION=ap-southeast-2, S3_BUCKET_NAME, DynamoDB table names and APP_BASE_URL. Set credentials through the AWS profile or deployment secrets. S3 uploads use `protected/{owner_id}/{copy_id}.png`, AES256 encryption, and no public ACL. If the bucket is unset, local development stores under `.safecopy-local`. No live AWS test was performed.

## Team interfaces

DATA_CONTRACT.md is authoritative. M1 imports M2 processing functions when present. M1 never provides OCR or masking. M3 auth and copy IDs/sharing are optional imported calls; owner routes are blocked if authentication is absent. M4 uses `dashboard.dashboard.show_dashboard(owner_id)`. These team integrations have not been tested because their modules are not present.

Failed-share cleanup requires confirmation from M3 that a write did not commit. The DATA_CONTRACT does not name that lookup; configure `M3_SHARE_LOOKUP_FUNCTION` only after M3 agrees the exact lookup signature. Without it, status is unknown and M1 preserves the S3 object.

Manual rectangle selection uses `streamlit-drawable-canvas`; boxes are mapped from preview coordinates to original normalized PNG pixels and validated before M2 receives them. M2 owns masking. M2 must supply privacy statistics before exposure counts can be shown.

`sample_data/sample_id.png` is a synthetic blank card. `detection.json` is an empty non-OCR fixture. Use fictional documents only.
