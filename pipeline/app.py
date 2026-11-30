import json
import os
from pathlib import Path
from uuid import uuid4

import gevent
from gevent.queue import Queue
from gevent.pywsgi import WSGIServer
from geventwebsocket.handler import WebSocketHandler
from bottle import Bottle, request, response, static_file, HTTPError
from PIL import Image
from pipeline import Pipeline

ROOT = Path(__file__).resolve().parent
app = Bottle()
pipeline = Pipeline(ROOT / 'outputs')
listeners = set()


def state():
    return json.loads(json.dumps(pipeline.snapshot()))


def publish():
    message = json.dumps(dict(event='state', state=state()))
    for queue in tuple(listeners):
        queue.put_nowait(message)


def failure(exc):
    response.status = 400
    return dict(error=str(exc))


@app.get('/demo.html')
def demo():
    return static_file('demo.html', root=str(ROOT / 'static'))


@app.get('/<name>.png')
def demo_png(name):
    return static_file(name+'.png', root=str(ROOT / 'static'))


@app.get('/')
def index():
    return static_file('index.html', root=str(ROOT / 'static'))


@app.get('/static/<name>')
def assets(name):
    return static_file(name, root=str(ROOT / 'static'))


@app.get('/images/<name>')
def images(name):
    return static_file(name, root=str(pipeline.root),
                       download=name if request.query.download else False)


@app.get('/state')
def get_state():
    return state()


@app.post('/upload')
def upload():
    try:
        pipeline.upload(request.files['image'].file)
    except Exception as exc:
        return failure(exc)
    publish()
    return state()


@app.post('/skip/<n:int>')
def skip(n):
    try:
        pipeline.skip(n)
    except Exception as exc:
        return failure(exc)
    publish()
    return state()


def work(n, options, mask):
    gevent.sleep(0.8)  # Demo only: allow the Running status to be seen.
    pipeline.run(n, options, mask)
    publish()


@app.post('/run/<n:int>')
def run(n):
    mask = None
    try:
        pipeline.validate(n)
        options = json.loads(request.forms.get('options', '{}'))
        if not isinstance(options, dict):
            raise ValueError('Invalid options.')
        if n == 1:
            upload = request.files.get('mask')
            if not upload:
                raise ValueError('Paint a removal mask first.')
            with Image.open(upload.file) as im:
                mask_image = im.convert('L')
                with Image.open(pipeline.root / pipeline.input(n)) as src:
                    if mask_image.size != src.size:
                        raise ValueError('Mask dimensions must match image.')
                if not mask_image.getbbox():
                    raise ValueError('Paint a removal mask first.')
                mask = f'{uuid4().hex}-mask.png'
                mask_image.save(pipeline.root / mask)
        pipeline.begin(n)
    except Exception as exc:
        if mask:
            (pipeline.root / mask).unlink(missing_ok=True)
        return failure(exc)
    publish()
    gevent.spawn(work, n, options, mask)
    return state()


@app.get('/ws')
def websocket():
    ws = request.environ.get('wsgi.websocket')
    if ws is None:
        raise HTTPError(400, 'WebSocket required')
    queue = Queue()
    listeners.add(queue)
    queue.put_nowait(json.dumps(dict(event='state', state=state())))

    def sender():
        try:
            while not ws.closed:
                ws.send(queue.get())
        except Exception:
            pass
        finally:
            ws.close()

    greenlet = gevent.spawn(sender)
    try:
        while not ws.closed and ws.receive() is not None:
            pass
    finally:
        listeners.discard(queue)
        greenlet.kill()
    return ''


if __name__ == '__main__':
    port = int(os.environ.get('PORT', '8993'))
    print(f'RoomStyler: http://localhost:{port}', flush=True)
    WSGIServer(('0.0.0.0', port), app, handler_class=WebSocketHandler).serve_forever()
