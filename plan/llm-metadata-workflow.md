# Image-level LLM metadata workflow

## Goal and boundary

Give each **source image with saved crops** one independent AI metadata workflow. Analyze its saved portrait and/or landscape crop in **one model request per image**, then attach the resulting **tags and description** to each current uploaded crop asset. Never alter an uncropped source image. Crop saving, rendering, and uploading must continue to work when the LLM is disabled or unavailable.

Use Immich's native tags and asset description fields, which are visible and searchable in Immich. A single image-level result is editable in the app's dedicated metadata pane. Do not introduce custom EXIF fields.

## Existing integration points

- `app/utils/file_handler.py` stores crops and upload records under a source asset ID, with portrait and landscape as child records. `get_image_list()` already builds the per-image view.
- `app/app.py` saves a crop at `POST /crop`, uploads saved crops through `upload_saved_crops()`, and runs Sync and Upload All through `JobRunner`. Upload records contain the current Immich asset IDs.
- `app/utils/immich_handler.py` owns Immich API calls. `app/config.py`, `app/static/js/settings-service.js`, and the Settings modal own configuration. The header already opens dedicated Manage and Gallery modals; the metadata pane can use that navigation pattern.
- The current `JobRunner` allows one background job at a time and keeps only recent history. Durable metadata eligibility therefore belongs in image state, not job history.

## Configuration and connection

Add an optional `metadata` settings section in `config.yaml` and Settings:

```yaml
metadata:
  enabled: false               # automatic analysis and apply after upload
  base_url: "http://athena.lan:8090/v1"
  model: ""                   # select a vision-capable model served at this endpoint
  api_key: ""                 # optional bearer token; redact in GET /settings
  reasoning_effort: ""        # optional; omit when empty
  max_tokens: 0              # 0 lets the server choose
```

The URL is a **base URL including `/v1`**, like Sentinel's `LLM_BASE_URL`; call `GET {base_url}/models` for connection/model selection and `POST {base_url}/chat/completions` for analysis. Sentinel's example endpoint is `http://athena.lan:8090/v1`, with an optional `LLM_API_KEY` bearer token and optional `reasoning_effort`/`max_tokens`. These are examples for the form, not hard-coded production credentials. Sentinel's example model, `qwen3.8:27b`, must **not** be assumed to accept images; the user selects an available vision-capable model and the connection test sends a small image request to verify multimodal support. Model listing alone is insufficient.

Validate URL, model, token limit and optional settings; set request timeouts and a modest image size. Treat a blank key as "keep the saved key" only for the same base URL, matching the existing Immich credential behavior. Do not return or log the key. Include an explicit Test connection action and useful failures (network, auth, model lacking vision, malformed response). Document Docker-to-host DNS/network reachability.

## Image-level lifecycle

1. An image is eligible after at least one crop has been saved. It becomes ready to write metadata when at least one saved crop has a **current uploaded Immich asset ID**; any saved crop still awaiting upload remains pending for that asset. Never send an unselected full source image to the model.
2. Build one bounded image input from the saved crop(s): render the selected pixels at a suitable analysis size, preserving their distinct views, and send them together in one multimodal chat request. Ask for one JSON object containing a short factual description and a small list of literal, visible subject tags. Avoid personal identity, inferred location, and unsupported details. Validate and limit both fields; reject malformed output.
3. Store one metadata record under the source image ID, outside the portrait/landscape records: crop/source fingerprint, model and prompt version, original AI suggestion, **current editable tags and description**, which fields the user edited, edit revision, applied values and per-remote-asset checkpoints, timestamps, and last error. Keep it in durable `crops/metadata.json` using its existing atomic update/lock pattern. Save edits as a local draft before any Immich write so failed applies can be retried.
4. If the crop selection, source version, model, or prompt version changes, mark the image pending for **one new analysis**. Refresh the AI suggestion, but preserve user-edited fields and mark them `needs review` when the underlying crop changed; do not auto-apply that new result until the user accepts or edits it. If only an uploaded crop asset ID changes, reuse the current edited result and apply it to the new asset without another model call. A missing crop asset cannot be marked applied. On retries, skip asset IDs already confirmed at the current edit revision. Regenerate is explicit in the pane and must not silently discard unsaved edits.
5. Create/reuse normalized Immich tags and attach them to current uploaded crop IDs through `ImmichHandler`; set the same description on those assets through Immich's asset update API. Preserve unrelated user tags. Record the tag associations this workflow added, so removing a tag in the pane removes only an association it owns. Before replacing a description, compare the remote value to the last value this workflow wrote: if someone changed it in Immich, show a conflict in the pane and require an explicit overwrite choice. Check each API result before recording success so partial writes resume safely. When a crop is deleted/reset or an old upload is retired, prune stale asset-ID checkpoints; never write to originals or assets no longer represented by saved crops.
6. LLM or Immich metadata failures update only metadata status. They must not undo a saved crop, fail an upload, or alter the existing crop `status`/`needs_upload` semantics.

