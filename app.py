import json, uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
import streamlit as st

from config.settings import APP_BASE_URL
from integrations import (
    require_owner,
    generate_copy_id,
    create_share,
    show_dashboard,
    IntegrationUnavailable,
    make_share_data,
    confirm_uncommitted,
    stable_expiry,
    process_recipient_copy,
    make_recipient_draft
)

from frontend.upload import validate_upload, new_document_id
from frontend.preview import review_fields, map_preview_rect
from frontend.s3_storage import upload_to_s3, delete_from_s3
from frontend.preview import (
    approve_draft,
    reject_draft,
    is_approved,
    show_exposure,
    draft_fingerprint
)

from common.constants import ALLOWED_PURPOSES
from backend.cognito_auth import logout as logout_owner
from frontend.theme import apply_theme, brand_sidebar, page_heading

from run_safecopy import install_cognito_logout

install_cognito_logout()
st.set_page_config(
    page_title="SafeCopy | Private document workspace",
    page_icon="🔒",
    layout="wide"
)

apply_theme()


# Handle private recipient links before owner authentication.
recipient_copy = st.query_params.get("copy_id")
recipient_token = st.query_params.get("token")

if recipient_copy and recipient_token:
    from backend.recipient import show_recipient_page

    show_recipient_page(recipient_copy, recipient_token)
    st.stop()


# Owner authentication
try:
    owner_id = require_owner()

except (IntegrationUnavailable, PermissionError) as exc:
    st.title("🔒 SafeCopy owner workspace")
    st.error("Unable to verify your account. Please try signing in again.")
    st.stop()

if not owner_id:
    st.stop()


brand_sidebar()

state = st.session_state
state.setdefault("docs", [])
state.setdefault("copies", [])


pages = [
    "Home / Workspace",
    "Upload Document",
    "Prepare Document",
    "Review and Approve",
    "My Shared Documents",
    "Owner Dashboard"
]

icons = {
    "Home / Workspace": "⌂",
    "Upload Document": "↑",
    "Prepare Document": "▤",
    "Review and Approve": "✓",
    "My Shared Documents": "▣",
    "Owner Dashboard": "◫"
}


def go_to(page_name):
    state["navigation"] = page_name


def open_document(doc_id):
    state["selected_doc_id"] = doc_id
    go_to("Prepare Document")


def open_review(copy_id):
    state["selected_copy_id"] = copy_id
    go_to("Review and Approve")


def complete_upload(uploaded_file, purpose, recipient, selected_fields):

    if uploaded_file is None:
        state["upload_feedback"] = (
            "error",
            "Choose an image before continuing."
        )
        return

    if not recipient or not recipient.strip():
        state["upload_feedback"] = (
            "error",
            "Enter a recipient name before continuing."
        )
        return

    try:
        original = uploaded_file.getvalue()
        normalized = validate_upload(original)

        doc = {
            "document_id": new_document_id(),
            "filename": uploaded_file.name,
            "uploaded_at": datetime.now(timezone.utc).strftime("%d %b %Y"),
            "original_bytes": original,
            "image_bytes": normalized,
            "purpose": purpose,
            "selected_fields": list(selected_fields),
            "recipient": recipient.strip(),
            "detections": [],
            "detection_source": None,
            "manual": [],
            "copies": []
        }

        state.docs.append(doc)
        state["selected_doc_id"] = doc["document_id"]

        state["upload_feedback"] = (
            "success",
            "Document validated successfully. You can now prepare a protected copy."
        )

        go_to("Prepare Document")

    except ValueError as exc:
        state["upload_feedback"] = ("error", str(exc))


# Sidebar navigation
state.setdefault("navigation", pages[0])

st.sidebar.markdown(
    "<div class='sc-nav-group-label'>WORKSPACE</div>",
    unsafe_allow_html=True
)

st.sidebar.radio(
    "Navigation",
    pages,
    format_func=lambda item: f"{icons[item]}  {item}",
    label_visibility="collapsed",
    key="navigation"
)

page = state["navigation"]

st.sidebar.markdown(
    "<div class='sc-account-label'>ACCOUNT</div>"
    "<div class='sc-account-state'><span>●</span> Owner session active</div>",
    unsafe_allow_html=True
)

st.sidebar.write(st.user.email)

if st.sidebar.button(
    "Log out",
    key="logout_owner",
    use_container_width=True
):
    logout_owner()
    st.stop()


if state.get("upload_feedback") and page != "Upload Document":

    feedback_type, message = state.pop("upload_feedback")

    if feedback_type == "success":
        st.toast(message, icon="✅")
    else:
        st.error(message)


# ============================================================
# HOME / WORKSPACE
# ============================================================

