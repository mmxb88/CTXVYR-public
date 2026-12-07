"""Experimental authenticated frames, independent of Win32 transport.

Instantiate only after successful mutual proof with fresh session nonces.
Single caller per endpoint; no encryption or key provisioning.
"""
import hmac
import re
import struct

MAX_PAYLOAD = 4096
MAX_SEQUENCE = (1 << 64) - 1
HEADER = struct.Struct('!4sQI')
MAGIC = b'CXF1'
TAG_SIZE = 32
DOMAIN = b'CTXVYR-R192-FRAME-V1\x00'
NAME = re.compile(r'\\\\\.\\pipe\\ctxvyr-r192-[0-9a-f]{32}', re.ASCII)


def derive(key, name, cn, sn):
    if type(key) is not bytes or len(key) != 32:
        raise ValueError('32-byte key required')
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ValueError('invalid pipe name')
    if any(type(n) is not bytes or len(n) != 32 for n in (cn, sn)):
        raise ValueError('32-byte session nonces required')
    transcript = name.encode('ascii') + b'\x00' + cn + sn
    return tuple(hmac.digest(key, DOMAIN + label + b'\x00' + transcript, 'sha256')
                 for label in (b'C2S', b'S2C'))


class FrameError(ValueError):
    pass


class Endpoint:
    """Stateful, strictly ordered, fail-closed frame codec. No transport I/O."""
    def __init__(self, key, name, cn, sn, role):
        if role not in ('client', 'server'):
            raise ValueError('invalid role')
        c2s, s2c = derive(key, name, cn, sn)
        self._send, self._recv = (c2s, s2c) if role == 'client' else (s2c, c2s)
        self._tx = self._rx = 0
        self.closed = False

    def close(self):
        self.closed = True
        self._send = self._recv = b''  # not guaranteed memory erasure

    def _check_open(self):
        if self.closed:
            raise FrameError('endpoint closed')

    def _reject(self, reason):
        self.close()
        raise FrameError(reason)

    def encode(self, payload):
        self._check_open()
        if type(payload) is not bytes or len(payload) > MAX_PAYLOAD:
            self._reject('invalid payload')
        if self._tx >= MAX_SEQUENCE:
            self._reject('send sequence exhausted')
        body = HEADER.pack(MAGIC, self._tx, len(payload)) + payload
        frame = body + hmac.digest(self._send, body, 'sha256')
        self._tx += 1
        return frame

    def decode(self, frame):
        self._check_open()
        if type(frame) is not bytes or not HEADER.size + TAG_SIZE <= len(frame) <= HEADER.size + MAX_PAYLOAD + TAG_SIZE:
            self._reject('invalid frame size')
        body, tag = frame[:-TAG_SIZE], frame[-TAG_SIZE:]
        if not hmac.compare_digest(tag, hmac.digest(self._recv, body, 'sha256')):
            self._reject('authentication failed')
        magic, seq, length = HEADER.unpack_from(body)
        if magic != MAGIC or length != len(body) - HEADER.size:
            self._reject('invalid header')
        if self._rx >= MAX_SEQUENCE or seq != self._rx:
            self._reject('unexpected sequence')
        self._rx += 1
        return body[HEADER.size:]
