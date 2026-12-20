

# 🔐 SafeCopy

### Share with confidence. Stay in control.

**A privacy-first document sharing platform powered by AWS.**

![Python](https://img.shields.io/badge/Python-3.14-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-232F3E?style=for-the-badge&logo=amazonwebservices&logoColor=white)
![Amazon S3](https://img.shields.io/badge/Amazon_S3-569A31?style=for-the-badge)
![DynamoDB](https://img.shields.io/badge/DynamoDB-4053D6?style=for-the-badge)
![Cognito](https://img.shields.io/badge/Amazon_Cognito-DD344C?style=for-the-badge)
![OCR](https://img.shields.io/badge/Tesseract-OCR-4285F4?style=for-the-badge)

🏆 **Built for AWS Winter Hacks 2026 — WeMakeDevs**

---

## 📌 Overview

SafeCopy is a privacy-first document sharing platform that enables individuals to share sensitive documents while retaining control over their personal information.

It combines optical character recognition, sensitive information detection, document masking, recipient-specific watermarking, time-limited access, and security monitoring into a single application.

SafeCopy helps users share only the information necessary for a specific purpose while reducing unnecessary exposure of personal data.

---

## 🚨 The Problem

Imagine sharing your identity document with a paying guest accommodation provider, recruiter, or educational institution.

Along with the required information, you may unintentionally expose your:

- Aadhaar number
- PAN number
- Residential address
- Date of birth
- Phone number
- Email address

Once a conventional document is shared, the owner has limited control over its distribution, reuse, or future accessibility.

This creates several privacy and security concerns.

- Unnecessary exposure of sensitive information
- Unauthorized document redistribution
- Identity misuse and impersonation risks
- Unlimited document accessibility
- Lack of visibility into document access
- Inability to revoke previously granted access

---

## 💡 Our Solution

SafeCopy introduces a controlled document-sharing workflow where users can prepare, review, protect, share, monitor, and revoke access to their documents.

Users can:

- Detect potentially sensitive information.
- Mask unnecessary personal details.
- Generate recipient-specific protected copies.
- Configure expiration times and view limits.
- Share documents through private access links.
- Monitor document activity.
- Identify suspicious access patterns.
- Revoke future access whenever required.

### Our Core Principle

> Share only what's necessary, with the right people, for the right amount of time.

---

## ✨ Key Features

### 🔑 1. Authentication and Multi-User Isolation

Powered by Amazon Cognito.

- User registration and sign-in
- Email verification
- Unique user identities
- Owner-specific document access
- Session timeout handling
- Logout functionality
- Isolated user dashboards
- Identity and token validation

Each authenticated user has an independent workspace and can manage their own document-sharing records.

### 🔍 2. OCR and Sensitive Information Detection

SafeCopy uses Tesseract OCR and pattern-based detection to identify potentially sensitive information within uploaded documents.

Supported detection categories include:

- Aadhaar numbers
- PAN numbers
- Phone numbers
- Email addresses
- Dates of birth
- Residential addresses

Users can review detected fields before applying protection.

### 🛡️ 3. Automatic and Manual Masking

Users can selectively conceal sensitive information using:

- OCR-based field suggestions
- Selective field masking
- Manual rectangular masking
- Image-based redaction
- Protected document previews
- Privacy exposure statistics

Manual masking provides additional control when automated detection misses sensitive regions.

### 💧 4. Recipient-Specific Watermarking

Each protected copy can include a personalized watermark containing contextual information such as:

- Recipient name
- Purpose of sharing
- Unique copy identifier

This helps discourage unauthorized redistribution and provides context about the intended use of the document.

### ✅ 5. Document Review and Approval

Before sharing a document, users can:

- Compare the original and protected images.
- Review confirmed masked fields.
- Inspect the generated watermark.
- Verify recipient information.
- Review sharing restrictions.
- Explicitly approve the protected copy.

Approval is associated with the reviewed document and its sharing terms.

### 🔗 6. Controlled Document Sharing

SafeCopy generates unique, token-based sharing links for protected documents.

Users can configure:

| Access Control | Available Options |
|---|---|
| Link expiration | 1, 5, 15 or 30 minutes |
| Extended expiration | 1, 6, 24 or 72 hours |
| Maximum views | Configurable |
| Recipient name | Customizable |
| Sharing purpose | Purpose-specific |
| Access revocation | Supported |

Recipients can access protected documents without creating a SafeCopy account.

### 👁️ 7. Owner Document Preview

Document owners can preview their previously generated protected copies directly from their workspace.

Owner previews do not consume recipient views, allowing users to inspect shared documents without affecting the configured access limits.

### 📊 8. Owner Dashboard and Analytics

The dashboard provides an overview of document-sharing activity.

Available metrics include:

- Total shared copies
- Active links
- Total document views
- Expired links
- Revoked links
- View limits reached
- Security alerts
- Document access history

The dashboard helps users understand how their protected documents are being accessed.

### 🚩 9. Security Alerts

SafeCopy uses rule-based activity monitoring to identify potentially suspicious document access patterns.

| Alert Type | Description |
|---|---|
| `RAPID_VIEWS` | Three or more successful views within 60 seconds |
| `ACCESS_EXPIRED` | Attempt to access an expired document |
| `ACCESS_REVOKED` | Attempt to access a revoked document |
| `LIMIT_REACHED` | Attempt to exceed the permitted view limit |

Security alerts help owners identify unusual activity and make informed decisions about revoking access.

### ⛔ 10. Access Revocation

Document owners can revoke access to a previously issued document.

Once revoked:

- Further reveal requests are blocked.
- The existing sharing link can no longer reveal the document.
- The document status is updated.
- Revocation activity is recorded.

### 🧾 11. Downloadable Sharing Receipts

Users can download sharing receipts for personal record-keeping and reference.

These receipts help maintain a documented history of document-sharing activity.

---

## ☁️ AWS Services Used

SafeCopy integrates three core AWS services to support authentication, private storage, and controlled document access.

### Amazon Cognito

**Purpose — Authentication and Identity Management**

Amazon Cognito manages user identities and authentication.

Implementation includes:

- User registration
- Email verification
- OpenID Connect authentication
- User identity validation
- Unique owner identification
- Multi-user isolation

### Amazon S3

**Purpose — Private Document Storage**

Amazon S3 stores approved, protected document copies.

Implementation includes:

- Private object storage
- Server-side encryption using AES-256
- Owner-specific storage paths
- Protected PNG storage
- Backend-controlled document retrieval

Storage structure:

```text
protected/
└── USER-<unique-user-id>/
    ├── COPY-<unique-copy-id>.png
    └── COPY-<unique-copy-id>.png
```

Recipients access documents through the SafeCopy application without receiving permanent S3 object URLs.

### Amazon DynamoDB

**Purpose — Sharing Metadata and Access Management**

Amazon DynamoDB stores document-sharing records and access events.

Implementation includes:

- Document ownership records
- Recipient information
- Hashed sharing tokens
- Expiration timestamps
- View limits and view counts
- Revocation status
- Access event logs
- Conditional updates
- Transaction-based view counting

SafeCopy uses DynamoDB transactions to update view counts and record successful access events together.

This helps prevent simultaneous requests from exceeding the configured view limit.

### DynamoDB Tables

| Table | Responsibility |
|---|---|
| `SafeCopyShares` | Document-sharing metadata and access restrictions |
| `SafeCopyEvents` | Document access events and activity history |

### AWS Integration Summary

| AWS Service | Role in SafeCopy |
|---|---|
| Amazon Cognito | Authentication and identity management |
| Amazon S3 | Encrypted private document storage |
| Amazon DynamoDB | Access control, metadata and event tracking |
| AWS IAM | Permissions for accessing AWS resources |
| Boto3 | Python SDK for AWS integration |

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[Document Owner] --> B[SafeCopy Streamlit Application]

    B --> C[Amazon Cognito]
    C --> D[Authenticated Workspace]

    D --> E[Document Upload]
    E --> F[Tesseract OCR]
    F --> G[Sensitive Information Detection]

    G --> H[Automatic and Manual Masking]
    H --> I[Recipient-Specific Watermarking]
    I --> J[Review and Approval]

    J --> K[(Amazon S3)]
    J --> L[(Amazon DynamoDB)]

    K --> M[Protected Document]
    L --> N[Sharing Rules and Access Records]

    O[Recipient] --> P[Private Sharing Link]
    P --> Q[Access Validation]

    Q --> L
    Q --> R{Access Allowed?}

    R -->|Yes| S[Reveal Protected Document]
    R -->|No| T[Access Denied]

    M --> S

    S --> U[Access Event Logging]
    T --> U

    U --> L
    L --> V[Owner Dashboard]

    V --> W[Security Alerts]
    V --> X[Analytics]
    V --> Y[Access Revocation]
    V --> Z[Sharing Receipts]
```

---

## 🔄 Application Workflow

### Document Owner

1. Register or sign in using Amazon Cognito.
2. Upload a PNG or JPEG document.
3. Review detected sensitive information.
4. Select fields to mask.
5. Apply additional manual masking if required.
6. Generate a recipient-specific protected copy.
7. Compare the original and protected documents.
8. Configure expiration time and maximum views.
9. Approve the protected copy.
10. Store the protected document in Amazon S3.
11. Generate a private sharing link.
12. Monitor activity through the dashboard.
13. Revoke access whenever necessary.

### Document Recipient

1. Open the private sharing link.
2. Review the recipient and sharing information.
3. Request access using the Reveal Document button.
4. SafeCopy validates the sharing token and access restrictions.
5. View the protected document if access is authorized.

---

## 🔒 Security and Privacy

SafeCopy incorporates multiple layers of protection throughout the document-sharing lifecycle.

| Security Mechanism | Purpose |
|---|---|
| Cognito authentication | Verify document owner identity |
| Owner-level authorization | Restrict cross-account document access |
| Sensitive field masking | Reduce unnecessary personal data exposure |
| Recipient watermarking | Discourage unauthorized redistribution |
| Private S3 storage | Prevent direct public object access |
| Server-side encryption | Protect stored document copies |
| Token hashing | Avoid storing raw sharing tokens in DynamoDB |
| Link expiration | Restrict the duration of document access |
| View limits | Restrict successful document reveals |
| Conditional transactions | Enforce consistent access restrictions |
| Access revocation | Block future document reveals |
| Activity logging | Maintain document access history |
| Session timeout | Reduce risks from inactive sessions |

### Access Validation

Before revealing a protected document, SafeCopy checks:

- Whether the sharing record exists.
- Whether the supplied token is valid.
- Whether access has been revoked.
- Whether the sharing link has expired.
- Whether the maximum view limit has been reached.

Only authorized reveal requests receive the protected document.

### Privacy Considerations

- OCR-based detection may occasionally miss sensitive information. Users should review the final protected document before sharing.
- Anyone possessing a valid sharing link may access the document within its configured restrictions.
- Watermarking discourages misuse but cannot completely prevent screenshots or redistribution.
- Revocation prevents future access through SafeCopy. It cannot remove copies that recipients have already saved.
- Previously issued private links are not recoverable from the database because sharing tokens are stored as hashes.

---

## 🛠️ Technology Stack

| Category | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Authentication | Amazon Cognito |
| Cloud Storage | Amazon S3 |
| Database | Amazon DynamoDB |
| AWS SDK | Boto3 |
| OCR Engine | Tesseract OCR |
| Image Processing | OpenCV, Pillow |
| Numerical Processing | NumPy |
| Data Analysis | Pandas |
| Data Visualization | Plotly |
| Manual Masking | Streamlit Drawable Canvas |
| Testing | Pytest |
| Version Control | Git and GitHub |

---

## 📁 Project Structure

```text
SafeCopy/
│
├── app.py
├── run_safecopy.py
├── integrations.py
│
├── backend/
│   ├── access_control.py
│   ├── auth.py
│   ├── cognito_auth.py
│   ├── database.py
│   ├── recipient.py
│   └── sharing.py
│
├── frontend/
│   ├── upload.py
│   ├── preview.py
│   ├── s3_storage.py
│   └── theme.py
│
├── processing/
│   ├── ocr.py
│   ├── masking.py
│   ├── privacy_rules.py
│   └── watermark.py
│
├── dashboard/
│   ├── dashboard.py
│   ├── analytics.py
│   ├── alerts.py
│   ├── charts.py
│   ├── receipts.py
│   └── mock_data.py
│
├── common/
│   ├── constants.py
│   ├── config.py
│   └── schemas.py
│
├── config/
│   └── settings.py
│
├── scripts/
│   ├── create_tables.py
│   └── hash_password.py
│
├── tests/
├── sample_data/
├── assets/
├── docs/
├── dev/
├── .streamlit/
│   └── config.toml
│
├── .env.example
├── .gitignore
├── DATA_CONTRACT.md
├── requirements.txt
├── requirements-dev.txt
├── packages.txt
└── README.md
```

---

## ⚙️ Installation and Local Setup

### Prerequisites

Ensure the following are installed:

- Python 3.14
- Git
- AWS CLI
- Tesseract OCR
- AWS account with appropriate permissions

### 1. Clone the Repository

```bash
git clone https://github.com/Shreya11109/SafeCopy.git
cd SafeCopy
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate on Windows Command Prompt:

```cmd
.venv\Scripts\activate.bat
```

Activate on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Activate on Linux or macOS:

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

Ensure Streamlit authentication dependencies are available.

```bash
python -m pip install "streamlit[auth]" "Authlib>=1.3.2"
```

### 4. Install Tesseract OCR

Install Tesseract OCR with English language support.

Installation guide: [Tesseract OCR Documentation](https://tesseract-ocr.github.io/tessdoc/Installation.html)

Verify installation:

```bash
tesseract --version
```

### 5. Configure AWS Credentials

Configure an authenticated AWS CLI profile named `safecopy` using your authorized AWS authentication method.

Verify the connection:

```bash
aws sts get-caller-identity --profile safecopy
```

The AWS identity must have appropriate permissions for the required S3 and DynamoDB resources.

### 6. Configure Environment Variables

Create a `.env` file using `.env.example` as a reference.

```env
AWS_PROFILE=safecopy
AWS_DEFAULT_REGION=ap-southeast-2

S3_BUCKET_NAME=your-private-bucket-name

DYNAMODB_SHARES_TABLE=SafeCopyShares
DYNAMODB_EVENTS_TABLE=SafeCopyEvents

APP_BASE_URL=http://localhost:8501

SAFECOPY_ALLOW_LOCAL_STORAGE=false
```

Replace the example values with your own AWS configuration.

### 7. Configure Amazon Cognito

Create an Amazon Cognito user pool and app client with the appropriate OpenID Connect configuration.

Enable the following OAuth scopes:

- `openid`
- `email`
- `profile`

Configure the authorization code flow.

#### Allowed Callback URL

```text
http://localhost:8501/oauth2callback
```

#### Allowed Sign-Out URL

```text
http://localhost:8501/
```

Create the following file:

```text
.streamlit/secrets.toml
```

Add your authentication configuration:

```toml
[auth]
redirect_uri = "http://localhost:8501/oauth2callback"
cookie_secret = "YOUR_RANDOM_COOKIE_SECRET"
client_id = "YOUR_COGNITO_CLIENT_ID"
client_secret = "YOUR_COGNITO_CLIENT_SECRET"
server_metadata_url = "https://cognito-idp.ap-southeast-2.amazonaws.com/YOUR_USER_POOL_ID/.well-known/openid-configuration"
```

Generate a random cookie secret using:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

When using a different Cognito user pool, update the expected issuer, Cognito domain, and app client configuration in `backend/cognito_auth.py` and `run_safecopy.py` accordingly.

> [!IMPORTANT]
> Never commit `.env`, `.streamlit/secrets.toml`, AWS credentials, client secrets, or private document links to GitHub.

### 8. Configure AWS Resources

Create a private Amazon S3 bucket with public access blocked.

For a new environment, initialize the DynamoDB tables using:

```bash
python -m scripts.create_tables
```

Skip table creation if the required tables already exist.

### 9. Run SafeCopy

```bash
python run_safecopy.py run app.py --server.port 8501
```

Open the application in your browser:

```text
http://localhost:8501
```

The custom launcher handles compatibility between Streamlit authentication and Amazon Cognito logout.

---

## 🧪 Testing and Validation

SafeCopy includes automated tests covering document processing, authentication, storage, sharing, and application behavior.

### Install Testing Dependencies

```bash
python -m pip install -r requirements-dev.txt
```

### Run All Tests

```bash
python -m pytest -q --tb=short
```

### Recorded Local Test Results

| Test Category | Result |
|---|---|
| Automated Tests | ✅ 124 Passed |
| Subtests | ✅ 52 Passed |
| Failed Tests | 0 |

### Tested Functionality

- Authentication and identity validation
- Multi-user account isolation
- Session timeout handling
- Document upload validation
- OCR processing
- Sensitive information detection
- Automatic and manual masking
- Watermark generation
- Protected document previews
- Amazon S3 storage operations
- Link expiration
- View limit enforcement
- Access revocation
- Sharing permissions
- Application UI regression tests
- Privacy boundary validation

### Manual End-to-End Validation

The application has also been tested locally with AWS integration for workflows including:

- User registration and login
- Switching between independent user accounts
- Creating protected document copies
- Generating private sharing links
- Recipient document access
- Owner document previews
- Link expiration
- Access revocation
- Dashboard activity monitoring

---

## 🎯 Real-World Use Cases

| Use Case | How SafeCopy Helps |
|---|---|
| PG and hostel verification | Share identity details while concealing unnecessary personal information |
| Recruitment | Share purpose-specific protected document copies |
| College admissions | Restrict access to academic and identity documents |
| Rental applications | Generate recipient-specific watermarked copies |
| Membership registration | Limit exposure of personal information |
| Temporary verification | Automatically expire access after a selected duration |

---

## 🌟 What Makes SafeCopy Different?

| Feature | Conventional File Sharing | SafeCopy |
|---|---|---|
| Sensitive information detection | Usually manual | OCR-assisted |
| Selective masking | Requires separate editing | Built in |
| Recipient-specific watermark | Usually unavailable | Supported |
| Document preview and approval | Limited | Supported |
| Configurable expiration | Platform-dependent | Supported |
| Maximum view restrictions | Platform-dependent | Supported |
| Access revocation | Platform-dependent | Supported |
| Suspicious activity monitoring | Often unavailable | Rule-based alerts |
| Sharing receipts | Often unavailable | Supported |
| Owner activity dashboard | Platform-dependent | Supported |

SafeCopy brings document preparation, privacy protection, controlled sharing, and activity monitoring into a single workflow.

---

## 🚀 Future Enhancements

- Multi-page PDF document support
- Multilingual OCR
- Recipient authentication using OTP
- Advanced sensitive information detection
- Real-time email and SMS security notifications
- Configurable document retention policies
- Automated storage cleanup
- Mobile-optimized document sharing
- Advanced anomaly detection
- Production cloud deployment with dedicated IAM permissions
- Integration with additional AWS security services

---

## 🌐 Deployment Status

The current implementation runs locally using Streamlit and integrates with live AWS services.

| Component | Status |
|---|---|
| Streamlit Application | ✅ Implemented |
| Amazon Cognito Authentication | ✅ Integrated |
| Amazon S3 Storage | ✅ Integrated locally |
| Amazon DynamoDB | ✅ Integrated locally |
| OCR and Document Processing | ✅ Implemented |
| Security and Access Control | ✅ Implemented |
| Analytics Dashboard | ✅ Implemented |
| Automated Testing | ✅ Passed |
| Full Cloud Deployment | Additional AWS runtime configuration required |

A hosted deployment requires appropriate AWS runtime credentials and corresponding Cognito callback and sign-out configuration.

---

## 👥 Team SafeCopy

Developed collaboratively for AWS Winter Hacks 2026.

| Module | Responsibility |
|---|---|
| Frontend and Storage | User interface, document upload, preview and Amazon S3 integration |
| Document Processing | OCR, sensitive field detection, masking and watermarking |
| Backend and Access Control | Authentication, sharing, DynamoDB and access validation |
| Dashboard and Integration | Analytics, security alerts, receipts, deployment preparation and system integration |

---

## 🏆 Hackathon

**AWS Winter Hacks 2026**

Organized by **WeMakeDevs**

- [Hackathon Website](https://www.wemakedevs.org/aws/winter)
- [GitHub Repository](https://github.com/Shreya11109/SafeCopy)

---

## 📚 Documentation and Resources

- [Project Data Contract](DATA_CONTRACT.md)
- [Backend Documentation](docs/M3.md)
- [Amazon Cognito](https://aws.amazon.com/cognito/)
- [Amazon S3](https://aws.amazon.com/s3/)
- [Amazon DynamoDB](https://aws.amazon.com/dynamodb/)
- [Boto3 Documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/index.html)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract)

---

## ❤️ Acknowledgements

We thank AWS, WeMakeDevs, and the open-source community for providing the technologies and resources that made SafeCopy possible.

---

<div align="center">

## 🔐 SafeCopy

### Your documents. Your privacy. Your control.

Built with Python, Streamlit and AWS.

**Share responsibly. Stay in control.**

⭐ If you find this project useful, consider starring the repository.

</div>
