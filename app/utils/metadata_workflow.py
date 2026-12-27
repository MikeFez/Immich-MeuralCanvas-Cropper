"""One vision analysis and one editable metadata record per cropped source image."""
import base64
import hashlib
import json
import re
from datetime import datetime, timezone

import requests

from config import ORIENTATIONS
from utils.file_handler import (_update_entry, image_lock, needs_upload, read_all_crop_metadata,
                                saved_crop, source_version)
from utils.image_processor import render_image

PROMPT_VERSION = 1
PROMPT = ("Describe only what is visibly present in these crops of the same photograph. "
          "Return JSON with a concise factual 'description' (one sentence) and 'tags' "
          "(3 to 10 short subject or scene terms). Do not infer names, identity, exact "
          "location, events, or other invisible facts. No markdown.")


def normalize_result(data):
    if not isinstance(data, dict) or not isinstance(data.get('description'), str) or not isinstance(data.get('tags'), list):
        raise ValueError('The LLM must return a description and a list of tags')
    description = ' '.join(data['description'].split())
    if len(description) > 500:
        raise ValueError('Description is too long (maximum 500 characters)')
    tags = []
    for value in data['tags']:
        if not isinstance(value, str):
            raise ValueError('Tags must be text')
        tag = ' '.join(value.strip().split())
        if not tag or len(tag) > 60 or '/' in tag:
            raise ValueError('Tags must be 1–60 characters without /')
        if tag.casefold() not in {item.casefold() for item in tags}:
            tags.append(tag)
    if len(tags) > 15:
        raise ValueError('Too many tags (maximum 15)')
    if not description and not tags:
        raise ValueError('Enter a description or at least one tag')
    return {'description': description, 'tags': tags}


def parse_reply(content):
    if not isinstance(content, str):
        raise ValueError('The LLM returned no text')
    content = re.sub(r'<think>.*?</think>', '', content, flags=re.S).strip()
    if content.startswith('```'):
        content = content.split('\n', 1)[-1].rsplit('```', 1)[0].strip()
    try:
        return normalize_result(json.loads(content))
    except json.JSONDecodeError as error:
        raise ValueError('The LLM did not return valid JSON') from error


def fingerprint(asset_id, entry, path, model):
    payload = {'source': source_version(path.rsplit('/', 1)[-1]),
               'crops': {o: saved_crop(entry, o) for o in ORIENTATIONS},
               'model': model, 'prompt': PROMPT_VERSION}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def current_targets(entry):
    return {o: entry[o]['uploaded']['asset_id'] for o in ORIENTATIONS
            if saved_crop(entry, o) and not needs_upload(entry, o)
            and (entry[o].get('uploaded') or {}).get('asset_id')}


def metadata_view(entry, path, model):
    record = entry.get('metadata') or {}
    if not any(saved_crop(entry, o) for o in ORIENTATIONS):
        return {'status': 'uncropped'}
    targets = current_targets(entry)
    expected = fingerprint('', entry, path, model)
    stale = record.get('fingerprint') != expected
    applied = record.get('applied') or {}
    if record.get('error') and record.get('error_fingerprint') == expected:
        status = 'error'
    elif not record.get('current') or stale:
        status = 'needs analysis'
    elif record.get('needs_review'):
        status = 'needs review'
    elif not targets:
        status = 'pending upload'
    elif any((applied.get(remote_id) or {}).get('revision') != record.get('revision')
             for remote_id in targets.values()):
        status = 'needs apply'
    elif any(saved_crop(entry, o) and o not in targets for o in ORIENTATIONS):
        status = 'pending upload'
    else:
        status = 'applied'
    return {'status': status, 'suggestion': record.get('suggestion'),
            'current': record.get('current'), 'edited': record.get('edited') or {},
            'revision': record.get('revision', 0), 'error': record.get('error'),
            'model': record.get('model'), 'analyzed_at': record.get('analyzed_at'),
            'targets': targets, 'needs_review': bool(record.get('needs_review')),
            'stale': stale, 'manual_hold': bool(record.get('manual_hold'))}


