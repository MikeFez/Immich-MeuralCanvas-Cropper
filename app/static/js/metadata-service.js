/** Image-level AI tags and descriptions workspace. */
const metadataUI = { images: [], selected: null, busy: false };
const metadataEl = id => document.getElementById(id);

function metadataHasUnsavedEdits() {
    const image = metadataUI.images.find(item => item.asset_id === metadataUI.selected);
    const current = image?.metadata.current;
    const tagsInput = metadataEl('metadata-tags');
    const descriptionInput = metadataEl('metadata-description');
    if (!current || !tagsInput || !descriptionInput) return false;
    const tags = tagsInput.value.split(/[,\n]/).map(tag => tag.trim()).filter(Boolean);
    return JSON.stringify(tags) !== JSON.stringify(current.tags) ||
        descriptionInput.value.trim() !== current.description;
}

async function mayDiscardMetadataEdits() {
    return !metadataHasUnsavedEdits() || await confirmDialog('Discard unsaved metadata edits?', 'Discard edits');
}

async function openMetadataPane() {
    if (APP_STATE.cropBusy) return;
    metadataEl('metadata-modal').style.display = 'flex';
    document.body.style.overflow = 'hidden';
    await refreshMetadataPane();
}

async function closeMetadataPane() {
    if (!await mayDiscardMetadataEdits()) return;
    metadataEl('metadata-modal').style.display = 'none';
    document.body.style.overflow = 'auto';
}

async function refreshMetadataPane() {
    try {
        const response = await fetch('/images');
        if (!response.ok) throw new Error('Could not load cropped photos');
        metadataUI.images = (await response.json()).filter(image => image.crops.portrait || image.crops.landscape);
        if (!metadataUI.images.some(image => image.asset_id === metadataUI.selected)) {
            metadataUI.selected = metadataUI.images[0]?.asset_id || null;
        }
        renderMetadataPane();
    } catch (error) {
        showToast(error.message, 'error');
    }
}

function metadataButton(label, handler, className = 'btn btn-sm btn-meural btn-secondary') {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = className;
    button.textContent = label;
    button.disabled = metadataUI.busy;
    button.addEventListener('click', handler);
    return button;
}

function renderMetadataPane() {
    const filter = metadataEl('metadata-filter').value;
    const visible = metadataUI.images.filter(image => filter === 'all' || image.metadata.status === filter);
    metadataEl('metadata-count').textContent = `${visible.length} of ${metadataUI.images.length}`;
    const list = metadataEl('metadata-list');
    list.replaceChildren();
    for (const image of visible) {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'metadata-item' + (image.asset_id === metadataUI.selected ? ' selected' : '');
        const preview = document.createElement('img');
        preview.src = thumbnailURL(image);
        preview.alt = '';
        const copy = document.createElement('span');
        const title = document.createElement('strong');
        title.textContent = image.original_filename || image.filename;
        const status = document.createElement('small');
        status.textContent = image.metadata.status;
        copy.append(title, status);
        button.append(preview, copy);
        button.addEventListener('click', async () => {
            if (image.asset_id === metadataUI.selected || !await mayDiscardMetadataEdits()) return;
            metadataUI.selected = image.asset_id;
            renderMetadataPane();
        });
        list.append(button);
    }
    if (!metadataUI.images.length) list.textContent = 'No cropped photos yet.';
    const image = metadataUI.images.find(item => item.asset_id === metadataUI.selected);
    renderMetadataDetail(image);
}

