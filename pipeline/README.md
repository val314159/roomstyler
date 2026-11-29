# RoomStyler demo pipeline

Single-image editor, stub processing only. Keep separate from the existing model applications.

```bash
bash install.sh
./run.sh
# http://localhost:8993
```

Set `PORT=8994` to change the port. Use a trusted local network only: no login, user separation, or access controls. One active image is shared by all open tabs. Reloading a browser recovers current server state; restarting the server does not recover it.

Fixed sequence: upload, removal, restyling, virtual staging, finishing. Run or skip each stage. Run stays on its stage; skip advances. Earlier stage navigation is nondestructive. Successful reruns or skips reset all later stages; failures retain previous outputs. Download refers to the selected result. Original is immutable until successful replacement. Image history shows actual completed outputs only.

All four `stages/*.py` modules export `process(src, dst, original, options)` where paths are pathlib Paths and options is a dictionary. Removal receives `options['mask']` as a path to a white-on-black PNG. Each must write a valid image to `dst` or raise an exception. The stub copies bytes. Uploads are normalized to RGB PNG with EXIF rotation; real stages should preserve geometry and write PNG. No model code is imported. Stage output is normalized to the incoming image's dimensions and RGB PNG format if needed. Avoid producing geometrically distorted or cropped output in real processors; resizing cannot restore missing geometry.

The processor may optionally return a JSON-serializable dictionary. For staging/restyling, return `{"prompt": prompt}`. For ImageFinisher, use the real `report.to_dict()` (see below). Returning `None` remains supported. Stubs copy the input unchanged, report prepared prompts, and never claim real correction metrics.

Restyling uses the exact presets from the supplied starter `styles.py`. Blank `options["prompt"]` means use the preset. Seed 42, guidance 1.0 and 1024 maximum resolution follow the starter backend; strength 0.5 and the other advanced controls are retained UI choices, not verified settings from that starter (it exposed only the style dropdown). Some controls may require implementation in the real model adapter. VirtualStager uses the original `room_type`, `style`, `furnishing`, `custom_notes`, and `seed` fields and exact prompt builder. The original prototype defaults are restored. The generated prompt is available under stage settings after running.

For real ImageFinisher, replace the stub body with the equivalent of:

```python
from PIL import Image
from finisher import finish  # your existing module, on the Python path

def process(src, dst, original, options):
    with Image.open(original) as ref, Image.open(src) as image:
        result, report = finish(ref, image)
        result.save(dst)
    return report.to_dict()
```

`POST /run/<n>` now sends multipart form data: `options` is a JSON string, `mask` is a PNG file for removal. No base64 JSON body. The UI restores committed settings when navigating, and the lightbox supports zoom and drag/pan.

HTTP handles commands and images; a persistent `/ws` sends full authoritative state snapshots. The server has a single active job guard and spawns a greenlet for the stub; it sleeps cooperatively for 0.8 seconds before processing. No thread or job queue. Native blocking model inference may stall the event loop: if so, use `gevent.get_hub().threadpool.apply(processor, args)` **only for the blocking stage call**, keeping state mutations and WebSocket publication on the gevent hub. CUDA model loading and inference may need a dedicated native worker depending on the model. Do not assume greenlets provide GPU concurrency.

## Checks

`python -m unittest discover -s tests` tests state, successful reruns, skipped stages, and failures. Browser acceptance: upload a picture; paint mask; run removal; skip restyling; run staging and finishing; navigate backwards; rerun staging; verify finishing resets; download selected image; refresh; reconnect. Stub output should be identical to its input.
