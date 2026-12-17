# SafeCopy | M1–M4 integration contract

**v1.0 · Proposed for team review · 17 December 2026**

Keep this file next to `README.md`. Agree on the names below before coding. If a signature, field or enum needs to change, update this file and the affected callers in the same pull request. Tag the teammates who use it.

## 1. Who builds what?

| Role | Owns | Can start immediately with |
|---|---|---|
| M1 · Editor and S3 | `app.py`, `frontend/` | A synthetic PNG and the sample field below |
| M2 · OCR and protection | `processing/` | A synthetic image with known text and pixel positions |
| M3 · Access and storage records | `backend/`, AWS database setup | The sample share and events below |
| M4 · Monitoring and deployment | `dashboard/`, Streamlit deployment | The same share and events, with a fixed clock |

M1 owns navigation. M3 supplies the authenticated owner ID and recipient page. M4 supplies the dashboard entry point. M1 and M3 agree on shared settings in `config/settings.py`. Coordinate changes to dependencies and deployment files with M4.

## 2. One complete request

1. M3 authenticates the owner. M1 validates the upload, assigns a new `document_id` and sends the image bytes to M2.
2. M2 returns suggested fields. M1 lets the owner review them, deselect suggestions and add missing rectangles. No detections means **review required**.
3. For each recipient, M1 calls M3's `generate_copy_id()` once. M2 masks the selected pixels and stamps the recipient, purpose and copy ID onto a fresh copy.
4. M1 shows the exact final PNG. After approval, upload those same bytes to private S3. Changing the recipient or masking requires a new preview and approval.
5. M1 passes the resulting key and share settings to M3. M3 writes the share, then returns a link. If storage fails, issue no link. If the database write fails, check whether it committed before cleaning up an orphaned object.
6. M3 checks access on each explicit reveal. M4 reads owner-scoped records and asks M3 to revoke a specific copy.

**One document can have many copies.** Two recipients share a `document_id` but have different `copy_id` values, S3 keys, tokens, view counts and revocation states. Never overwrite the first copy to create the second.

## 3. Shared formats

- Use Python function calls inside Streamlit. Pass image bytes directly. JSON examples below describe dictionaries, not a separate HTTP API.
- Accept one JPEG or PNG up to 5 MiB (5,242,880 bytes). Validate decoded format and dimensions before processing. Normalize orientation once before detection and preview.
- Use lowercase `snake_case` keys. IDs are opaque strings. Generate document and copy IDs with UUIDs. Short IDs below are fixtures only.
- Store UTC strings as `YYYY-MM-DDTHH:MM:SSZ`. Display IST using `Asia/Kolkata`. Compare timezone-aware times. Use integer counters and real booleans.
- Use synthetic documents for demos. Keep source bytes, OCR text and masks in the current session only. Store only approved, flattened PNGs without original metadata. Never log OCR text, credentials, tokens or full share URLs.

### M2 → M1 · Suggested field

```json
{
  "field_id": "f1",
  "field_type": "dob",
  "box": [120, 84, 290, 112]
}
```

`box` means [left, top, right, bottom] in original normalized image pixels, measured from the top left. Right and bottom are exclusive. Map resized preview coordinates back before masking. Reject empty or out-of-bounds boxes. Use the same format for manual rectangles.

Allowed types are `aadhaar`, `pan`, `phone`, `dob`, `email`, `address` and `manual`. Mask selected rectangles with opaque pixels before watermarking. OCR may miss text. Verify the final image visually.

### M3 → M4 · Share record

```json
{
  "document_id": "DOC-101",
  "copy_id": "COPY-001",
  "owner_id": "USER-001",
  "recipient_name": "ABC Hostel",
  "purpose": "PG Verification",
  "s3_key": "protected/USER-001/COPY-001.png",
  "masked_fields": ["aadhaar", "dob", "phone"],
  "created_at": "2026-12-17T10:00:00Z",
  "expires_at": "2026-12-18T10:00:00Z",
  "max_views": 5,
  "view_count": 2,
  "revoked": false
}
```

M1 sends `document_id`, `copy_id`, `recipient_name`, `purpose`, `s3_key`, `masked_fields`, `expires_at` and `max_views` to `create_share`. Send only distinct selected field types, never their values. Require a future expiry and a positive integer view limit.

