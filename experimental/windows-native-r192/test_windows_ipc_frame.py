import hmac
import unittest

import windows_ipc_frame as f

KEY = b'k' * 32
NAME = r'\\.\pipe\ctxvyr-r192-' + 'a' * 32
CN, SN = b'c' * 32, b's' * 32


def pair(key=KEY, name=NAME, cn=CN, sn=SN):
    return (f.Endpoint(key, name, cn, sn, 'client'),
            f.Endpoint(key, name, cn, sn, 'server'))


class Frames(unittest.TestCase):
    def test_bidirectional_sequence(self):
        c, s = pair()
        for i in range(10):
            data = bytes([i])
            self.assertEqual(s.decode(c.encode(data)), data)
            self.assertEqual(c.decode(s.encode(data[::-1])), data)

    def test_boundaries(self):
        c, s = pair()
        for data in (b'', b'x' * f.MAX_PAYLOAD):
            self.assertEqual(s.decode(c.encode(data)), data)
        self.assertEqual(len(c.encode(b'')), 48)

    def test_invalid_payload(self):
        for data in (b'x' * (f.MAX_PAYLOAD + 1), 'text', bytearray(b'x')):
            c, _ = pair()
            with self.assertRaises(f.FrameError):
                c.encode(data)
            self.assertTrue(c.closed)

    def test_tampering(self):
        for offset in (0, 4, 12, 16, -1):
            c, s = pair()
            frame = bytearray(c.encode(b'abc'))
            frame[offset] ^= 1
            with self.assertRaisesRegex(f.FrameError, 'authentication'):
                s.decode(bytes(frame))
            self.assertTrue(s.closed)

    def test_replay(self):
        c, s = pair()
        frame = c.encode(b'one')
        self.assertEqual(s.decode(frame), b'one')
        with self.assertRaisesRegex(f.FrameError, 'sequence'):
            s.decode(frame)
        with self.assertRaisesRegex(f.FrameError, 'closed'):
            s.decode(c.encode(b'two'))

    def test_reorder(self):
        c, s = pair()
        c.encode(b'first')
        with self.assertRaisesRegex(f.FrameError, 'sequence'):
            s.decode(c.encode(b'second'))

    def test_direction(self):
        c, _ = pair()
        with self.assertRaisesRegex(f.FrameError, 'authentication'):
            c.decode(c.encode(b'reflected'))

    def test_session_binding(self):
        for kwargs in ({'key': b'z' * 32}, {'name': NAME[:-1] + 'b'},
                       {'cn': b'x' * 32}, {'sn': b'y' * 32}):
            c, _ = pair()
            _, s = pair(**kwargs)
            with self.assertRaisesRegex(f.FrameError, 'authentication'):
                s.decode(c.encode(b'old session'))

    def test_size_and_type(self):
        c, _ = pair()
        frame = c.encode(b'x')
        for bad in (b'', frame[:20], frame + b'x' * 4096, bytearray(frame)):
            _, s = pair()
            with self.assertRaises(f.FrameError):
                s.decode(bad)
            self.assertTrue(s.closed)

    def test_authenticated_invalid_header(self):
        key, _ = f.derive(KEY, NAME, CN, SN)
        for magic, length in ((b'BAD1', 1), (f.MAGIC, 2)):
            _, s = pair()
            body = f.HEADER.pack(magic, 0, length) + b'x'
            with self.assertRaisesRegex(f.FrameError, 'header'):
                s.decode(body + hmac.digest(key, body, 'sha256'))

    def test_sequence_exhaustion(self):
        c, s = pair()
        c._tx = s._rx = f.MAX_SEQUENCE - 1
        self.assertEqual(s.decode(c.encode(b'last')), b'last')
        with self.assertRaisesRegex(f.FrameError, 'exhausted'):
            c.encode(b'never')
        key, _ = f.derive(KEY, NAME, CN, SN)
        body = f.HEADER.pack(f.MAGIC, f.MAX_SEQUENCE, 0)
        with self.assertRaisesRegex(f.FrameError, 'sequence'):
            s.decode(body + hmac.digest(key, body, 'sha256'))

    def test_explicit_close(self):
        c, s = pair()
        frame = s.encode(b'x')
        c.close()
        c.close()
        with self.assertRaises(f.FrameError):
            c.encode(b'x')
        with self.assertRaises(f.FrameError):
            c.decode(frame)

    def test_invalid_parameters(self):
        for args in ((b'x', NAME, CN, SN, 'client'),
                     (KEY, 'remote', CN, SN, 'client'),
                     (KEY, NAME, b'x', SN, 'client'),
                     (KEY, NAME, CN, b'x', 'client'),
                     (KEY, NAME, CN, SN, 'other')):
            with self.assertRaises(ValueError):
                f.Endpoint(*args)


if __name__ == '__main__':
    unittest.main()
