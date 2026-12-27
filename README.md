# Immich-MeuralCanvas-Cropper

A comprehensive web application designed to seamlessly crop images from Immich for optimal display on Meural Canvas digital frames. This tool provides an intuitive interface for creating perfectly sized portrait (1080×1920) and landscape (1920×1080) crops that maintain aspect ratios and image quality.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/editor-dark.webp">
  <img src="docs/screenshots/editor-light.webp" alt="The crop editor: an image library beside a portrait crop of a lakeside sunset">
</picture>
</p>

## 📋 Table of Contents

- [Features](#features)
- [Screenshots](#screenshots)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Storage & Data Persistence](#storage--data-persistence)
- [API Endpoints](#api-endpoints)
- [Development](#development)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)

## ✨ Features

### Core Functionality
- **Interactive Crop Editor**: Visual crop rectangle with drag-and-resize handles
- **Dual Orientation Support**: Create both portrait (1080×1920) and landscape (1920×1080) crops
- **Aspect Ratio Preservation**: Automatic maintenance of correct aspect ratios
- **Real-time Preview**: Live preview of crop areas with overlay visualization
- **Saved Crop Data**: Persistent storage of crop coordinates for each image
- **Gallery**: Browse every portrait or landscape crop, framed like your Canvas

### Immich Integration
- **Direct Album Access**: Connect to specific Immich albums for input and output
- **Metadata Preservation**: Maintains EXIF data and image quality
- **Batch Processing**: Process multiple images efficiently
- **Asset ID Mapping**: Seamless integration with Immich's asset management

### Meural Canvas Integration
- **Live Preview**: Send crops directly to Meural Canvas for preview
- **Multi-Device Support**: Configure multiple Meural Canvas devices
- **Framed Review**: See each crop in a frame matching your Canvas's finish before uploading

### User Interface
- **Responsive Design**: Works on desktop, tablet, and mobile devices, with a touch-friendly phone layout
- **Light and Dark Themes**: Follows your system setting
- **Landing Page**: Welcome screen when no image is selected
- **Progress Tracking**: Visual indicators for processing status
- **Error Handling**: Comprehensive error messages and recovery

## 📸 Screenshots

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/review-dark.webp">
  <img src="docs/screenshots/review-light.webp" alt="Review step: the portrait and landscape crops shown in Meural-style frames" width="49%">
</picture>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/manage-dark.webp">
  <img src="docs/screenshots/manage-light.webp" alt="Manage: each original beside its portrait and landscape crops, with actions" width="49%">
</picture>
</p>
<p align="center"><sub>Review both crops before uploading &nbsp;·&nbsp; Manage, re-crop or re-upload anything you've processed</sub></p>

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/gallery-dark.webp">
  <img src="docs/screenshots/gallery-light.webp" alt="Gallery: landscape crops in wood frames, some marked Not uploaded" width="80%">
</picture>
</p>
<p align="center"><sub>The Gallery shows every portrait or landscape crop as it will hang on the Canvas</sub></p>

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/phone-library-dark.webp">
  <img src="docs/screenshots/phone-library-light.webp" alt="The image library on a phone" width="260">
</picture>
&nbsp;&nbsp;
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/phone-editor-dark.webp">
  <img src="docs/screenshots/phone-editor-light.webp" alt="Cropping on a phone" width="260">
</picture>
</p>
<p align="center"><sub>On a phone the library and the editor each take the full screen. Light and dark themes follow your system setting.</sub></p>

## 🔧 Prerequisites

- **Python 3.11+**
- **Immich Server**: Running instance with API access
- **Meural Canvas**: One or more Meural Canvas devices (optional)
- **Network Access**: Connectivity to Immich server and Meural devices

## 🚀 Installation

### Docker (Recommended)

A ready-made image is published for every change to `main`:
`ghcr.io/mikefez/immich-meuralcanvas-cropper:latest` (also tagged `main`, and
`sha-<commit>` to pin an exact version). There's nothing to clone or build.

1. **Create the config directory** (the app saves its settings, crops and image
   cache there):
   ```bash
   mkdir -p config
   ```

2. **Run it**, with Docker Compose (`docker-compose.yml`):
   ```yaml
   services:
     meural-cropper:
       image: ghcr.io/mikefez/immich-meuralcanvas-cropper:latest
       container_name: meural-cropper
       ports:
         - "5001:5000"
       volumes:
         - ./config:/config
       environment:
         - PUID=1000   # owner of ./config on the host (`id -u`)
         - PGID=1000   # `id -g`
       restart: unless-stopped
       # The image has a built-in HEALTHCHECK against /health.
   ```
   ```bash
   docker compose up -d
   ```

   or with Docker directly:
   ```bash
   docker run -d -p 5001:5000 \
     -v "$(pwd)/config:/config" \
     -e PUID=$(id -u) -e PGID=$(id -g) \
     --restart unless-stopped \
     --name meural-cropper \
     ghcr.io/mikefez/immich-meuralcanvas-cropper:latest
   ```

3. **Open http://localhost:5001**. Settings opens on first start; see
   [Configuration](#configuration).

To update: `docker compose pull && docker compose up -d` (or pull the image and
recreate the container).

### Building from source

```bash
git clone https://github.com/MikeFez/Immich-MeuralCanvas-Cropper.git
cd Immich-MeuralCanvas-Cropper
mkdir -p config

make run    # build and run on port 5001
make dev    # with live code reloading (mounts ./app)
make logs   # follow the logs
make stop   # stop the container
```

Without Make: `docker build -t meural-cropper .`, then run it as above with
`meural-cropper` as the image. For live reloading, add `-v "$(pwd)/app:/app"
-e FLASK_DEBUG=1`.

### Manual Installation

1. **Clone and setup**:
   ```bash
   git clone https://github.com/MikeFez/Immich-MeuralCanvas-Cropper.git
   cd Immich-MeuralCanvas-Cropper
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Create the config directory**:
   ```bash
   mkdir -p config
   ```
   Settings opens on first start (see [Configuration](#configuration)).

4. **Run application**:
   ```bash
   cd app
   python app.py
   ```

The application will be available at `http://localhost:5000`.

Local runs use the repository's `config/` directory; Docker uses `/config`.
Everything lives in that one directory:

| Path | Contents |
|------|----------|
| `config.yaml` | Your configuration |
| `crops/metadata.json` | Crop coordinates, upload records and unfinished upload checkpoints |
| `jobs.json` | The ten most recent background jobs, including errors and unfinished images |
| `cache/` | Downloaded sources, thumbnails and rendered previews/crops. Disposable: Sync restores sources, and previews rebuild on demand. Keeping it avoids re-downloading originals after the container is recreated. |

Set `CONFIG_DIR` to move the whole directory, or `CACHE_DIR` (formerly
`APP_TMP_DIR`) to keep the cache elsewhere, e.g. if you back up `/config` and
don't want the images in the backup. Images sync in the background on startup
and then on the Settings interval, so an unavailable Immich server does not
block the UI; the Sync and Upload All buttons (in Manage) show progress and can
be used to retry.

The container runs the app as `PUID:PGID` (default `1000:1000`), not root, and
takes ownership of `/config` on startup so files stay editable from the host.
Set them to the host owner of your config directory. It serves with Waitress,
a production WSGI server, in a single process (the per-image locks and
background jobs live in memory, so don't run multiple workers).

## ⚙️ Configuration

Open **Settings** (top right). On first start it opens by itself.

1. Enter the Immich server URL and an API key (see [below](#getting-immich-api-key)
   for the permissions it needs).
2. Click **Connect & load albums**, then choose the **input album** (photos to
   crop) and the **output album** (where crops go). Albums shared with you are
   listed too; the input and output albums must be different. Tick **Use a
   separate output album for each orientation** to send portrait and landscape
   crops to two different albums instead of one shared album. **Sync every**
   sets how often the input album is checked for new and changed photos
   (default 15 minutes; 0 turns it off). Open pages pick up the changes by
   themselves.
3. Add your Meural Canvas devices (optional), pick your Canvas's **frame
   finish** (light wood, dark wood, black or white; used to draw the Review
   preview, light wood by default), and set the crop sizes to your Canvas's
   resolution. Tick **Upload crops at native resolution** to upload the cropped
   pixels without resizing them to those sizes — the sizes then only set each
   crop's aspect ratio. This gives the highest quality (files are larger), and
   is worth it only if whatever displays the album can use more than the crop
   sizes; the Meural Canvas II panel itself is 1920×1080.
4. **Save**. Settings take effect immediately, without a restart, and choosing
   a different input album starts a sync.

### AI tags and descriptions

The **Metadata** pane lists only photos with saved crops. A vision model analyzes
the saved portrait and landscape views together in one request per photo. It
suggests one description and one set of tags, which are applied to the uploaded
crop assets in Immich; the original photo is never changed. The pane lets you
edit, regenerate, save a draft, apply, retry failures, and process older crops.

In Settings, enter an OpenAI-compatible base URL ending in `/v1` (for example,
`http://your-llm-host:8080/v1`), select a **vision-capable** model, and optionally
enter a bearer API key. **Load models** lists server models; **Test image model**
checks that the selected model can see image input. If the app runs in Docker,
the endpoint hostname must be reachable from the container. Turn on automatic
metadata to analyze and apply after upload. When it is off, you can still use
the pane manually. LLM or Immich metadata errors do not block crop uploads.

Manual edits remain local until you choose **Save and apply**. If a crop changes
after you edited its metadata, review the new suggestion before applying. If a
description changed directly in Immich, the pane reports a conflict and offers
an explicit overwrite action. Other Immich tags are preserved.

Settings are saved to `config/config.yaml` (`/config/config.yaml` in Docker),
readable only by the app's user. Saved Immich and LLM API keys are never sent
back to the browser: their fields show "Saved", and leaving them blank keeps
them for the same endpoint. **Changing a server URL requires entering its key
again**, so the saved key can't be sent to a
different server. The app has no login, so anyone who can reach it can change
settings, but not read the key.

Changing a crop size doesn't change crops already saved; they're padded with
black bars until you re-crop them, and the app asks before saving such a change.
Every crop then counts as not uploaded, since Immich has it at the old size.

You can also write `config.yaml` by hand, based on `config-example.yaml`. Saving
from Settings rewrites the file, dropping any comments:

```yaml
# Image dimensions for Meural Canvas
dimensions:
  portrait_size: [1080, 1920]   # Width x Height
  landscape_size: [1920, 1080]  # Width x Height
  native_resolution: false      # true uploads the cropped pixels without resizing

# Immich server configuration
immich:
  url: "http://your-immich-server:2283"
  api_key: "your-immich-api-key"
  input_album_id: "album-id-for-source-images"
  output_album_id: "album-id-for-cropped-images"
  # Optional: a separate album per orientation (falls back to output_album_id)
  # output_album_portrait_id: "album-id-for-portrait-crops"
  # output_album_landscape_id: "album-id-for-landscape-crops"

# Optional vision model for tags and descriptions on uploaded crops
metadata:
  enabled: false
  base_url: "http://your-llm-host:8080/v1"
  model: "your-vision-model"
  api_key: ""
  reasoning_effort: ""
  max_tokens: 0

# Meural Canvas devices (optional)
meural:
  devices:
    - name: "Living Room Canvas"
      ip: "192.168.1.136"
      preview_duration: 10  # seconds
    - name: "Bedroom Canvas"
      ip: "192.168.1.137"
      preview_duration: 15

# How often to sync the input album, in minutes (0 = off)
sync:
  interval_minutes: 15

# The frame drawn around Review previews: light-wood, dark-wood, black or white
display:
  frame: light-wood
```

### Getting Immich API Key
1. Log into your Immich web interface
2. Go to Account Settings → API Keys
3. Create a new API key with only the permissions below
4. Paste it into Settings. It is stored in `config/config.yaml`, which git ignores; never commit it

| Permission | Used for |
|------------|----------|
| `album.read` | Read the input and output albums |
| `asset.read` | List the albums' photos (Immich v3 search) and read each one's details |
| `asset.download` | Download originals into the cache |
| `asset.upload` | Upload the rendered crops |
| `albumAsset.create` | Add crops to the output album |
| `albumAsset.delete` | Take an image out of the input album (Manage → Remove from album); the photo itself stays in Immich |
| `asset.delete` | Move a crop's old copy to the Immich trash when re-uploading it, skipping it or deleting it |
| `face.read` (optional) | Start new crops on the people in the photo. Without it new crops start centered and everything else works; if you add it later, the next sync picks it up |
| `tag.read`, `tag.create`, `tag.asset` (AI metadata) | Find, create and attach tags to uploaded crops |
| `asset.update` (AI metadata) | Write descriptions to uploaded crops |

Without AI metadata, `asset.update` isn't needed: re-uploading a crop uploads a new asset and trashes
the old one, since Immich v3 removed in-place replacement. Nothing is ever
permanently deleted. Without `asset.delete`, re-uploads fail after uploading the
new crop, leaving the old one in the output album.

Permissions can't be limited to specific albums, so the key can read and trash
any asset its user owns. For tighter isolation, create a dedicated Immich user
for the cropper and share the input and output albums with it.

### Finding Album IDs
Settings lists your albums by name, so you only need IDs when editing
`config.yaml` by hand: open the album in Immich and copy the ID from the URL
(`/albums/{album-id}`).

## 📖 Usage

### Basic Workflow

1. **Access the Application**
   - Open `http://localhost:5001` in your browser
   - You'll see the landing page with image selection sidebar

2. **Select an Image**
   - Browse images from the configured Immich album. Only images that still
     need work are listed at first; turn off "Show unprocessed images only" to
     see them all (your choice is remembered in this browser)
   - Click on any image to start cropping
   - Previously cropped images show status indicators

3. **Create Portrait Crop**
   - The crop starts as large as possible, centered on the people Immich found
     in the photo (with the optional `face.read` permission), or on the middle
   - Adjust the crop rectangle by dragging corners or edges
   - The aspect ratio is automatically maintained at 9:16
   - Below the image, the app shows how many of the original's pixels the crop
     uses, and warns when the crop is smaller than the output size and will be
     enlarged (it may look soft on the Canvas)
   - Click "Crop and Continue" to save the portrait crop

4. **Create Landscape Crop**
   - The interface switches to landscape mode (16:9 aspect ratio)
   - Adjust the crop area for the landscape orientation
   - Click "Crop and Continue" to save the landscape crop

5. **Review and Upload**
   - Preview both crops in the final review stage, framed like your Canvas
   - Click a framed crop to go back and adjust it
   - Use "Preview on Meural" to test on your canvas devices
   - Click "Upload Crops" to save to Immich output album (crops already in
     Immich unchanged aren't sent again)

6. **Browse the Gallery**
   - Open **Gallery** (top right) and choose Portrait or Landscape; the counts
     show how many crops each has, and your choice is remembered
   - Crops appear in frames matching your Canvas, marked **Not uploaded** until
     they're in Immich
   - Click one for a large view; step through with the arrows, the arrow keys,
     or by swiping on a phone. **Adjust crop** opens it in the editor

### Advanced Features

**Remove from album** is available while cropping or reviewing a photo, as well
as in Manage. It asks for confirmation before removing the photo from the source
album. The original remains in your Immich library, and uploaded crops remain
in the output album.

#### Keyboard
The crop editor is mouse and touch only. In dialogs, **Enter** confirms and
**Escape** cancels; **Escape** also closes Manage, Settings and the Gallery. In
the Gallery's large view, the left and right arrow keys step through crops.

#### Batch Operations
- Open Manage (top right) for Sync, which downloads new and changed photos from the input album, and Upload All, which renders and uploads every crop that is new or changed since its last upload (or was uploaded at a different size). Manage's Re-upload sends one crop again regardless
- Skipping or deleting a crop that is already in Immich moves its copy in the output album to the Immich trash (the app asks first). Sync also checks the output album: a crop whose copy was deleted there shows as needing upload again
- Filter view to show only unprocessed images; the count beside the switch shows how many are listed
- Progress shows on the Sync and Upload All buttons, and the Manage icon spins while either runs
- Review, Meural previews and uploads share the same rendered JPEG cache

#### Recovery
If Sync or Upload All fails partway, a message says how many images failed;
press the button again to finish. Sync only downloads what is missing or
changed, and Upload All only sends crops that aren't in Immich yet.

Upload checkpoints are saved after the image reaches Immich, after it is added
to the output album, and after the previous version is trashed. A retry resumes
the unfinished step using the saved remote ID. If the crop changed in the
meantime, the previous upload is finished before the new selection is sent.
An unfinished upload must be completed against its original server and output
album. As with any remote operation, a connection loss or crash between Immich
accepting an upload and saving its ID locally can require sending the same
bytes again; Immich's duplicate detection handles identical uploads.

#### Quality Settings
The application preserves image quality through:
- LANCZOS resampling for high-quality resizing
- One EXIF-orientation-aware renderer for editor crops, Meural previews, and uploads
- Original EXIF dates, camera/GPS metadata, and ICC color profiles are retained;
  orientation and pixel dimensions are corrected and stale embedded thumbnails removed
- JPEG quality 95 with 4:4:4 chroma sampling

The sidebar uses cached thumbnails up to 320 pixels, with stable versioned URLs
and conditional HTTP requests. The editor loads an upright JPEG up to 2048
pixels on its longest edge, while all selections and resolution warnings use
the original's dimensions. Full-resolution sources remain on the server for
final rendering.
Sync repairs missing or corrupt cached images and removes local entries that
leave the source album. Saved crop coordinates remain available if an image is
added back later. A failed album fetch never triggers cache removal.

## 💾 Storage & Data Persistence

### Crop Data Storage
All persistent state lives in one file, **`/config/crops/metadata.json`**:

```json
{
  "crops": {
    "<immich-asset-id>": {
      "portrait": {
        "crop": { "x": 720, "y": 100, "width": 863, "height": 1537 },
        "uploaded": {
          "asset_id": "<uploaded-immich-asset-id>",
          "crop": { "x": 720, "y": 100, "width": 863, "height": 1537 },
          "size": [1080, 1920],
          "at": "2026-10-17T19:52:38+00:00"
        }
      },
      "landscape": {
        "crop": { "x": 0, "y": 120, "width": 2305, "height": 1296 }
      }
    }
  }
}
```

- `crop` is the saved selection in upright source-image pixels.
- `uploaded` records the selection and output size last uploaded to Immich. An
  image is **completed** when every saved selection matches its upload record,
  so re-cropping after an upload (or changing the crop size) marks the image as
  pending again.
- Skipping or deleting an uploaded crop trashes its copy in the output album
  and removes the record. Sync removes records whose copy is no longer in the
  output album, so those crops count as not uploaded.
- An upload interrupted partway keeps a `pending_upload` checkpoint until it
  finishes (see [Recovery](#recovery)).
- Older installs that used `progress.json` and bare coordinates are migrated
  automatically on startup; the old file is renamed to `progress.json.migrated`.

### On-Demand Image Generation

Rendered crops and editor previews are cached as disposable JPEGs in
`cache/renders/`. Their keys include the source version, crop coordinates,
output dimensions, metadata setting and renderer version. Review, Meural
postcards and uploads reuse the same crop bytes, so what you preview is exactly
what gets uploaded. Conditional HTTP requests avoid downloading unchanged
previews again. The render cache is limited to 512 MiB; oldest entries are
evicted first, and entries unused for 30 days are removed when new renders are
cached. Deleting the cache is safe: missing renders are recreated on demand.

Immich API requests and source downloads reuse HTTP connections within each
worker thread. Meural requests use separate pooled sessions. Sessions are
isolated between threads and integrations, and reset when settings are applied.
Uploads are not automatically retried by the HTTP transport.

Re-uploading a crop uploads a new version to the output album, then moves the
previous version to the Immich trash. This avoids the in-place replacement
endpoint, which was removed in Immich v3. If Immich reports the new upload as a
duplicate of the existing one, the existing copy is kept.

### Data Management
Only the configuration directory needs to persist across container updates;
the source-image and thumbnail cache in `/config/cache` is rebuilt by Sync if lost:
```bash
docker run -v /host/path/config:/config ...
```

## 🔌 API Endpoints

Images are always identified by their Immich asset ID (a UUID). Mutating
endpoints take `{"identifier": "<asset-id>", ...}` and respond with the updated
`image` record; errors are JSON `{"success": false, "error": "..."}`.

### Images
- `GET /images`: cached source images with `crops`, `uploaded` and `needs_upload` (per orientation), `faces` and `status`
- `GET /image/{asset_id}`: source image
- `GET /editor-image/{asset_id}`: cached upright editor preview, up to 2048px
- `GET /thumbnail/{asset_id}`: 320px thumbnail
- `GET /output/{orientation}/{asset_id}`: saved crop rendered at frame size; `?size=thumb` renders it at most 720px, for grids
- `POST /crop`: save a crop (`orientation`, `crop`)
- `DELETE /crop-data/{asset_id}/{orientation}`: delete one saved crop, trashing its uploaded copy
- `POST /reset`: delete both saved crops

### Immich
- `POST /sync`: start syncing the input album into the local cache (background job)
- `POST /complete`: upload an image's saved crops that aren't already in Immich
- `POST /upload-single`: upload one orientation (`orientation`)
- `POST /upload-all`: start uploading every new or changed crop (background job)
- `POST /metadata/run`: process pending cropped photos (background job)
- `POST /metadata/{asset_id}/run`: generate, regenerate or apply one image's metadata (`regenerate`, `apply_only`, `overwrite`)
- `PUT /metadata/{asset_id}/draft`: save edited `tags` and `description` locally
- `POST /metadata/{asset_id}/suggestion`: restore the latest AI suggestion locally
- `POST /metadata/models`, `POST /metadata/test`: list models and test image support for the connection entered in Settings
- `GET /settings`: current settings (Immich, Meural devices, crop sizes, sync interval, frame finish), without the API key (`has_api_key` instead), and `configured`
- `PUT /settings`: validate, save and apply settings; a blank `immich.api_key` keeps the saved key for the saved URL
- `POST /settings/albums`: list albums for a `url` and `api_key` before saving (same blank-key rule)
- `GET /jobs`: the running job, if any, and `last_sync`, the ID of the last completed sync
  (the UI polls this to refresh after scheduled syncs)
- `GET /jobs/{id}`: job status and progress (`status`, `done`, `total`, `result`, `error`).
  A sync's `result` includes `reuploads`: images whose uploaded copy was gone from the output album.
  Starting a job while another runs returns 409 with the running job.
- `GET /jobs` also includes recent `history`; jobs include `elapsed_seconds`,
  per-image `errors`, `remaining_assets` and `cancel_requested`. A job that was
  running when the app restarted has status `interrupted`.
- `POST /jobs/{id}/cancel`: request cancellation after in-flight images finish
- `POST /jobs/{id}/retry`: start a new job for failed or unfinished images
- `DELETE /delete-original`: remove an image from the input album (the photo stays in the library)

### Meural
- `GET /meural/devices`: configured devices
- `POST /meural/preview`: send a crop to a device (`orientation`, `device_ip`, optional `use_temp` + `crop`)

### System
- `GET /dimensions`: configured frame sizes
- `GET /health`: health check

## 🛠️ Development

### Project Structure
```
├── app/
│   ├── app.py                 # Main Flask application
│   ├── config.py             # Configuration management
│   ├── static/               # Frontend assets
│   │   ├── js/              # JavaScript modules
│   │   └── styles.css       # Application styles
│   ├── templates/           # HTML templates
│   └── utils/               # Backend utilities
│       ├── immich_handler.py    # Immich API integration
│       ├── image_processor.py   # Image processing logic
│       ├── meural_handler.py    # Meural Canvas integration
│       ├── file_handler.py      # Crop/upload state and the source cache
│       ├── jobs.py              # Background Sync and Upload All jobs
│       ├── render_cache.py      # Rendered crop and preview cache
│       └── http_client.py       # Per-thread HTTP sessions
├── tests/                   # Backend and browser regression tests
├── docs/screenshots/        # README screenshots
├── config/                  # Configuration (created on first run)
└── Dockerfile              # Container configuration
```

### Frontend Architecture
- **Modular JavaScript**: Separate modules for different concerns
- **State Management**: Centralized application state
- **Responsive UI**: CSS Grid and Flexbox layouts
- **Error Handling**: Comprehensive error boundaries

### Backend Architecture
- **Flask Framework**: Lightweight web framework optimized for self-hosted deployments
- **Modular Design**: Separate handlers for different integrations
- **Error Recovery**: Graceful handling of network failures
- **Logging**: Comprehensive request and error logging

### Running in Development
```bash
# Install development dependencies
pip install -r requirements.txt

# Debug mode uses Flask's auto-reloading dev server instead of Waitress
export FLASK_DEBUG=1

# Run with auto-reload
cd app
python app.py
```

## 🔧 Troubleshooting

### Common Issues

#### Connection to Immich Failed
- Verify Immich URL and API key in config
- Check network connectivity to Immich server
- Ensure API key has proper permissions

#### Images Not Loading
- Confirm input album ID is correct
- Check Immich album contains accessible images
- Verify image file formats are supported

#### Meural Preview Not Working
- Confirm Meural Canvas IP addresses
- Check network connectivity to Meural devices
- Verify devices are powered on and connected

#### Crop Rectangle Issues
- Refresh the page to reset crop state
- Check browser console for JavaScript errors
- Ensure images are fully loaded before cropping

### Log Analysis
The app logs to standard output; there is no log file:
```bash
# Docker
docker logs <container-name>

# Manual installation: the terminal running python app.py
```

### Performance Optimization
- Use SSD storage for image processing
- Ensure adequate RAM for large images
- Consider image size limits for very large files
- Waitress serves requests on 8 threads in a single process
- Optimized for small-scale self-hosted deployments

## 🤝 Contributing

### Development Setup
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

### Code Style
- Follow PEP 8 for Python code
- Plain JavaScript with no build step; CI checks syntax with `node --check`
- Include docstrings for all functions
- Add comments for complex logic

### Testing

Backend regressions use synthetic images, a temporary configuration, and mocked
Immich responses. Install `requirements.txt`, then run:

```bash
python -m unittest discover -s tests -v
```

For browser checks, install the locked dependencies (`npm ci`) and
Google Chrome. Start the isolated fixture server in one terminal, then run the
browser checks in another:

```bash
python tests/serve_fixture.py
npm run test:browser
```

Set `PLAYWRIGHT_MODULE` to reuse an existing Playwright installation. Browser
checks use `http://127.0.0.1:5087` and never contact your Immich server.

CI runs backend, JavaScript syntax, and Chromium browser checks on pushes and
pull requests. Publishing the Docker image from `main` requires those checks
to pass. Browser dependencies are for testing only and are not included in the
runtime image.

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Immich team for the excellent photo management platform
- Meural for creating beautiful digital canvas devices
- Contributors and users of this project

---

For additional support, please open an issue on the project repository or check the troubleshooting section above.
