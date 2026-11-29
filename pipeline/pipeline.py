from pathlib import Path
from uuid import uuid4
from PIL import Image, ImageOps
from stages import remove, restyle, stage, finish


class Pipeline:
    def __init__(self, directory):
        self.root = Path(directory)
        self.root.mkdir(exist_ok=True, parents=True)
        self.original = None
        self.steps = [None] * 4
        self.busy = None
        self.error = None
        self.revision = 0

    def snapshot(self):
        return dict(original=self.original, steps=self.steps, busy=self.busy,
                    error=self.error, latest=self.latest(), revision=self.revision)

    def latest(self):
        if not self.original:
            return 0
        for i, step in enumerate(self.steps, 1):
            if step is None:
                return i
        return 4

    def input(self, n):
        return next((s['output'] for s in reversed(self.steps[:n-1])
                     if s and s['output']), self.original)

    def validate(self, n):
        if self.busy is not None:
            raise ValueError('Processing is already running.')
        if not self.original or n not in (1, 2, 3, 4) or n > self.latest():
            raise ValueError('Complete or skip earlier stages first.')

    def upload(self, stream):
        if self.busy is not None:
            raise ValueError('Wait for processing to finish.')
        name = f'{uuid4().hex}-original.png'
        with Image.open(stream) as image:
            if image.width * image.height > 24_000_000:
                raise ValueError('Image exceeds 24 megapixels.')
            ImageOps.exif_transpose(image).convert('RGB').save(self.root / name)
        self.original = name
        self.steps = [None] * 4
        self.error = None
        self.revision += 1
        self.cleanup()

    def cleanup(self):
        keep = {self.original}
        for s in self.steps:
            if s:
                keep.update([s.get('output'), s.get('mask')])
        for p in self.root.glob('*.png'):
            if p.name not in keep:
                p.unlink(missing_ok=True)

    def commit(self, n, record):
        self.steps[n-1] = record
        self.steps[n:] = [None] * (4-n)
        self.error = None
        self.revision += 1
        self.cleanup()

    def skip(self, n):
        self.validate(n)
        self.commit(n, dict(status='skipped', output=None, options={}))

    def begin(self, n):
        self.validate(n)
        self.busy = n
        self.error = None
        self.revision += 1

    def run(self, n, options, mask=None):
        src = self.root / self.input(n)
        dst = self.root / f'{uuid4().hex}-step{n}.png'
        try:
            if n == 1:
                if not mask:
                    raise ValueError('Paint a removal mask first.')
                metadata = remove.process(src, dst, self.root / self.original,
                               dict(options, mask=str(self.root / mask)))
            elif n == 2:
                metadata = restyle.process(src, dst, self.root / self.original, options)
            elif n == 3:
                metadata = stage.process(src, dst, self.root / self.original, options)
            elif n == 4:
                metadata = finish.process(src, dst, self.root / self.original, options)
            with Image.open(src) as source:
                size = source.size
            with Image.open(dst) as result:
                result.load()
                if result.size != size or result.format != 'PNG' or result.mode != 'RGB':
                    normalized = result.convert('RGB').resize(size, Image.Resampling.LANCZOS)
                else:
                    normalized = None
            if normalized is not None:
                normalized.save(dst, format='PNG')
            if metadata is not None and not isinstance(metadata, dict):
                raise ValueError('Stage metadata must be a dictionary or None.')
            import json
            json.dumps(metadata, allow_nan=False)
            self.commit(n, dict(status='completed', output=dst.name,
                                options=options, mask=mask, metadata=metadata or {}))
        except Exception as exc:
            self.error = dict(stage=n, message=str(exc))
            dst.unlink(missing_ok=True)
            self.cleanup()
        finally:
            self.busy = None
            self.revision += 1