if page == "Home / Workspace":

    page_heading(
        "PRIVATE WORKSPACE",
        "Your document workspace",
        "Create, prepare and review protected copies for your recipients."
    )

    hero_left, hero_right = st.columns([1.7, 0.8], gap="large")

    with hero_left:

        st.markdown(
            "<div class='sc-hero'>"
            "<div class='sc-eyebrow'>DOCUMENT SECURITY WORKSPACE</div>"
            "<div class='sc-hero-title'>Share only what<br>needs to be seen.</div>"
            "<div class='sc-hero-text'>Prepare a protected copy, review sensitive "
            "information and share a private link with access limits.</div>"
            "</div>",
            unsafe_allow_html=True
        )

        st.button(
            "＋  Create protected copy",
            key="create_protected_copy",
            on_click=go_to,
            args=("Upload Document",),
            type="primary"
        )

    with hero_right:

        st.markdown(
            "<div class='sc-hero-rail'>"
            "<div class='sc-eyebrow'>SECURITY OVERVIEW</div>"
            "<div class='sc-rail-head'>Owner workspace</div>"
            "<div class='sc-rail-copy'>Authenticated · Private storage</div>"
            "<div class='sc-rail-rule'></div>"
            "</div>",
            unsafe_allow_html=True
        )

        r1, r2 = st.columns(2)

        r1.metric("Documents", len(state.docs))
        r2.metric("Issued copies", len(state.copies))

        pending = sum(
            1
            for d in state.docs
            for draft in d.get("drafts", [])
            if not draft.get("issued") and not draft.get("rejected")
        )

        st.caption(
            f"Copies awaiting review · {pending}"
            if pending
            else "No copies awaiting review"
        )

    st.markdown(
        "<div class='sc-section-heading'>"
        "<span>DOCUMENT WORKSPACE</span>"
        "<span>Recent files</span>"
        "</div>",
        unsafe_allow_html=True
    )

    workspace, activity = st.columns([1.7, 0.8], gap="large")

    with workspace:

        tools_left, tools_right = st.columns([1.4, 0.65])

        query = tools_left.text_input(
            "Search documents",
            placeholder="Find a document…",
            key="home_doc_search",
            label_visibility="collapsed"
        )

        status_filter = tools_right.selectbox(
            "Status",
            ["All status", "Uploaded", "Awaiting review", "Rejected", "Issued"],
            key="home_doc_status",
            label_visibility="collapsed"
        )

        recent = list(reversed(state.docs))
        matched = []

        for doc in recent:

            drafts = doc.get("drafts", [])

            issued = any(d.get("issued") for d in drafts)

            awaiting = any(
                not d.get("issued") and not d.get("rejected")
                for d in drafts
            )

            rejected = any(d.get("rejected") for d in drafts)

            status = (
                "Issued" if issued
                else "Awaiting review" if awaiting
                else "Rejected" if rejected
                else "Uploaded"
            )

            searchable = (
                f"{doc.get('filename', doc['document_id'])} "
                f"{doc['document_id']} "
                f"{doc.get('recipient', '')}"
            ).casefold()

            if query.casefold() in searchable and (
                status_filter == "All status" or status_filter == status
            ):
                matched.append((doc, status, drafts))

        if not matched:

            if not state.docs:

                st.markdown(
                    "<div class='sc-empty'>"
                    "<div class='sc-empty-mark'>＋</div>"
                    "<h3>Your workspace is ready</h3>"
                    "<p>Upload a sample PNG or JPEG to create your first protected copy.</p>"
                    "</div>",
                    unsafe_allow_html=True
                )

                st.button(
                    "Upload a document",
                    key="empty_upload",
                    on_click=go_to,
                    args=("Upload Document",)
                )

            else:
                st.info("No documents match your search or selected status.")

        for doc, status, drafts in matched[:8]:

            with st.container(border=True):

                thumb, details, action = st.columns(
                    [0.48, 2.2, 0.7],
                    vertical_alignment="center"
                )

                thumb.image(doc["image_bytes"], width=68)

                details.markdown(
                    f"**{doc.get('filename', doc['document_id'])}**"
                )

                details.caption(
                    f"{doc['document_id']} · "
                    f"{doc.get('uploaded_at', 'Upload date unavailable')} · "
                    f"{doc.get('recipient', 'Recipient not set')} · "
                    f"Copies: {len(drafts)}"
                )

                action.markdown(
                    f"<span class='sc-status'>{status}</span>",
                    unsafe_allow_html=True
                )

                st.button(
                    "Open workspace →",
                    key=f"open_{doc['document_id']}",
                    on_click=open_document,
                    args=(doc["document_id"],)
                )

    with activity:

        st.markdown(
            "<div class='sc-section-heading'>"
            "<span>RECENT ACTIVITY</span>"
            "</div>",
            unsafe_allow_html=True
        )

        if not state.copies:

            st.markdown(
                "<div class='sc-activity-empty'>"
                "Your recent sharing activity will appear here."
                "</div>",
                unsafe_allow_html=True
            )

        else:

            for copy in reversed(state.copies[-5:]):

                with st.container(border=True):

                    st.markdown(
                        f"● **{copy.get('recipient_name', 'Recipient')}**"
                    )

                    st.caption(
                        f"{copy.get('purpose', '')} · "
                        f"{copy.get('expires_at', '')[:10]}"
                    )

                    st.caption(f"Copy {copy.get('copy_id', '')}")

        st.markdown(
            "<div class='sc-section-heading'>"
            "<span>PROTECTION</span>"
            "</div>",
            unsafe_allow_html=True
        )

        st.markdown(
            "<div class='sc-security-note'>"
            "<b>Review before sharing</b>"
            "<p>Approval applies to the protected image, recipient, "
            "purpose and access limits.</p>"
            "</div>",
            unsafe_allow_html=True
        )

    st.markdown(
        "<div class='sc-section-heading'>"
        "<span>WORKFLOW</span>"
        "<span>Upload, protect and share</span>"
        "</div>",
        unsafe_allow_html=True
    )

    stages = [
        (
            "01",
            "Upload",
            "Upload Document",
            bool(state.docs)
        ),
        (
            "02",
            "Prepare",
            "Prepare Document",
            any(d.get("drafts") for d in state.docs)
        ),
        (
            "03",
            "Review",
            "Review and Approve",
            any(
                x.get("issued")
                for d in state.docs
                for x in d.get("drafts", [])
            )
        )
    ]

    stage_cols = st.columns([1, 0.12, 1, 0.12, 1])

    for idx, (number, title, target, done) in enumerate(stages):

        with stage_cols[idx * 2]:

            st.markdown(
                f"<div class='sc-stage {'is-done' if done else ''}'>"
                f"<span>{number}</span>"
                f"<b>{title}</b>"
                f"<small>{'Complete' if done else 'Next step' if idx == 0 or stages[idx-1][3] else 'Ready when you are'}</small>"
                "</div>",
                unsafe_allow_html=True
            )

            st.button(
                f"Open {title.lower()}",
                key=f"stage_{target}",
                on_click=go_to,
                args=(target,)
            )

        if idx < 2:

            stage_cols[idx * 2 + 1].markdown(
                "<div class='sc-stage-connector'></div>",
                unsafe_allow_html=True
            )


