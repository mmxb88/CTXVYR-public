import unittest
from persistence_probe import receipt, compare


def sample(boot='a', invocation='b', start=1, enabled='enabled', unit='ctxvyr.service'):
    output = '\n'.join(['LoadState=loaded', 'ActiveState=active', 'SubState=running',
                        'UnitFileState=' + enabled, 'InvocationID=' + invocation * 32,
                        'MainPID=7', 'ExecMainStartTimestampMonotonic=' + str(start)])
    return receipt(unit, 'system', boot * 32, output)


class Tests(unittest.TestCase):
    def test_same_boot(self):
        self.assertTrue(compare(sample(), sample(invocation='c', start=2))['same_boot_new_invocation_observed'])

    def test_new_boot(self):
        r = compare(sample(), sample(boot='c', invocation='d'))
        self.assertTrue(r['different_boot_running_invocation_observed'])
        self.assertFalse(r['windows_restart_proven'])
        self.assertFalse(r['automatic_restart_proven'])

    def test_unchanged(self):
        self.assertFalse(compare(sample(), sample())['same_boot_new_invocation_observed'])

    def test_backwards_clock(self):
        self.assertFalse(compare(sample(start=2), sample(invocation='c'))['same_boot_new_invocation_observed'])

    def test_different_unit(self):
        with self.assertRaises(ValueError):
            compare(sample(), sample(unit='ctxvyr-other.service'))

    def test_missing_properties(self):
        with self.assertRaises(ValueError):
            receipt('ctxvyr.service', 'system', 'a' * 32, 'LoadState=loaded')

    def test_disabled(self):
        self.assertFalse(compare(sample(), sample(enabled='disabled'))['enabled_in_both_observations'])

    def test_invalid_receipt(self):
        r = sample()
        r['start_monotonic_us'] = True
        with self.assertRaises(ValueError):
            compare(sample(), r)


if __name__ == '__main__':
    unittest.main()
