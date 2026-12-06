"""
    Off-box tests for ruleset snapshots (src/opnsense/scripts/liverulenav/lib/snapshots.py)

    run: python -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import time
import unittest

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'liverulenav'))

from lib import pfnat, snapshots  # noqa: E402
from test_pfnat import CONFIG_LINES, fixture  # noqa: E402

try:
    import fcntl  # noqa: F401
    HAS_FCNTL = True
except ImportError:
    HAS_FCNTL = False


def period(loaded_at, digest='d', consistent=True):
    return {'loaded_at': loaded_at, 'digest': digest, 'consistent': consistent, 'trigger': 'reload'}


class TestSelectPeriod(unittest.TestCase):
    def setUp(self):
        self.index = [period(1000, 'a'), period(2000, 'b'), period(3000, 'c')]

    def test_picks_ruleset_active_at_log_time(self):
        entry, ambiguous = snapshots.select_period(self.index, 2500)
        self.assertEqual(entry['digest'], 'b')
        self.assertFalse(ambiguous)

    def test_before_first_snapshot_is_unknown(self):
        self.assertEqual(snapshots.select_period(self.index, 500), (None, False))

    def test_close_to_a_reload_is_ambiguous(self):
        self.assertTrue(snapshots.select_period(self.index, 2002)[1])   # just after load of b
        self.assertTrue(snapshots.select_period(self.index, 2998)[1])   # just before load of c
        self.assertFalse(snapshots.select_period(self.index, 2500)[1])

    def test_missed_snapshot_is_never_attributed_to_previous_ruleset(self):
        # reload at 2500 happened (marker) but no snapshot was taken
        merged = snapshots.timeline(self.index, [1000, 2000, 2500, 3000])
        entry, _ambiguous = snapshots.select_period(merged, 2700)
        self.assertEqual(entry['loaded_at'], 2500)
        self.assertIsNone(entry['digest'])

    def test_prune_keeps_latest(self):
        index = [period(t) for t in (10, 20, 30)]
        self.assertEqual([e['loaded_at'] for e in snapshots.prune(index, now=10 ** 9)], [30])
        self.assertEqual(len(snapshots.prune([period(t) for t in range(300)], now=300)), snapshots.KEEP_MAX)


class TestBuildMapping(unittest.TestCase):
    def test_mapping_of_fixture(self):
        macros, entries = pfnat.parse_rules_debug(fixture('rules.debug'))
        pf_rules = pfnat.parse_pfctl_rules(fixture('pfctl_nat.txt'))
        mapping = snapshots.build_mapping(entries, macros, pf_rules, CONFIG_LINES)
        self.assertTrue(mapping['consistent'])
        ps5 = mapping['kinds']['nat']['rules']['2']
        self.assertEqual(ps5['status'], 'matched')
        self.assertEqual(ps5['item']['uuid'], 'aaaaaaaa-0000-4000-8000-000000000001')
        self.assertEqual(mapping['kinds']['nat']['rules']['9']['item']['uuid'],
                         'cccccccc-0000-4000-8000-000000000001')
        # deterministic digest: identical rulesets share one stored file
        self.assertEqual(snapshots.digest(mapping),
                         snapshots.digest(snapshots.build_mapping(entries, macros, pf_rules, CONFIG_LINES)))

    def test_swapped_rules_make_mapping_inconsistent(self):
        macros, entries = pfnat.parse_rules_debug(fixture('rules.debug'))
        pf_rules = pfnat.parse_pfctl_rules(fixture('pfctl_nat.txt'))
        pf_rules['nat'][2], pf_rules['nat'][3] = pf_rules['nat'][3], pf_rules['nat'][2]
        mapping = snapshots.build_mapping(entries, macros, pf_rules, CONFIG_LINES)
        self.assertFalse(mapping['consistent'])
        self.assertIn('proto', mapping['kinds']['nat']['rules']['2']['pair_check'])


@unittest.skipUnless(HAS_FCNTL, 'store needs POSIX file locking')
class TestStore(unittest.TestCase):
    def test_record_dedup_and_markers(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = snapshots.Store(tmp)
            mapping = {'consistent': True, 'kinds': {}}
            # recent timestamps: record() prunes against the real clock (14 days retention)
            now = int(time.time())
            first = store.record(now - 3000, mapping, 'reload')
            second = store.record(now - 2000, mapping, 'reload')
            self.assertEqual(first, second)
            self.assertEqual(len([n for n in os.listdir(tmp) if n.startswith('map_')]), 1)
            with open(os.path.join(tmp, 'loads'), 'w') as fh:
                fh.write('%d\n%d\n%d\n' % (now - 3000, now - 2000, now - 1000))
            self.assertEqual([e['digest'] is None for e in store.timeline()], [False, False, True])

    def test_record_prunes_expired_periods(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = snapshots.Store(tmp)
            mapping = {'consistent': True, 'kinds': {}}
            store.record(1000, mapping, 'reload')
            store.record(int(time.time()), mapping, 'reload')
            self.assertEqual(len(store.index()), 1)


if __name__ == '__main__':
    unittest.main()
