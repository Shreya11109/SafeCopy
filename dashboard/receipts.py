import streamlit as st

from datetime import datetime, timezone, timedelta
from backend.access_control import get_share_status

IST = timezone(timedelta(hours=5, minutes=30))


# ==========================================
# 1. Format timestamp
# ==========================================

def format_timestamp(timestamp):

    utc_time = datetime.fromisoformat(timestamp)

    local_time = utc_time.astimezone(IST)

    return local_time.strftime(
        "%d %B %Y, %I:%M:%S %p IST"
    )


# ==========================================
# 2. Generate Sharing Receipt
# ==========================================

def generate_receipt(share_data):

    now_utc = datetime.now(timezone.utc)

    status = get_share_status(
        share_data,
        now_utc
    )

    masked_fields = "\n".join(
        f"- {field.replace('_', ' ').title()}"
        for field in share_data["masked_fields"]
    )

    if not masked_fields:
        masked_fields = "No fields masked"

    created_at = format_timestamp(
        share_data["created_at"]
    )

    expires_at = format_timestamp(
        share_data["expires_at"]
    )

    generated_at = format_timestamp(
        now_utc.isoformat()
    )

    receipt = f"""
==================================================
                    SAFECOPY
           DOCUMENT SHARING RECEIPT
==================================================

DOCUMENT DETAILS
--------------------------------------------------

Document ID     : {share_data['document_id']}
Copy ID         : {share_data['copy_id']}
Recipient       : {share_data['recipient_name']}
Purpose         : {share_data['purpose']}

SHARING DETAILS
--------------------------------------------------

Shared On       : {created_at}
Expires On      : {expires_at}
Maximum Views   : {share_data['max_views']}
Current Views   : {share_data['view_count']}
Current Status  : {status}

PROTECTED INFORMATION
--------------------------------------------------

{masked_fields}

==================================================

Receipt Generated On:
{generated_at}

This receipt summarizes sharing activity
and does not grant access to the document.

==================================================
              SafeCopy | Privacy First
==================================================
"""

    return receipt.encode("utf-8")


# ==========================================
# 3. Receipt Download Interface
# ==========================================

def show_receipts(user_shares):

    st.subheader("🧾 Sharing Receipts")

    st.caption(
        "Download a record of your document sharing activity."
    )

    if not user_shares:

        st.info("No sharing receipts available.")
        return

    share_options = {
        share["copy_id"]: share
        for share in user_shares
    }

    selected_copy = st.selectbox(
        "Select a document copy",
        options=list(share_options.keys()),
        format_func=lambda copy_id: (
            f"{copy_id} — "
            f"{share_options[copy_id]['recipient_name']}"
        ),
        key="receipt_selector"
    )

    selected_share = share_options[selected_copy]

    receipt_data = generate_receipt(selected_share)

    with st.expander("Preview Receipt"):

        st.code(
            receipt_data.decode("utf-8"),
            language="text"
        )

    st.download_button(
        label="⬇️ Download Receipt",
        data=receipt_data,
        file_name=f"SafeCopy_{selected_copy}.txt",
        mime="text/plain",
        type="primary"
    )