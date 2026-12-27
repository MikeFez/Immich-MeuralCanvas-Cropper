"""Serve synthetic data for browser regressions; never contacts a live server."""
import os
from unittest.mock import Mock
from pathlib import Path
from PIL import Image
from support import ASSET, load_isolated_app, seed_image

if __name__ == '__main__':
    temporary, application = load_isolated_app()
    seed_image(application)
    seed_image(application, '22222222-2222-4222-8222-222222222222')
    # Odd dimensions exercise preview rounding and mapping to original pixels.
    Image.new('RGB', (4097, 3073), 'navy').save(
        Path(application.config.INPUT_FOLDER, '22222222-2222-4222-8222-222222222222.jpg'))
    application.immich_handler.upload_asset = Mock(return_value='test-uploaded')
    application.immich_handler.remove_from_input_album = Mock(return_value={'success': True})
    application.immich_handler.sync_input_images = Mock(return_value=[])
    application.immich_handler.get_album_assets = Mock(return_value=[])
    if os.environ.get('METADATA_BROWSER_FIXTURE') == '1':
        from utils import file_handler, metadata_workflow
        from support import PORTRAIT, LANDSCAPE
        file_handler.save_crop(ASSET, 'portrait', PORTRAIT)
        file_handler.save_crop(ASSET, 'landscape', LANDSCAPE)
        file_handler.mark_uploaded(ASSET, 'portrait', 'crop-portrait', PORTRAIT, application.config.SIZES['portrait'])
        file_handler.mark_uploaded(ASSET, 'landscape', 'crop-landscape', LANDSCAPE, application.config.SIZES['landscape'])
        application.config.settings['metadata'].update(base_url='http://llm.invalid/v1', model='vision-test')
        path = str(Path(application.config.INPUT_FOLDER, f'{ASSET}.jpg'))
        entry = file_handler.read_all_crop_metadata()[ASSET]
        metadata_workflow.save_result(ASSET, metadata_workflow.fingerprint(ASSET, entry, path, 'vision-test'),
                                      'vision-test', {'tags': ['forest', 'lake'], 'description': 'A lake beside trees.'})
    application.app.run(host='127.0.0.1', port=5087, threaded=True, use_reloader=False)
