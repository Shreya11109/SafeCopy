**SafeCopy**

Share your ID without sharing all of it.

Most of the time, the people asking for your ID card need only a couple of details from it. A PG owner wants your name and photo, not your date of birth or full address. SafeCopy lets you hide the parts they don't need, mark each copy with who it's for, and take the link back whenever you want.

Built for Winter Hacks 2026. Please use fictional documents only.


**What it does**

You sign in, upload an ID, and SafeCopy suggests which details to hide, like your date of birth, phone number or address. You can also draw boxes over anything it missed. The hidden parts are permanently blacked out, and each copy gets a watermark with the recipient's name, the purpose and a unique copy ID, so if it leaks you know where it came from.

Every recipient gets their own private link with an expiry time and a view limit. Opening the link doesn't use up a view, only pressing Reveal does. You can revoke any link at any time, and the other links keep working.

The dashboard shows who viewed what and when, flags unusual activity, and lets you download a receipt for each share.


**Built with**

Python and Streamlit, Amazon Cognito for sign-in, Tesseract, OpenCV and Pillow for reading and editing images, Amazon S3 for storing the approved copies, and DynamoDB for links and access history.


**Running it locally**

You'll need Python 3.11 or newer, Tesseract OCR, and access to the team's AWS setup in the Sydney region.

```
git clone https://github.com/Shreya11109/SafeCopy.git
cd SafeCopy
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env` with the S3 bucket name and table names, and add the Cognito sign-in details to `.streamlit/secrets.toml`. Neither file should ever be committed. Then sign in to AWS, create the tables once, and start the app:

```
aws login --profile safecopy
python -m scripts.create_tables
streamlit run app.py
```

Open http://localhost:8501 and sign in.

To run the tests, which use a simulated AWS and need no account:

```
pip install "moto[dynamodb]"
python -m pytest
```


**How we kept it safe**

The original upload never leaves your session. Only the approved, masked copy is stored, in a private S3 bucket.

Share links contain a random token, and we store only a hash of it, so even someone with database access can't rebuild a link.

Every reveal is checked on the server for the token, revocation, expiry and remaining views. The view count updates in a single step, so two people can't both use the last view.


**What it can't do**

Revoking a link stops future views, but it can't undo a screenshot someone already took. OCR can miss things, so always check the final copy before approving it. And anyone who has a link can use it until it expires, runs out or is revoked.


**Team**

M1: upload, preview and storage  
M2: text detection, masking and watermarking  
M3: sign-in, sharing links and access control  
M4: dashboard and deployment

The shared function names and data formats are in `DATA_CONTRACT.md`.
