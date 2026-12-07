"""Conservative Windows path syntax gate; not a filesystem trust decision."""
import ntpath
import re

_RESERVED = re.compile(r'(?i)^(?:CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³]|CONIN\$|CONOUT\$)(?:\..*)?$')


def components(path):
    """Accept only explicit local drive paths in a restricted syntax subset."""
    if not isinstance(path, str) or len(path) > 240 or not re.fullmatch(r'[A-Za-z]:\\.*', path):
        raise ValueError('absolute local drive path required')
    if '/' in path or any(ord(c) < 32 or ord(c) > 126 for c in path):
        raise ValueError('unsupported path characters')
    tail = path[3:]
    parts = tail.split('\\') if tail else []
    for part in parts:
        if (not part or part in ('.', '..') or part.endswith((' ', '.'))
                or not re.fullmatch(r'[A-Za-z0-9_.-]+', part)
                or _RESERVED.fullmatch(part)):
            raise ValueError('ambiguous or reserved path component')
    return path[:2].upper() + '\\', tuple(parts)


def child_path(root, candidate):
    """Lexical descendant test only; no symlink, ACL or identity guarantees."""
    drive, parent = components(root)
    other, parts = components(candidate)
    if (drive != other or len(parts) <= len(parent)
            or parts[:len(parent)] != parent):
        raise ValueError('candidate is not a strict lexical descendant')
    return ntpath.join(drive, *parts)


def attribute_gate(attributes):
    """Refuse reparse points and device attributes, even for directories."""
    if type(attributes) is not int or not 0 < attributes < 0xffffffff:
        raise ValueError('invalid attributes')
    if attributes & (0x400 | 0x40):
        raise ValueError('reparse point or device refused')
    return {'directory': bool(attributes & 0x10), 'filesystem_trust_verified': False}