## Dedicated metadata pane and separate workflow

- Add a **Metadata** header button opening a full-size, responsive pane like Manage/Gallery, backed by a dedicated `metadata-service.js`. List only images with saved crops. Show a compact image list with status filters (`needs analysis`, `pending upload`, `needs review`, `needs apply`, `applied`, `error`) and counts; selecting an image shows its portrait/landscape crop previews together, one editable tag list, one editable description, last model/run time, target upload status, and any error or conflict. Keep the image-level grouping obvious on phones too.
- Pane actions: **Generate** for an image with no result, **Regenerate** to refresh the AI suggestion while keeping edited values, **Use suggestion** with a discard-edits warning, **Save edits**, **Apply to Immich**, **Retry**, and **Process all pending** for backfill. Show AI suggestions separately from edited values. Editing tags or description marks the image `needs apply`; saving a draft never claims Immich was updated.
- Add `run_metadata(progress, asset_ids=None)` plus a batch endpoint, image-level generate/regenerate and draft-save endpoints, and an apply/retry endpoint. Use `JobRunner` for cancellable, resumable batch progress and per-image errors. Include the new job kind in existing retry dispatch and job scope checks. Return image-level metadata status in the image API without changing crop status.
- When enabled, queue eligible work after upload completes and on startup/periodic discovery; the default automatic path generates and applies both fields when no edited field needs review. Since the existing worker admits only one job, defer metadata work while Sync/Upload All runs and retry discovery later; never make crop/upload HTTP responses wait for a model call. Manual actions remain available when automatic processing is off, provided the connection is configured. Persisted fingerprints and per-asset checkpoints make restart/retry safe even though job history is short.

## Immich API and permissions

Use Immich's native tag routes via the handler (`GET /tags`, `POST /tags` or `PUT /tags`, and `PUT /tags/{id}/assets`; newer servers also expose `PUT /tags/assets`) and `PATCH /assets/{id}` for `description`. The key needs `tag.read`, `tag.create`, `tag.asset`, `asset.read`, and `asset.update`, plus the app's existing upload permissions. Verify request/response shapes against the **installed Immich version** before implementation; the live API has versioned changes. Ensure the API key's account owns or can modify the uploaded crop assets.

## Implementation order

1. Add settings/schema/form/model discovery and a vision-capability connection check; document example configuration.
2. Add the multimodal LLM client, bounded crop rendering, tags-plus-description JSON parsing, and image-level state/fingerprint/edit helpers.
3. Add Immich tag and description methods and the independent batch/single-image job, including restart, partial-write recovery, and remote description conflict handling.
4. Add the Metadata pane, its edit/generate/apply actions, status filters, and automatic discovery; update README/API key permissions.
5. Test eligibility (zero/one/two crops), exactly one model request per image, edited drafts and retry, changed crops vs changed upload IDs, partial Immich failures, job interruption, disabled/unreachable model, preservation of user tags, and description conflict detection. Include responsive pane interaction checks, mocked LLM/Immich calls, and one manual integration check against the chosen vision model and installed Immich version.

## Decisions to confirm before implementation

- **Target:** apply the same image-level tags and description to both uploaded crop assets; never change the original. This follows the requirement that metadata applies only to cropped photos.
- **Recommended timing:** run in a separate background workflow after upload, with automatic discovery when enabled and manual generation/edit/apply/backfill in the dedicated pane. A crop saved locally but not uploaded is pending until Immich has a crop asset to update.
- **Model:** choose and verify a vision-capable model from the local endpoint. Sentinel establishes the connection protocol and example address, but its current text-analysis model is not evidence of image support.

## References

- Sentinel: `.env.example`, `DOCKER.md`, `backend/app/services/llm_service.py`, and `frontend/src/components/settings/AppSettings.tsx`.
- Immich [Tags feature](https://docs.immich.app/features/tags/), [tag controller](https://github.com/immich-app/immich/blob/main/server/src/controllers/tag.controller.ts), and [asset controller](https://github.com/immich-app/immich/blob/main/server/src/controllers/asset.controller.ts) (tag routes, description update, and permissions).