function renderMetadataDetail(image) {
    const detail = metadataEl('metadata-detail');
    detail.replaceChildren();
    if (!image) {
        detail.textContent = 'Select a cropped photo to review its metadata.';
        return;
    }
    const state = image.metadata;
    const title = document.createElement('h3');
    title.textContent = image.original_filename || image.filename;
    const status = document.createElement('p');
    status.className = `metadata-status${state.status === 'error' ? ' text-danger' : ''}`;
    status.textContent = `Status: ${state.status}`;
    detail.append(title, status);
    if (state.error) {
        const error = document.createElement('p');
        error.className = 'text-danger';
        error.textContent = state.error;
        detail.append(error);
    }
    const previews = document.createElement('div');
    previews.className = 'metadata-previews';
    for (const orientation of ['portrait', 'landscape']) {
        if (!image.crops[orientation]) continue;
        const figure = document.createElement('figure');
        const img = document.createElement('img');
        img.src = `/output/${orientation}/${encodeURIComponent(image.asset_id)}?size=thumb`;
        img.alt = `${orientation} crop`;
        const caption = document.createElement('figcaption');
        caption.textContent = `${orientation} · ${state.targets?.[orientation] ? 'uploaded' : 'waiting for upload'}`;
        figure.append(img, caption);
        previews.append(figure);
    }
    detail.append(previews);
    if (state.model) {
        const provenance = document.createElement('p');
        provenance.className = 'form-text';
        provenance.textContent = `Analyzed with ${state.model}${state.analyzed_at ? ' · ' + new Date(state.analyzed_at).toLocaleString() : ''}`;
        detail.append(provenance);
    }
    if (state.suggestion) {
        const suggestion = document.createElement('div');
        suggestion.className = 'metadata-suggestion';
        const heading = document.createElement('strong');
        heading.textContent = 'AI suggestion';
        const description = document.createElement('p');
        description.textContent = state.suggestion.description || 'No description';
        const tags = document.createElement('small');
        tags.textContent = state.suggestion.tags.join(' · ');
        suggestion.append(heading, description, tags);
        detail.append(suggestion);
    }
    const current = state.current || { tags: [], description: '' };
    const tagLabel = document.createElement('label');
    tagLabel.textContent = 'Tags (one per line or comma separated)';
    tagLabel.htmlFor = 'metadata-tags';
    const tagsInput = document.createElement('textarea');
    tagsInput.id = 'metadata-tags';
    tagsInput.className = 'form-control';
    tagsInput.rows = 3;
    tagsInput.value = current.tags.join(', ');
    tagsInput.disabled = !state.current || metadataUI.busy;
    const descriptionLabel = document.createElement('label');
    descriptionLabel.textContent = 'Description';
    descriptionLabel.htmlFor = 'metadata-description';
    const descriptionInput = document.createElement('textarea');
    descriptionInput.id = 'metadata-description';
    descriptionInput.className = 'form-control';
    descriptionInput.rows = 3;
    descriptionInput.maxLength = 500;
    descriptionInput.value = current.description;
    descriptionInput.disabled = !state.current || metadataUI.busy;
    detail.append(tagLabel, tagsInput, descriptionLabel, descriptionInput);
    const actions = document.createElement('div');
    actions.className = 'metadata-actions';
    const run = (options = {}) => performMetadataAction(async () => {
        const result = await postJSON(`/metadata/${encodeURIComponent(image.asset_id)}/run`, options);
        if (!result.job) throw new Error(result.error || 'Could not start metadata job');
        const finished = await followJob(result.job);
        if (finished && !finished.success) throw new Error('Metadata job failed; see the image status');
    });
    actions.append(metadataButton(state.current ? 'Regenerate' : state.status === 'error' ? 'Retry analysis' : 'Generate', async () => {
        if (await mayDiscardMetadataEdits()) run({ regenerate: Boolean(state.current) });
    }));
    if (state.suggestion) {
        actions.append(metadataButton('Use suggestion', async () => {
            if (!await mayDiscardMetadataEdits()) return;
            if (!await confirmDialog('Replace your edited tags and description with the AI suggestion?', 'Use suggestion')) return;
            performMetadataAction(() => postJSON(`/metadata/${encodeURIComponent(image.asset_id)}/suggestion`, {}));
        }));
    }
    if (state.current) {
        const values = () => ({
            tags: tagsInput.value.split(/[,\n]/).map(tag => tag.trim()).filter(Boolean),
            description: descriptionInput.value.trim()
        });
        actions.append(metadataButton('Save edits', () => performMetadataAction(() =>
            postJSON(`/metadata/${encodeURIComponent(image.asset_id)}/draft`, values(), 'PUT'))));
        actions.append(metadataButton('Save and apply', () => performMetadataAction(async () => {
            await postJSON(`/metadata/${encodeURIComponent(image.asset_id)}/draft`, values(), 'PUT');
            const result = await postJSON(`/metadata/${encodeURIComponent(image.asset_id)}/run`, { apply_only: true });
            const finished = await followJob(result.job);
            if (!finished.success) throw new Error('Could not apply metadata; see the image status');
        }), 'btn btn-sm btn-meural'));
        if (state.status === 'error') {
            actions.append(metadataButton('Retry', () => run({ apply_only: true })));
            if (state.error?.includes('description changed')) {
                actions.append(metadataButton('Overwrite Immich description', async () => {
                    if (await confirmDialog('Replace the description currently in Immich?', 'Overwrite')) {
                        run({ apply_only: true, overwrite: true });
                    }
                }));
            }
        }
    }
    detail.append(actions);
}

async function performMetadataAction(action) {
    if (metadataUI.busy) return;
    metadataUI.busy = true;
    try {
        await action();
        showToast('Metadata updated', 'success');
    } catch (error) {
        showToast(error.message || String(error), 'error');
    } finally {
        metadataUI.busy = false;
        await refreshMetadataPane();
    }
}

async function processPendingMetadata() {
    await performMetadataAction(async () => {
        const result = await postJSON('/metadata/run', {});
        const finished = await followJob(result.job);
        if (!finished.success) throw new Error(`${finished.failed.length} image(s) failed; review their status`);
    });
}

metadataEl('btn-metadata').addEventListener('click', openMetadataPane);
metadataEl('metadata-close').addEventListener('click', closeMetadataPane);
metadataEl('metadata-modal').addEventListener('click', event => {
    if (event.target === metadataEl('metadata-modal')) closeMetadataPane();
});
metadataEl('metadata-filter').addEventListener('change', renderMetadataPane);
metadataEl('metadata-process-all').addEventListener('click', processPendingMetadata);
document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && metadataEl('metadata-modal').style.display !== 'none') closeMetadataPane();
});
