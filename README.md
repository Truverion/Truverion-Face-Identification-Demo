<img src="assets/truverion-logo.svg" alt="Truverion" width="240">

# Truverion Face Identification SDK Demo

**Linux demo for 1:N face identification.** Enroll reference photos, search the saved gallery with a probe photo, and review ranked matches and similarity scores.

[📚 Developer documentation](https://docs.truverion.tech) · [✉️ SDK and licensing support](mailto:contact@truverion.tech)

[Quick start](#quick-start) · [API reference](#gallery-and-search-api)

## Download the demo

[Truverion-Face-Identification-Demo.zip](https://drive.google.com/file/d/1Lx8XPdmR2ZE8A4GQzOGQ11_yU3cQlr_H/view?usp=sharing)

## Demo options

| Demo | Use it to | Local address |
| :--- | :--- | :--- |
| 🖥️ **Streamlit** | Enroll and manage reference photos, then search the saved gallery. | [localhost:8501](http://127.0.0.1:8501) |
| 🔌 **FastAPI** | Enroll photos, manage gallery entries, or submit a probe image for ranked results. | [localhost:8000/docs](http://127.0.0.1:8000/docs) |

## Quick start

Clone the public demo repository and enter the project directory:

```bash
git clone https://github.com/Truverion/Truverion-Face-Identification-Demo.git
cd Truverion-Face-Identification-Demo
```

1. On Ubuntu 22.04 x86-64, obtain the Face Identification SDK engine from Truverion and extract its `engine/` and `dependency/` folders into the project root.
2. Follow the [installation and licensing steps](#set-up-on-ubuntu-2204-x86-64), then [configure PostgreSQL and pgvector](#set-up-native-postgresql-and-pgvector).
3. [Launch the demos](#launch) with `./run_all.sh`.

## Gallery workflow

Truverion's Linux demo enrolls face embeddings in a persistent PostgreSQL gallery using pgvector.
The Streamlit UI and FastAPI service share that database. A search extracts
one probe embedding, ranks candidates by exact cosine similarity,
and displays normalized scores using `(cosine + 1) / 2`. A score must exceed
the chosen threshold to count as a match.

Select up to 50 photos per enrollment batch (49 MiB combined), then click
**Enroll photos**. Each image must be at most 15 MiB and 20 megapixels.
PostgreSQL stores the embedding, name and a small preview. The gallery shows
24 photos per page. Use **Manage enrolled photos** to remove an entry.

Previous SQLite and Qdrant galleries remain in their existing storage.
Re-enroll the original photos in PostgreSQL to populate the new gallery.

## Set up on Ubuntu 22.04 x86-64

Obtain the Face Identification SDK engine archive from Truverion and extract the complete `engine/` and `dependency/` directories into the project root. The SDK adapter calls `engine.header.detect_face_api(image)` and interprets the 2048-byte template as 512 little-endian float32 values. Confirm these paths exist:

```text
engine/header.py
engine/librecognition_v6.so
engine/bin/
dependency/libimutils.so_for_ubuntu22
dependency/openvino/
```

Run the installer from the project directory. It installs Ubuntu runtime
packages and creates a Python virtual environment named `.venv`.

```bash
./install.sh
```

Place your authorized offline `license.txt` in the project root or set
`FR_LICENSE_KEY` for online activation before launching. SDK binaries,
dependencies from the SDK bundle, and license credentials are supplied separately.

### Set up native PostgreSQL and pgvector

Enable the [official PostgreSQL APT repository](https://www.postgresql.org/download/linux/ubuntu/)
for Ubuntu 22.04 if it is missing. Install matching server and extension
packages. This example uses PostgreSQL 16:

```bash
sudo apt update
sudo apt install postgresql-16 postgresql-16-pgvector
sudo systemctl enable --now postgresql
```

For a fresh local installation using PostgreSQL's local peer authentication,
run the following from the extracted project directory as your regular Linux user.
If your PostgreSQL role already exists, skip the `createuser` line.

```bash
sudo -u postgres createuser "$(id -un)"
sudo -u postgres createdb --owner="$(id -un)" truverion
sudo -u postgres psql --dbname=truverion --set=ON_ERROR_STOP=1 -c 'CREATE EXTENSION IF NOT EXISTS vector;'
psql --dbname=truverion --set=ON_ERROR_STOP=1 --file=database/schema.sql
```

By default, both apps connect through the local Unix socket to the
`truverion` database as the current Linux user. Set
`TRUVERION_DATABASE_URL` before launch when using another database or role.
If multiple PostgreSQL clusters are installed, target the cluster matching the
extension package and use its port consistently for setup and launch.

### Launch

```bash
./run_all.sh       # Streamlit and FastAPI
./run_all.sh -s    # Streamlit only
./run_all.sh -f    # FastAPI only
```

- Streamlit UI at [localhost:8501](http://127.0.0.1:8501)
- Interactive API docs at [localhost:8000/docs](http://127.0.0.1:8000/docs)
- SDK readiness at [localhost:8000/health](http://127.0.0.1:8000/health)

The launcher exposes both services on loopback by default. It creates
`.native-libs/libimutils.so` as a link to the bundled Ubuntu 22.04 helper and
adds the project's OpenVINO directory to the native library path for both services.

For a native dependency diagnostic, run the following from the project root:

```bash
ROOT="$PWD"
. ./native_env.sh
ldd engine/librecognition_v6.so
```

The engine should resolve `libimutils.so` and `libopenvino.so` from the project,
and `libcrypto.so.3` from Ubuntu. Investigate any `not found` lines before launch.

## Gallery and search API

Enroll one or more photos by repeating the `gallery` multipart field:

```bash
curl http://127.0.0.1:8000/api/gallery \
  -F 'gallery=@portrait-a.jpg' \
  -F 'gallery=@portrait-b.jpg'
```

List enrolled photos with `GET /api/gallery` and pass the returned
`next_cursor` as `cursor` for the next page. Remove an enrolled photo by UUID
with `DELETE /api/gallery/{photo_id}`.

Search the saved gallery by sending a probe photo:

```bash
curl http://127.0.0.1:8000/api/search \
  -F 'probe=@probe.jpg' \
  -F 'threshold=0.67' \
  -F 'top_k=5'
```

Saved-gallery responses include ranked candidates, stable gallery UUIDs,
similarity scores, and threshold decisions. The threshold defaults to 0.67 and
the result count defaults to 5. Match counts apply to the returned candidates.
For a one-off search, include repeated `gallery` fields in the search request.
That request keeps the original pairwise SDK workflow and has a 64 MiB combined limit.

## Walkthrough

[Implement 1:N face identification](https://docs.truverion.tech/build-a-workflow/implement-1-n-face-identification)
