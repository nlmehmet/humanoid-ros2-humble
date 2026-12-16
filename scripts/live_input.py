"""Loopback browser input, with a wall-clock watchdog independent of Gazebo."""
import json
import math
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from live_gait import LIMITS, ZERO

TIMEOUT = .35
KEYS = ('WS', 'AD', 'QE')


def decode(packet):
    """Return a bounded body velocity and the active source."""
    keys = packet['keys']
    axes = packet['axes']
    if (type(keys) is not str or not set(keys) <= set('WSADQE')
            or type(axes) is not list or len(axes) != 3
            or not all(type(x) in (int, float) and -1 <= x <= 1 for x in axes)
            or type(packet['enable']) is not bool):
        raise ValueError('Invalid controls')
    if keys:
        raw = [(a in keys) - (b in keys) for a, b in KEYS]
        source = 'keyboard'
    elif packet['enable']:
        raw = [-axes[1], -axes[0], -axes[2]]
        source = 'gamepad'
    else:
        return ZERO, 'neutral'
    axis = max(range(3), key=lambda i: abs(raw[i]))
    amount = abs(raw[axis])
    if amount <= .2:
        return ZERO, 'neutral'
    # Smallest opening still has a measurable swing and a usable support base.
    speed = math.copysign(LIMITS[axis] * (.65 + .35 * (amount - .2) / .8), raw[axis])
    return tuple(speed if i == axis else 0. for i in range(3)), source


class Controls:
    decode = staticmethod(decode)

    def __init__(self):
        self.lock = threading.Lock()
        self.last = -math.inf
        self.client = None
        self.finished = False
        self.stop('waiting')
        self.status = {}

    def stop(self, reason):
        self.velocity, self.source, self.armed = ZERO, reason, False

    def expire(self, now):
        if now - self.last >= TIMEOUT:
            self.stop('timeout')
            self.client = None

    def receive(self, packet, now):
        with self.lock:
            self.expire(now)
            client = packet.get('client')
            if type(client) is not str or not client:
                raise ValueError('Missing client')
            if self.client and self.client != client:
                return {'busy': True}
            self.client, self.last = client, now
            try:
                velocity, source = self.decode(packet)
                action = packet['action']
                if action not in ('stop', 'drive', 'finish'):
                    raise ValueError('Invalid action')
            except (ValueError, KeyError):
                self.stop('invalid')
                raise
            self.finished |= action == 'finish'
            if self.finished or action != 'drive':
                self.stop('finish' if self.finished else 'stop')
            elif self.armed or (not packet['keys'] and not packet['enable']):
                self.armed = True
                self.velocity, self.source = velocity, source
            return dict(self.status, armed=self.armed, source=self.source,
                        velocity=self.velocity, finished=self.finished)

    def read(self, now):
        with self.lock:
            self.expire(now)
            return self.velocity, self.source, self.finished


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    disable_nagle_algorithm = True

    def log_message(self, *args):
        pass

    def reply(self, content, kind):
        self.send_response(200)
        self.send_header('Content-Type', kind)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        if self.path != '/' or self.headers.get('Host') != self.server.host:
            return self.send_error(404)
        self.reply(self.server.page, 'text/html; charset=utf-8')

    def do_POST(self):
        if (self.path != '/drive' or self.headers.get('Host') != self.server.host
                or self.headers.get('Origin') != 'http://' + self.server.host
                or self.headers.get('Content-Type') != 'application/json'):
            return self.send_error(403)
        try:
            n = int(self.headers.get('Content-Length', 0))
            if not 0 < n <= 1024:
                raise ValueError()
            packet = json.loads(self.rfile.read(n))
            if type(packet) is not dict:
                raise ValueError()
            state = self.server.controls.receive(packet, time.monotonic())
        except (KeyError, ValueError, RecursionError):
            return self.send_error(400)
        self.reply(json.dumps(state, allow_nan=False).encode(), 'application/json')


class Panel(ThreadingHTTPServer):
    def __init__(self, port, controls, page='teleop.html', handler=Handler):
        self.controls = controls
        self.page = Path(__file__).with_name(page).read_bytes()
        super().__init__(('127.0.0.1', port), handler)
        self.host = '127.0.0.1:' + str(self.server_port)

    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(2.)  # Keep idle browser connections separate from the input lease.
        return sock, addr

    def start(self):
        threading.Thread(target=self.serve_forever, args=(.1,), daemon=True).start()
        print(f'Open http://{self.host}/ in one browser tab', flush=True)