# ============================================================
# UPLOAD DOCUMENT
# ============================================================

elif page == "Upload Document":

    page_heading(
        "DOCUMENT UPLOAD",
        "Add a source document",
        "Upload a sample or test image and prepare a separate protected copy for each recipient."
    )

    upload_panel, details_panel = st.columns(
        [1.15, 0.85],
        gap="large"
    )

    with upload_panel:

        st.markdown(
            "<div class='sc-section-heading'>"
            "<span>01 · SOURCE FILE</span>"
            "</div>",
            unsafe_allow_html=True
        )

        st.markdown(
            "<div class='sc-upload-hint'>"
            "<b>Drop your document here</b><br>"
            "PNG or JPEG · Maximum 5 MiB"
            "</div>",
            unsafe_allow_html=True
        )

        f = st.file_uploader(
            "Choose a document",
            type=["png", "jpg", "jpeg"],
            help="Supported formats: PNG, JPG and JPEG. Maximum file size: 5 MiB.",
            label_visibility="collapsed",
            key="upload_file"
        )

        if f:

            st.caption(
                f"{f.name} · {len(f.getvalue()) / 1024:.0f} KiB"
            )

            try:
                from PIL import Image
                from io import BytesIO

                with Image.open(BytesIO(f.getvalue())) as image:

                    image_format = image.format
                    image_size = image.size

                st.image(
                    f.getvalue(),
                    caption="Original document preview",
                    use_container_width=True
                )

                st.caption(
                    f"{image_format or 'Unknown format'} · "
                    f"{image_size[0]} × {image_size[1]} px"
                )

            except Exception:

                st.warning(
                    "Preview unavailable. The file will be checked during validation."
                )

        else:

            st.markdown(
                "<div class='sc-empty sc-upload-empty'>"
                "<div class='sc-empty-mark'>↑</div>"
                "<h3>Choose a document to preview</h3>"
                "<p>The original stays in this session. Only an approved "
                "protected copy can be stored for sharing.</p>"
                "</div>",
                unsafe_allow_html=True
            )

    with details_panel:

        st.markdown(
            "<div class='sc-section-heading'>"
            "<span>02 · COPY DETAILS</span>"
            "</div>",
            unsafe_allow_html=True
        )

        purpose = st.selectbox(
            "Purpose",
            ALLOWED_PURPOSES,
            format_func=lambda value: {
                "PG_ENQUIRY": "PG enquiry · accommodation application",
                "RENTAL_ENQUIRY": "Rental enquiry · property application",
                "INTERNSHIP": "Internship · application verification",
                "AGE_VERIFICATION": "Age verification · eligibility check",
                "CUSTOM": "Custom · specify during review"
            }.get(value, value),
            help="Choose why this recipient needs the document.",
            key="upload_purpose"
        )

        recipient = st.text_input(
            "Recipient name",
            placeholder="e.g. Asha Realty",
            help="Each recipient receives an independent protected copy.",
            key="upload_recipient"
        )

        selected = st.multiselect(
            "Fields to review",
            ["aadhaar", "pan", "phone", "dob", "email", "address"],
            help="Select the fields you want to protect.",
            key="upload_fields"
        )

        st.markdown(
            "<div class='sc-inline-note'>"
            "Selecting a field does not guarantee masking. Review the protected "
            "preview to confirm that sensitive information is hidden."
            "</div>",
            unsafe_allow_html=True
        )

        if recipient.strip():

            st.caption("Recipient name entered.")

        elif recipient:

            st.warning("Enter a valid recipient name.")

        if state.get("upload_feedback"):

            feedback_type, message = state.pop("upload_feedback")

            (st.error if feedback_type == "error" else st.success)(message)

        st.button(
            "Validate and continue →",
            key="validate_upload_continue",
            type="primary",
            use_container_width=True,
            on_click=complete_upload,
            args=(f, purpose, recipient, selected)
        )