def save_result(asset_id, fingerprint_value, model, result):
    now = datetime.now(timezone.utc).isoformat()
    def change(entry):
        record = entry.setdefault('metadata', {})
        old = record.get('current') or {}
        edited = record.get('edited') or {}
        current = {field: old[field] if edited.get(field) and field in old else result[field]
                   for field in ('tags', 'description')}
        changed = current != old
        old_fingerprint = record.get('fingerprint')
        record.update(fingerprint=fingerprint_value, model=model, prompt_version=PROMPT_VERSION,
                      suggestion=result, current=current, edited=edited, analyzed_at=now,
                      needs_review=bool(any(edited.values()) and old and old_fingerprint != fingerprint_value), error=None,
                      error_fingerprint=None,
                      revision=record.get('revision', 0) + (1 if changed or not old else 0))
    _update_entry(asset_id, change)


def save_draft(asset_id, result, review=False):
    result = normalize_result(result)
    def change(entry):
        record = entry.get('metadata')
        if not record or not record.get('current'):
            raise ValueError('Generate metadata before editing it')
        if record['current'] != result:
            record['revision'] = record.get('revision', 0) + 1
        record['current'] = result
        suggestion = record.get('suggestion') or {}
        record['edited'] = {field: result[field] != suggestion.get(field) for field in ('tags', 'description')}
        record['manual_hold'] = True
        if review:
            record['needs_review'] = False
        record['error'] = None
        record['error_fingerprint'] = None
    _update_entry(asset_id, change)


def use_suggestion(asset_id):
    def change(entry):
        record = entry.get('metadata') or {}
        if not record.get('suggestion'):
            raise ValueError('No AI suggestion is available')
        if record.get('current') != record['suggestion']:
            record['revision'] = record.get('revision', 0) + 1
        record['current'] = record['suggestion']
        record['edited'] = {}
        record['manual_hold'] = True
        record['needs_review'] = False
        record['error'] = None
        record['error_fingerprint'] = None
    _update_entry(asset_id, change)


def set_error(asset_id, error, attempted_fingerprint=None):
    _update_entry(asset_id, lambda entry: entry.setdefault('metadata', {}).update(
        error=str(error)[:500], error_fingerprint=attempted_fingerprint))


def analyze(asset_id, path, config, force=False):
    with image_lock(asset_id):
        entry = read_all_crop_metadata().get(asset_id, {})
        if not any(saved_crop(entry, o) for o in ORIENTATIONS):
            raise ValueError('This image has no saved crops')
        expected = fingerprint(asset_id, entry, path, config['model'])
        if not force and (entry.get('metadata') or {}).get('fingerprint') == expected and (entry.get('metadata') or {}).get('current'):
            return False
        content = []
        for orientation in ORIENTATIONS:
            crop = saved_crop(entry, orientation)
            if crop:
                image = render_image(path, crop, max_size=(1024, 1024), metadata=False)
                content.append({'type': 'text', 'text': f'{orientation} crop'})
                content.append({'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,' + base64.b64encode(image).decode()}})
        body = {'model': config['model'], 'stream': False, 'messages': [{'role': 'user', 'content':
                [{'type': 'text', 'text': PROMPT}, *content]}]}
        if config.get('reasoning_effort'):
            body['reasoning_effort'] = config['reasoning_effort']
        if config.get('max_tokens'):
            body['max_tokens'] = config['max_tokens']
        headers = {'Authorization': f"Bearer {config['api_key']}"} if config.get('api_key') else {}
        response = requests.post(config['base_url'].rstrip('/') + '/chat/completions',
                                 json=body, headers=headers, timeout=(5, 180))
        response.raise_for_status()
        try:
            reply = response.json()['choices'][0]['message']['content']
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise ValueError('The LLM returned an unexpected response') from error
        result = parse_reply(reply)
        save_result(asset_id, expected, config['model'], result)
        return True


