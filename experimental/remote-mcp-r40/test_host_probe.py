import json
import unittest
from unittest.mock import patch
import host_probe as m


class Tests(unittest.TestCase):
    def test_fail_closed(self):
        with patch.object(m.sys, 'platform', 'linux'), patch.object(m, 'read', return_value=None):
            r = m.collect()
            self.assertIsNone(r['active_swap_entries'])
            self.assertIsNone(r['any_visible_noswap_tmpfs'])
            self.assertIsNone(r['systemd_pid1'])
            self.assertFalse(r['production_ready'])

    def test_noswap_and_privacy(self):
        data = {'/proc/meminfo': 'MemTotal: 8192 kB\nMemAvailable: 4096 kB', '/proc/swaps': 'Filename Type Size Used Priority\n/private/secret file 1 0 -2', '/proc/1/comm': 'systemd\n', '/proc/self/mountinfo': '1 2 0:1 / /private/secret rw - tmpfs tmpfs rw,noswap'}
        with patch.object(m.sys, 'platform', 'linux'), patch.object(m, 'read', side_effect=data.get):
            r = m.collect()
            self.assertTrue(r['any_visible_noswap_tmpfs'])
            self.assertEqual(r['active_swap_entries'], 1)
            self.assertEqual(r['memory_total_mib'], 8)
            self.assertTrue(r['systemd_pid1'])
            self.assertFalse(r['runtime_tmpfs_qualified'])
            self.assertNotIn('secret', json.dumps(r))

    def test_nonlinux(self):
        with patch.object(m.sys, 'platform', 'win32'), patch.object(m.shutil, 'which', return_value=None), patch.object(m, 'read') as read:
            r = m.collect()
            read.assert_not_called()
            self.assertFalse(r['linux'])
            self.assertIsNone(r['systemd_pid1'])

    def test_tmpfs_without_noswap(self):
        with patch.object(m.sys, 'platform', 'linux'), patch.object(m, 'read', return_value='1 2 0:1 / /tmp rw - tmpfs tmpfs rw'):
            self.assertFalse(m.collect()['any_visible_noswap_tmpfs'])


if __name__ == '__main__':
    unittest.main()