# ============================================================
# PREPARE DOCUMENT
# ============================================================

elif page == "Prepare Document":

    page_heading(
        "PREPARATION WORKSPACE",
        "Prepare a protected copy",
        "Choose sensitive fields and manually mark any missed areas."
    )

    if not state.docs:

        st.info("Upload a document first.")

    else:

        selected_doc = state.get("selected_doc_id")

        default_doc = next(
            (
                i for i, d in enumerate(state.docs)
                if d["document_id"] == selected_doc
            ),
            0
        )

        doc = state.docs[
            st.selectbox(
                "Document",
                range(len(state.docs)),
                index=default_doc,
                format_func=lambda n: state.docs[n]["document_id"]
            )
        ]

        det_path = Path("sample_data/detection.json")

        if doc.get("detection_source") is None:

            if det_path.exists():

                try:

                    doc["detections"] = json.loads(
                        det_path.read_text(encoding="utf-8")
                    ).get("fields", [])

                    doc["detection_source"] = "sample"

                except Exception:

                    doc["detection_source"] = "unavailable"

                    st.warning(
                        "Sample field suggestions could not be loaded."
                    )

            else:

                doc["detection_source"] = "unavailable"

        preview_panel, controls_panel = st.columns(
            [1.2, 0.9],
            gap="large"
        )

        from PIL import Image, ImageDraw
        from io import BytesIO

        image = Image.open(
            BytesIO(doc["image_bytes"])
        ).convert("RGB")

        width, height = image.size

        display_w = min(640, width)
        display_h = max(1, round(height * display_w / width))

        preview = image.resize((display_w, display_h))
        overlay = preview.copy()
        draw = ImageDraw.Draw(overlay)

        for region in doc.get("manual", []):

            left, top, right, bottom = region["box"]

            draw.rectangle(
                (
                    left * display_w / width,
                    top * display_h / height,
                    right * display_w / width,
                    bottom * display_h / height
                ),
                outline="#39d98a",
                width=3
            )

        with preview_panel:

            st.markdown(
                "<div class='sc-section-heading'>"
                "<span>SOURCE PREVIEW</span>"
                "<span>Orientation corrected</span>"
                "</div>",
                unsafe_allow_html=True
            )

            st.image(
                doc["image_bytes"],
                use_container_width=True
            )

            st.caption(
                f"{doc.get('filename', doc['document_id'])} · "
                f"{width} × {height} px"
            )

            st.markdown("#### Mark missed regions")

            try:

                from streamlit_drawable_canvas import st_canvas

                result = st_canvas(
                    background_image=overlay,
                    fill_color="rgba(57,217,138,0.18)",
                    stroke_color="#39d98a",
                    stroke_width=3,
                    update_streamlit=True,
                    height=display_h,
                    width=display_w,
                    drawing_mode="rect",
                    key=f"canvas_{doc['document_id']}_{len(doc.get('manual', []))}"
                )

                if st.button(
                    "Add selected regions",
                    key=f"add_regions_{doc['document_id']}"
                ) and result.json_data:

                    shapes = [
                        obj
                        for obj in result.json_data.get("objects", [])
                        if str(obj.get("type", "")).lower() == "rect"
                    ]

                    added = [
                        {
                            "field_id": f"manual-{uuid.uuid4().hex[:8]}",
                            "field_type": "manual",
                            "box": map_preview_rect(
                                obj["left"],
                                obj["top"],
                                obj["width"],
                                obj["height"],
                                display_w,
                                display_h,
                                width,
                                height
                            )
                        }
                        for obj in shapes
                    ]

                    if added:

                        doc["manual"] = review_fields(
                            doc["image_bytes"],
                            doc.get("manual", []) + added
                        )

                        doc["approval"] = None
                        st.rerun()

            except ImportError:

                st.error("Manual region selection is currently unavailable.")

            if doc.get("manual"):

                st.markdown("**Selected regions**")

                for region in list(doc["manual"]):

                    row_a, row_b = st.columns([3, 0.55])

                    row_a.caption(
                        f"Manual region · {region['box']}"
                    )

                    if row_b.button(
                        "Remove",
                        key=f"remove_{region['field_id']}"
                    ):

                        doc["manual"].remove(region)
                        doc["approval"] = None
                        st.rerun()

        with controls_panel:

            st.markdown(
                "<div class='sc-section-heading'>"
                "<span>COPY CONTROLS</span>"
                "<span>Recipient-specific</span>"
                "</div>",
                unsafe_allow_html=True
            )

            doc["recipient"] = st.text_input(
                "Recipient",
                doc["recipient"],
                key=f"prep_recipient_{doc['document_id']}"
            )

            doc["purpose"] = st.selectbox(
                "Purpose",
                ALLOWED_PURPOSES,
                index=ALLOWED_PURPOSES.index(doc["purpose"]),
                key=f"prep_purpose_{doc['document_id']}"
            )

            requested_fields = st.multiselect(
                "Suggested fields to review",
                ["aadhaar", "pan", "phone", "dob", "email", "address"],
                default=doc["selected_fields"],
                key=f"fields_{doc['document_id']}"
            )

            if requested_fields != doc["selected_fields"]:

                doc["selected_fields"] = list(requested_fields)

            if requested_fields:

                st.markdown(
                    "<div class='sc-section-heading'>"
                    "<span>SELECTED FOR REVIEW</span>"
                    "</div>",
                    unsafe_allow_html=True
                )

                st.write(" · ".join(requested_fields))

            if doc.get("detection_source") == "sample":

                st.caption(
                    "Showing sample suggestions. Run automatic detection "
                    "to identify fields in your document."
                )

            elif doc.get("detection_source") == "m2":

                st.caption(
                    "Automatic field detection completed. Review the suggestions below."
                )

            elif not doc["detections"]:

                st.info(
                    "No field suggestions available. Run automatic detection to continue."
                )

            try:

                from processing.ocr import extract_text
                from processing.privacy_rules import detect_sensitive_fields
                from integrations import process_recipient_copy

                if st.button(
                    "Detect sensitive fields",
                    key=f"load_m2_{doc['document_id']}"
                ):

                    doc["ocr_data"] = extract_text(
                        doc["image_bytes"]
                    )

                    doc["detections"] = detect_sensitive_fields(
                        doc["ocr_data"]
                    )

                    doc["detection_source"] = "m2"

                    st.success("Automatic field detection completed.")

                types = list(
                    dict.fromkeys(
                        field.get("field_type")
                        for field in doc["detections"]
                        if isinstance(field, dict) and field.get("field_type")
                    )
                )

                selected_fields = st.multiselect(
                    "Detected fields to include",
                    types,
                    default=[
                        name
                        for name in types
                        if name in doc["selected_fields"]
                    ],
                    key=f"confirmed_detected_{doc['document_id']}"
                )

                confirmed = [
                    field
                    for field in doc["detections"]
                    if field.get("field_type") in selected_fields
                ] + doc.get("manual", [])

                st.caption(
                    "Each preparation creates a new copy. "
                    "Existing recipient copies remain unchanged."
                )

                if st.button(
                    "Prepare recipient copy",
                    type="primary",
                    key=f"process_{doc['document_id']}"
                ):

                    if not doc["recipient"].strip():

                        st.error(
                            "Enter a recipient name before preparing a copy."
                        )

                    else:

                        with st.spinner("Preparing a new protected copy…"):

                            copy_id = generate_copy_id()

                            final_png = process_recipient_copy(
                                doc["image_bytes"],
                                doc["recipient"],
                                doc["purpose"],
                                confirmed,
                                copy_id
                            )

                            draft = make_recipient_draft(
                                copy_id,
                                doc["recipient"],
                                doc["purpose"],
                                list(selected_fields) + [
                                    "manual"
                                    for _ in doc.get("manual", [])
                                ],
                                doc.get("manual", []),
                                final_png,
                                [
                                    field["field_type"]
                                    for field in confirmed
                                    if field["field_type"] != "manual"
                                ],
                                None
                            )

                            doc.setdefault("drafts", []).append(draft)

                        st.toast(
                            f"Prepared copy for {doc['recipient']}.",
                            icon="✅"
                        )

            except ImportError:

                st.info(
                    "Document processing is currently unavailable. "
                    "Sample suggestions do not confirm that information has been hidden."
                )

            except Exception as exc:

                st.error(
                    "Unable to process this document. Please check the image and try again."
                )

        if doc.get("drafts"):

            st.markdown(
                "<div class='sc-section-heading'>"
                "<span>PREPARED COPIES</span>"
                "<span>Independent recipient versions</span>"
                "</div>",
                unsafe_allow_html=True
            )

            for item in reversed(doc["drafts"]):

                with st.container(border=True):

                    row_a, row_b, row_c = st.columns(
                        [2, 1, 0.8],
                        vertical_alignment="center"
                    )

                    row_a.markdown(
                        f"**{item['recipient']}** · {item['purpose']}"
                    )

                    row_a.caption(item["copy_id"])

                    row_b.caption(
                        "Issued"
                        if item.get("issued")
                        else "Awaiting review"
                    )

                    row_c.button(
                        "Review copy →",
                        key=f"review_{item['copy_id']}",
                        on_click=open_review,
                        args=(item["copy_id"],)
                    )