def list_models(config):
    headers = {'Authorization': f"Bearer {config['api_key']}"} if config.get('api_key') else {}
    response = requests.get(config['base_url'].rstrip('/') + '/models', headers=headers, timeout=(5, 15))
    response.raise_for_status()
    return [item['id'] for item in response.json().get('data', []) if isinstance(item, dict) and item.get('id')]


def apply_metadata(asset_id, path, model, immich, overwrite=False):
    """Apply the current image-level draft to current crop assets, checkpointing each write."""
    with image_lock(asset_id):
        entry = read_all_crop_metadata().get(asset_id, {})
        record = entry.get('metadata') or {}
        current = record.get('current')
        if not current or record.get('fingerprint') != fingerprint(asset_id, entry, path, model):
            raise ValueError('Generate metadata for the current crops first')
        if record.get('needs_review'):
            raise ValueError('Review the edited metadata after the crop changed')
        targets = current_targets(entry)
        if not targets:
            raise ValueError('Upload a saved crop before applying metadata')
        current_ids = set(targets.values())
        _update_entry(asset_id, lambda item: item.setdefault('metadata', {}).update(
            applied={key: value for key, value in
                     (item.get('metadata', {}).get('applied') or {}).items() if key in current_ids}))
        desired = normalize_result(current)
        available = {item.get('name', '').casefold(): item for item in immich.get_tags() if isinstance(item, dict)}
        revision = record.get('revision', 0)
        for remote_id in dict.fromkeys(targets.values()):
            entry = read_all_crop_metadata().get(asset_id, {})
            applied = ((entry.get('metadata') or {}).get('applied') or {}).get(remote_id) or {}
            if applied.get('revision') == revision:
                continue
            details = immich.get_asset_details(remote_id)
            remote_description = (details.get('exifInfo') or {}).get('description') or details.get('description') or ''
            if remote_description != desired['description'] and not overwrite:
                if (applied.get('description') is None and remote_description) or (
                        applied.get('description') is not None and remote_description != applied['description']):
                    raise ValueError('Immich description changed outside this app; review and choose overwrite')
            remote_tags = {tag['id'] for tag in (details.get('tags') or [])
                           if isinstance(tag, dict) and tag.get('id')}
            owned = set(applied.get('owned_tags') or [])
            desired_ids = set()
            for name in desired['tags']:
                tag = available.get(name.casefold())
                if not tag:
                    tag = immich.create_tag(name)
                    if not tag.get('id'):
                        raise ValueError('Immich did not return a tag ID')
                    available[name.casefold()] = tag
                tag_id = tag['id']
                desired_ids.add(tag_id)
                if tag_id not in remote_tags:
                    immich.tag_asset(tag_id, remote_id)
                    remote_tags.add(tag_id)
                    owned.add(tag_id)
                    _checkpoint(asset_id, remote_id, owned, applied.get('description'), None)
            for tag_id in sorted(owned - desired_ids):
                if tag_id in remote_tags:
                    immich.untag_asset(tag_id, remote_id)
                owned.remove(tag_id)
                _checkpoint(asset_id, remote_id, owned, applied.get('description'), None)
            if remote_description != desired['description']:
                immich.update_description(remote_id, desired['description'])
            _checkpoint(asset_id, remote_id, owned, desired['description'], revision)
        _update_entry(asset_id, lambda item: item.setdefault('metadata', {}).update(
            error=None, error_fingerprint=None, manual_hold=False))


def _checkpoint(asset_id, remote_id, owned, description, revision):
    def change(entry):
        record = entry.setdefault('metadata', {})
        record.setdefault('applied', {})[remote_id] = {
            'owned_tags': sorted(owned), 'description': description, 'revision': revision,
            'at': datetime.now(timezone.utc).isoformat()}
    _update_entry(asset_id, change)