M3 derives `owner_id` from the signed-in session, validates the key against that owner and copy, sets `created_at`, and initializes `view_count=0` and `revoked=False`. The example shows the same record after two reveals. Keep token hashes internal. Never return them to M4.

### M3 → M4 · Access events for that copy

```json
[
  {"event_id":"EVT-001","copy_id":"COPY-001","timestamp":"2026-12-17T10:15:00Z","event_type":"VIEW_SUCCESS"},
  {"event_id":"EVT-002","copy_id":"COPY-001","timestamp":"2026-12-17T10:15:20Z","event_type":"VIEW_SUCCESS"}
]
```

Each event gets a unique ID. Return events oldest first. Fetch logs only after checking ownership. Do not expose the event history on the recipient page.

## 4. Python interfaces

Names in the last column are return types or exact dictionary keys. A list with no results is `[]`. Report a failed read as an error so the dashboard does not display misleading zero counts.

| Module | Call | Returns |
|---|---|---|
| M1 · frontend/upload.py | `validate_upload(image_bytes)` | Normalized PNG bytes or raises `ValueError` |
| M1 · frontend/preview.py | `review_fields(image_bytes, fields)` | List of selected field dictionaries |
| M1 · frontend/s3_storage.py | `upload_to_s3(image_bytes, owner_id, copy_id)` | Private S3 key string |
| M1 · frontend/s3_storage.py | `get_from_s3(s3_key)` | PNG bytes for authorized server code |
| M2 · processing/ocr.py | `extract_text(image_bytes)` | List of dictionaries with `text` and `box` |
| M2 · processing/privacy_rules.py | `detect_sensitive_fields(ocr_data)` | List of suggested fields as above |
| M2 · processing/masking.py | `mask_document(image_bytes, selected_fields)` | Flattened masked PNG bytes |
| M2 · processing/watermark.py | `add_watermark(image_bytes, recipient_name, purpose, copy_id)` | Final PNG bytes |
| M3 · backend/auth.py | `require_owner()` | Authenticated owner ID or raises `PermissionError` |
| M3 · backend/auth.py | `show_login_page()` | Renders the login form, returns `None` |
| M3 · backend/auth.py | `logout()` | Clears the whole session, returns `None` |
| M3 · backend/sharing.py | `generate_copy_id()` | New copy ID string |
| M3 · backend/sharing.py | `create_share(share_data)` | Full share URL string for the owner |
| M3 · backend/access_control.py | `get_share_status(share, now_utc)` | Status string from section 5 |
| M3 · backend/recipient.py | `show_recipient_page(copy_id, token)` | Renders access screen, returns `None` |
| M3 · backend/database.py | `get_all_shares(owner_id)` | List of share records, newest first |
| M3 · backend/database.py | `get_access_logs(owner_id, copy_id)` | List of event records |
| M3 · backend/sharing.py | `revoke_share(owner_id, copy_id)` | `True` if revoked or already revoked, `False` if missing or unauthorized |
| M3 · backend/sharing.py | `revoke_all(owner_id)` | `{"revoked": [copy_ids], "failed": [copy_ids]}` for active shares |
| M4 · dashboard/dashboard.py | `show_dashboard(owner_id)` | Renders Streamlit dashboard, returns `None` |
| M4 · dashboard/analytics.py | `calculate_analytics(shares, now_utc)` | Counts below |
| M4 · dashboard/alerts.py | `detect_suspicious_activity(access_logs)` | List of alerts below |
| M4 · dashboard/receipts.py | `generate_receipt(share_data)` | UTF-8 text bytes, no token, URL or S3 key |

`create_share` raises `ValueError` for bad input and `ShareNotSaved` when nothing was saved, so the PNG may be deleted. It raises `ShareStateUnknown` when AWS did not answer. Keep the PNG in that case.

M1 calls `show_dashboard(require_owner())` on the owner dashboard route. M3 verifies session ownership on every owner operation. A supplied owner ID alone is insufficient. M4 refreshes records after revoke and shows a retry message on failure.

## 5. Shared access rules

M3 owns the status function. M4 imports it. Evaluate top to bottom, first match wins.