# ============================================================
# REVIEW AND APPROVE
# ============================================================

elif page == "Review and Approve":

    page_heading(
        "FINAL REVIEW",
        "Review the protected copy",
        "Compare the original and protected images before approving the sharing terms."
    )

    drafts = [
        (d, x)
        for d in state.docs
        for x in d.get("drafts", [])
        if not x.get("issued")
    ]

    if not drafts:

        st.info("Prepare a protected copy first.")

    else:

        labels = [
            f"{x['recipient']} · {x['copy_id']} · "
            f"{'Rejected' if x.get('rejected') else 'Awaiting review'}"
            for _, x in drafts
        ]

        selected_copy = state.get("selected_copy_id")

        selected_index = next(
            (
                i
                for i, (_, item) in enumerate(drafts)
                if item["copy_id"] == selected_copy
            ),
            0
        )

        doc, draft = drafts[
            st.selectbox(
                "Recipient copy",
                range(len(drafts)),
                index=selected_index,
                format_func=lambda n: labels[n],
                key="review_copy_picker"
            )
        ]

        preview_panel, review_panel = st.columns(
            [1.25, 0.85],
            gap="large"
        )

        with preview_panel:

            st.markdown(
                "<div class='sc-section-heading'>"
                "<span>IMAGE COMPARISON</span>"
                "<span>Source stays private</span>"
                "</div>",
                unsafe_allow_html=True
            )

            original_tab, protected_tab = st.tabs(
                ["Original source", "Protected copy"]
            )

            with original_tab:

                st.image(
                    doc["image_bytes"],
                    caption="Original document · never sent to the recipient",
                    use_container_width=True
                )

            with protected_tab:

                st.image(
                    draft["processed_png"],
                    caption="This is the exact image you are approving.",
                    use_container_width=True
                )

            st.markdown(
                "<div class='sc-review-note'>"
                "Inspect the entire protected image at a readable zoom. "
                "Verify that all sensitive information is hidden before approving."
                "</div>",
                unsafe_allow_html=True
            )

        with review_panel:

            st.markdown(
                "<div class='sc-section-heading'>"
                "<span>RECIPIENT COPY</span>"
                "</div>",
                unsafe_allow_html=True
            )

            st.markdown(f"**Copy ID**  `{draft['copy_id']}`")

            recipient = st.text_input(
                "Recipient",
                draft["recipient"],
                key=f"recipient_{draft['copy_id']}"
            )

            purpose = st.selectbox(
                "Purpose",
                ALLOWED_PURPOSES,
                index=ALLOWED_PURPOSES.index(draft["purpose"]),
                key=f"purpose_{draft['copy_id']}"
            )

            expiry_options = {
                "1 minute": 1 / 60,
                "5 minutes": 5 / 60,
                "15 minutes": 15 / 60,
                "30 minutes": 30 / 60,
                "1 hour": 1,
                "6 hours": 6,
                "24 hours": 24,
                "72 hours": 72
            }

            expiry_label = st.selectbox(
                "Link expiry",
                list(expiry_options.keys()),
                index=6,
                key=f"expiry_{draft['copy_id']}"
            )

            expiry_hours = expiry_options[expiry_label]

            max_views = st.number_input(
                "Maximum views",
                1,
                100,
                3,
                key=f"views_{draft['copy_id']}"
            )

            if recipient != draft["recipient"] or purpose != draft["purpose"]:

                draft["approval"] = None
                draft["invalidated"] = True

                st.warning(
                    "The recipient or purpose has changed. "
                    "Return to Prepare Document to create a new watermarked copy."
                )

            if draft.get("invalidated"):

                st.info(
                    "This copy cannot be approved because the watermark "
                    "no longer matches the recipient details."
                )

            else:

                expiry_state = draft.setdefault("expiry_state", {})

                previous_hours = expiry_state.get("hours")

                expires = stable_expiry(
                    expiry_state,
                    expiry_hours
                )

                if previous_hours is not None and previous_hours != expiry_hours:

                    draft["approval"] = None

                terms = {
                    "recipient": recipient,
                    "purpose": purpose,
                    "fields": draft["fields"],
                    "manual": draft["manual"],
                    "copy_id": draft["copy_id"],
                    "expires_at": expires,
                    "max_views": max_views
                }

                st.caption(f"Link expires at {expires} UTC")

                st.markdown("**Requested fields**")

                st.write(
                    " · ".join(draft["fields"])
                    if draft["fields"]
                    else "No fields selected"
                )

                st.markdown("**Confirmed masked fields**")

                st.write(
                    " · ".join(draft["confirmed_masked_fields"])
                    if draft["confirmed_masked_fields"]
                    else "None confirmed"
                )

                show_exposure(draft.get("stats"))

                review_signature = draft_fingerprint(
                    draft["processed_png"],
                    terms
                )

                if draft.get("review_signature") != review_signature:

                    if draft.get("review_signature") is not None:

                        draft["approval"] = None

                        state[
                            f"confirm_review_{draft['copy_id']}"
                        ] = False

                        state[
                            f"confirm_issue_{draft['copy_id']}"
                        ] = False

                    draft["review_signature"] = review_signature

                approved_now = bool(
                    draft.get("approval")
                    and is_approved(
                        draft["approval"],
                        draft["processed_png"],
                        terms
                    )
                )

                if approved_now:

                    st.success("Approved · image and sharing terms confirmed")

                elif draft.get("approval"):

                    st.warning(
                        "Approval has been reset because the image "
                        "or sharing terms changed."
                    )

                confirm_review = st.checkbox(
                    "I reviewed the protected image and recipient details.",
                    key=f"confirm_review_{draft['copy_id']}"
                )

                if st.button(
                    "Approve this exact copy",
                    key=f"approve_{draft['copy_id']}",
                    type="primary",
                    disabled=not confirm_review or draft.get("rejected", False)
                ):

                    draft["approval"] = approve_draft(
                        draft["processed_png"],
                        terms
                    )

                    st.toast(
                        "This exact copy is approved.",
                        icon="✅"
                    )

                    st.rerun()

                confirm_reject = st.checkbox(
                    "Confirm rejecting this copy",
                    key=f"confirm_reject_copy_{draft['copy_id']}"
                )

                if st.button(
                    "Reject copy",
                    key=f"reject_{draft['copy_id']}",
                    disabled=not confirm_reject
                ):

                    draft["approval"] = reject_draft(
                        draft["processed_png"],
                        terms
                    )

                    draft["rejected"] = True

                    st.toast("Copy rejected. It cannot be shared.")

                    st.rerun()

                if draft.get("rejected"):

                    st.warning(
                        "This copy was rejected and cannot be shared."
                    )

                    if st.button(
                        "Reopen review",
                        key=f"reopen_{draft['copy_id']}"
                    ):

                        draft["rejected"] = False
                        draft["approval"] = None
                        st.rerun()

                confirm_issue = st.checkbox(
                    "Confirm issue of this private link",
                    key=f"confirm_issue_{draft['copy_id']}"
                )

                if (
                    approved_now
                    and not draft.get("rejected")
                    and confirm_issue
                    and st.button(
                        "Store approved PNG and issue link",
                        key=f"share_{draft['copy_id']}",
                        type="primary"
                    )
                ):

                    key = None
                    payload = None

                    try:

                        with st.spinner(
                            "Saving your protected copy and creating a private link…"
                        ):

                            key = upload_to_s3(
                                draft["processed_png"],
                                owner_id,
                                draft["copy_id"]
                            )

                            payload = make_share_data(
                                doc["document_id"],
                                draft["copy_id"],
                                recipient,
                                purpose,
                                key,
                                draft["confirmed_masked_fields"],
                                expires,
                                max_views
                            )

                            url = create_share(payload)

                        state.copies.append({
                            **payload,
                            "url": url
                        })

                        draft["issued"] = True

                        st.success(
                            "Private link created successfully. "
                            "Copy the link before ending this session."
                        )

                        st.code(url, language=None)

                    except Exception as exc:

                        if key and payload:

                            status = confirm_uncommitted(payload)

                            if status is True:

                                delete_from_s3(key)

                            elif status is None:

                                st.error(
                                    "Sharing status could not be confirmed. "
                                    "The protected copy has been preserved."
                                )

                        elif key:

                            st.warning(
                                "The protected copy has been preserved because "
                                "its sharing status could not be verified."
                            )

                        st.error(
                            "Unable to complete sharing. "
                            "Check My Shared Documents before trying again."
                        )


