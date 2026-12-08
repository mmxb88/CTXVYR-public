import tempfile
import unittest
from pathlib import Path
from runtime_probe import mount_gate, probe

HEADER = 'Filename Type Size Used Priority\n'
MOUNT = '1 2 0:1 / /run/private rw - tmpfs tmpfs rw,noswap'


class Tests(unittest.TestCase):
    def test_exact_mount(self):
        self.assertTrue(mount_gate('/run/private', MOUNT, HEADER)['mount_gate_passed'])

    def test_unrelated_mount(self):
        self.assertFalse(mount_gate('/run/other', MOUNT, HEADER)['mount_gate_passed'])

    def test_swap_enabled_without_noswap(self):
        r = mount_gate('/run/private', MOUNT.replace(',noswap', ''), HEADER + '/swap file 1 0 -2')
        self.assertFalse(r['mount_gate_passed'])
        self.assertFalse(r['no_active_swap'])

    def test_duplicate_mount(self):
        self.assertFalse(mount_gate('/run/private', MOUNT + '\n' + MOUNT, HEADER)['mount_gate_passed'])

    def test_escaped_path(self):
        self.assertTrue(mount_gate('/run/my space', MOUNT.replace('/run/private', r'/run/my\040space'), HEADER)['mount_gate_passed'])

    def test_unknown_swap(self):
        self.assertFalse(mount_gate('/run/private', MOUNT, '')['swap_status_known'])

    def test_real_unmounted_directory_and_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            self.assertFalse(probe(str(p))['local_runtime_gate_passed'])
            link = p / 'link'
            link.symlink_to(p, target_is_directory=True)
            self.assertFalse(probe(str(link))['private_directory'])
            self.assertFalse(probe(str(p))['production_ready'])


if __name__ == '__main__':
    unittest.main()