| Condition | Status | Event on reveal attempt |
|---|---|---|
| `revoked` is true | `REVOKED` | `ACCESS_REVOKED` |
| Current time at or after expiry | `EXPIRED` | `ACCESS_EXPIRED` |
| `view_count >= max_views` | `LIMIT_REACHED` | `LIMIT_REACHED` |
| Otherwise | `ACTIVE` | `VIEW_SUCCESS` on authorized reveal |

- Require a separate high-entropy token for every link. Store only its hash. Reject an invalid token before fetching private data or changing counts. Anyone with a valid link can use it within its limits.
- Opening the landing page or rerunning Streamlit consumes no views. An explicit reveal counts once when the server authorizes release of the protected bytes. Use a conditional DynamoDB update checking revocation, expiry and remaining views together. Record the success event in the same transaction. Do not release bytes if the transaction fails.
- The last allowed reveal succeeds. The next attempt fails. Denied attempts never increment the counter. Record `SHARE_REVOKED` once when the owner revokes access. Record `ERROR` when an allowed reveal fails because the PNG could not be loaded. It uses no view and is not a denied attempt.
- Serve protected bytes through the checked backend. Do not display permanent S3 links. Revocation blocks future reveals. It cannot erase copies already saved by a recipient.

## 6. M4 dashboard acceptance example

Use the sample share and two events at **2026-12-17T10:16:00Z**. Pass this fixed UTC time into analytics so the test remains repeatable.

```json
{"total_shared":1,"active_links":1,"total_views":2,"revoked_links":0,"expired_links":0,"limit_reached_links":0}
```

Count shares by copy, not by original document. Sum `view_count` for total views. Show empty history and zero metrics for a successful empty list.

**Proposed demo alert threshold** · Group by copy ID and deduplicate events by event ID. Flag `RAPID_VIEWS` on the third successful reveal within a rolling 60 seconds, including the boundary. Emit once per burst. Flag each denied reveal using its event type. A warning does not automatically revoke a link.

The two sample events produce no alert. Add a third success at 10:15:40 UTC and update the count to 3. Expect this alert.

```json
{"copy_id":"COPY-001","alert_type":"RAPID_VIEWS","timestamp":"2026-12-17T10:15:40Z"}
```

## 7. AWS setup and deployment

Use the shared project in Sydney. These are proposed resource names. Confirm actual values with M1 and M3 before connecting.

```dotenv
AWS_PROFILE=safecopy
AWS_DEFAULT_REGION=ap-southeast-2
S3_BUCKET_NAME=
DYNAMODB_SHARES_TABLE=SafeCopyShares
DYNAMODB_EVENTS_TABLE=SafeCopyEvents
APP_BASE_URL=http://localhost:8501
```

| Resource | Owner | Setup |
|---|---|---|
| Private S3 bucket | M1 | Keep public access blocked. Share the actual bucket name with the team. Use `protected/{owner_id}/{copy_id}.png`. |
| SafeCopyShares | M3 | String partition key `copy_id`. Index `owner_id-created_at-index` on `owner_id` and `created_at` for dashboard queries. |
| SafeCopyEvents | M3 | String partition key `copy_id`. String sort key `event_key` built as `timestamp#event_id`. Omit this internal key from dashboard responses. |
| Hosted app | M4 | Run `app.py`. Install Tesseract via `packages.txt`. Set the deployed HTTPS base URL before generating demo links. |

Use a personal authorized profile locally. The hosted app cannot use a laptop profile. Configure scoped access separately through deployment secrets, omit the local profile there and never use a full-access developer login for the app. Keep actual secrets, local uploads and real identity documents out of Git.

## 8. Integration sign-off

- [ ] **M1 + M2** · Confirm a manual mask lands on the correct pixels after resizing. Check that preview and stored PNG match.
- [ ] **M1 + M3** · Issue two copies from one synthetic document. Verify different keys, links and watermarks. Test a failed upload.
- [ ] **M3 + M4** · Check the fixed-clock metrics and alert fixture. Revoke copy A. Confirm its next reveal fails and copy B still works.
- [ ] **M3** · Test invalid token, wrong owner, expiry at the exact second and two simultaneous requests for one remaining view. Only one may succeed.
- [ ] **M4** · Test with an empty account, a failed database read and a deployed recipient link in a separate browser session.
- [ ] **All** · Check the public repository, logs, screenshots and demo recording for secrets and real personal data before submission.