# ============================================================
# MY SHARED DOCUMENTS
# ============================================================

elif page == "My Shared Documents":

    page_heading(
        "SHARED COPIES",
        "My shared documents",
        "Manage your protected copies, review sharing details and control recipient access."
    )

    local_by_id = {
        cp["copy_id"]: cp
        for cp in state.copies
    }

    try:

        from backend.database import get_all_shares
        from backend.sharing import revoke_share
        from backend.access_control import get_share_status, utc_now

        persisted = get_all_shares(owner_id)

        st.caption(
            "View your sharing history and manage access permissions."
        )

    except Exception:

        persisted = []
        revoke_share = None
        get_share_status = None

        st.warning(
            "Sharing history is temporarily unavailable. "
            "Links created during this session are still displayed. "
            "Please try again later to check their status or revoke access."
        )

    records = {
        record["copy_id"]: record
        for record in persisted
    }

    for copy_id in reversed(
        list(
            dict.fromkeys([
                *records.keys(),
                *local_by_id.keys()
            ])
        )
    ):

        record = records.get(
            copy_id,
            local_by_id.get(copy_id, {})
        )

        local = local_by_id.get(copy_id, {})

        with st.container(border=True):

            left, right = st.columns([4, 1])

            left.markdown(
                f"**{record.get('recipient_name', local.get('recipient_name', 'Recipient'))}**"
                f" · {record.get('purpose', local.get('purpose', ''))}"
            )

            left.caption(
                f"Copy {copy_id} · "
                f"Expires {record.get('expires_at', local.get('expires_at', 'Unavailable'))} · "
                f"Maximum {record.get('max_views', local.get('max_views', '—'))} views"
            )

            status = (
                get_share_status(record, utc_now())
                if get_share_status and copy_id in records
                else (
                    "ACTIVE · SESSION"
                    if local
                    else "UNAVAILABLE"
                )
            )

            right.markdown(
                f"<span class='sc-status'>{status}</span>"
                if status.startswith("ACTIVE")
                else f"<span class='sc-status-muted'>{status}</span>",
                unsafe_allow_html=True
            )

            if local.get("url"):

                st.caption(
                    "Private link · available only during this session"
                )

                st.code(
                    local["url"],
                    language=None
                )

                st.link_button(
                    "Open private share",
                    local["url"]
                )

            elif copy_id in records:

                st.caption(
                    "For security, private links are only displayed "
                    "during the session in which they were created."
                )

            masked = record.get(
                "masked_fields",
                local.get("masked_fields", [])
            )

            st.caption(
                "Confirmed masked fields: "
                + (
                    ", ".join(masked)
                    if masked
                    else "None confirmed or unavailable"
                )
            )

        if copy_id in records:

            from backend.sharing import get_owner_protected_copy

            if st.button(
                "👁 View Protected Copy",
                key=f"preview_{copy_id}"
            ):

                try:

                    with st.spinner("Loading protected document..."):

                        protected_png = get_owner_protected_copy(
                            owner_id,
                            copy_id
                        )

                    st.image(
                        protected_png,
                        caption="Protected recipient copy",
                        width="stretch"
                    )

                    st.caption(
                        "Owner preview does not consume recipient views."
                    )

                except PermissionError:

                    st.error(
                        "You do not have access to this document."
                    )

                except Exception:

                    st.error(
                        "Unable to load the protected document."
                    )

        if (
            copy_id in records
            and status == "ACTIVE"
            and revoke_share
        ):

            if st.checkbox(
                "Confirm revocation",
                key=f"confirm_revoke_{copy_id}"
            ):

                if st.button(
                    "Revoke access",
                    key=f"revoke_{copy_id}"
                ):

                    try:

                        if revoke_share(owner_id, copy_id):

                            st.success("Share access revoked.")
                            st.rerun()

                        else:

                            st.error(
                                "SafeCopy could not confirm that access was revoked."
                            )

                    except Exception:

                        st.error(
                            "Unable to revoke access right now. "
                            "Please check the current sharing status and try again."
                        )

    if not records and not local_by_id:

        st.info(
            "No shared copies yet. Your shared documents will appear here."
        )


# ============================================================
# OWNER DASHBOARD
# ============================================================

elif page == "Owner Dashboard":

    page_heading(
        "OWNER INSIGHTS",
        "Owner dashboard",
        "Monitor your document activity, sharing history and security alerts."
    )

    try:

        show_dashboard(owner_id)

    except IntegrationUnavailable as e:

        st.warning(
            "Your dashboard is temporarily unavailable. Please try again later."
        )