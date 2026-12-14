<img src="assets/truverion-logo.svg" alt="Truverion" width="240">

# Face Identification for Linux

Enroll face images in a persistent gallery and search for ranked candidates in a 1:N workflow.

## Download the demo

**[Truverion-Face-Identification-Demo.zip](https://drive.google.com/file/d/1Lx8XPdmR2ZE8A4GQzOGQ11_yU3cQlr_H/view?usp=sharing)**

Extract the ZIP and follow the setup steps below for Linux.

[Platform guide](https://docs.truverion.tech/build-a-workflow/implement-1-n-face-identification) · [Requirements](#requirements) · [Setup](#setup) · [Walkthrough](#walkthrough) · [Support](#contact--support)

## Features

- Streamlit interface for trying the workflow with sample inputs.
- FastAPI service with interactive documentation and a health endpoint.
- Native SDK setup and hardware ID lookup for offline licensing.

## Requirements

- Ubuntu 22.04 x86-64, sudo access for installation, and network access for system and Python packages.
- Matching native SDK files and a license valid for the target machine.
- PostgreSQL with pgvector for the saved gallery.

## Setup

### Add the native SDK

Extract the demo ZIP. From the extracted project folder, add the matching `engine/` and `dependency/` directories. Use the updated Face Recognition SDK. Copy its `engine/` and `dependency/` directories or set `TRUVERION_SDK_ROOT` to the directory containing them before installation and launch.

### Install and activate

```bash
chmod +x install.sh run_all.sh
./install.sh
./run_all.sh --hwid
```

Run the installer as your regular user with sudo available. It creates a project-local `.venv`. Create that environment on the destination device if you move the demo to a new machine.

Use the hardware ID to request an offline license, then save the issued `license.txt` beside `run_all.sh`. Truverion provides offline licenses for Linux demos. `-h` is also accepted. Run `./run_all.sh --check-sdk` to verify loading and activation.

### Configure the saved gallery

Use PostgreSQL with pgvector. After installing matching server and extension packages, start PostgreSQL and run the following as your regular Ubuntu user. Skip role or database creation if those objects already exist.

```bash
sudo -u postgres createuser "$(id -un)"
sudo -u postgres createdb --owner="$(id -un)" truverion
sudo -u postgres psql --dbname=truverion --set=ON_ERROR_STOP=1 -c 'CREATE EXTENSION IF NOT EXISTS vector;'
psql --dbname=truverion --set=ON_ERROR_STOP=1 --file=database/schema.sql
```

The default connection uses the local Unix socket and the current Linux user. Set `TRUVERION_DATABASE_URL` for a different connection. See the ZIP README for PostgreSQL installation and existing-gallery migration details.

## Sample application

| Mode | Command | Open locally |
| --- | --- | --- |
| Streamlit | `./run_all.sh -s` | [localhost:8501](http://127.0.0.1:8501) |
| FastAPI | `./run_all.sh -f` | [localhost:8000/docs](http://127.0.0.1:8000/docs) |

Run `./run_all.sh` to start both services. The entry points are `streamlit/app.py` and `fastapi/app.py`.

Enroll reference photos, then submit a probe photo to search the saved gallery. Use `GET /api/gallery` to list entries, `POST /api/gallery` to enroll, and `POST /api/search` to search.

### Walkthrough

[Follow the 1:N Face Identification walkthrough](https://docs.truverion.tech/build-a-workflow/implement-1-n-face-identification).

## Troubleshooting

- **Python cannot start after moving the demo.** Move the copied `.venv` aside and run `./install.sh` in the extracted project on the destination machine.
- **SDK activation fails.** Confirm the license matches the target device and that `license.txt` is beside `run_all.sh`.
- **Native SDK fails to load.** If OpenVINO reports `file too short` or a library is missing, re-extract the matching SDK on Linux so symbolic links are preserved, then rerun the installer.

## Contact & Support

### 📘 Truverion Product Documentation

<p>
  <a href="https://docs.truverion.tech/build-a-workflow/implement-1-n-face-identification"><img src="assets/readme/product-documentation.svg" width="64" height="64" alt="Open the Truverion GitBook guide"></a>
</p>

### 🌐 Visit [Truverion](https://truverion.tech)

<p>
  <a href="https://truverion.tech"><img src="assets/contact/website-circle.svg" width="32" height="32" alt="Truverion Website"></a>
  &ensp;
  <a href="https://www.linkedin.com/company/truverion"><img src="assets/contact/linkedin-circle.svg" width="32" height="32" alt="Truverion LinkedIn"></a>
  &ensp;
  <a href="https://www.facebook.com/share/1FbpXN8z6x/"><img src="assets/contact/facebook-circle.svg" width="32" height="32" alt="Truverion Facebook"></a>
  &ensp;
  <a href="https://x.com/Truverion"><img src="assets/contact/x-circle.svg" width="32" height="32" alt="Truverion X"></a>
</p>

### ✉️ Contact us

Contact Truverion for SDK access, offline licensing, or Linux deployment support.

<p>
  <a href="mailto:contact@truverion.tech"><img src="https://img.shields.io/static/v1?label=Email&amp;message=contact%40truverion.tech&amp;logo=maildotru&amp;style=flat&amp;labelColor=343840&amp;color=17658F&amp;logoColor=white" height="20" alt="Email: contact@truverion.tech"></a>
  &ensp;
  <a href="https://wa.me/17062541372"><img src="https://img.shields.io/static/v1?label=WhatsApp&amp;message=%2B1%20%28706%29%20254-1372&amp;logo=whatsapp&amp;style=flat&amp;labelColor=343840&amp;color=17658F&amp;logoColor=white" height="20" alt="WhatsApp: +1 (706) 254-1372"></a>
  &ensp;
  <a href="https://t.me/truverion"><img src="https://img.shields.io/static/v1?label=Telegram&amp;message=%40truverion&amp;logo=telegram&amp;style=flat&amp;labelColor=343840&amp;color=17658F&amp;logoColor=white" height="20" alt="Telegram: @truverion"></a>
</p>

[Support request guide](https://docs.truverion.tech/resources-and-support/contact-and-support)
