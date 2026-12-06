"""
    Off-box tests for the translation rule resolver (src/opnsense/scripts/liverulenav/lib/pfnat.py)

    run: python -m unittest discover -s tests -v
"""
import os
import sys
import unittest

# keep src/ free of __pycache__, everything below src/ is packaged
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'liverulenav'))

from lib import pfnat  # noqa: E402


def fixture(name):
    with open(os.path.join(HERE, 'fixtures', name), encoding='utf-8') as fh:
        return fh.read()


PS5_LINE = 'nat on pppoe0 inet proto udp from $PS5_IPs to any -> (pppoe0:0) static-port # PS5 Outbound'

# what nat_rule_map.php emits for the fixture configuration (two identical "PS5 Outbound" rules on purpose)
CONFIG_LINES = [
    {'line': PS5_LINE, 'source': 'snat', 'uuid': 'aaaaaaaa-0000-4000-8000-000000000001', 'descr': 'PS5 Outbound',
     'prio': 50, 'order': 0, 'derived': False},
    {'line': 'nat on pppoe0 inet proto {tcp udp} from {172.16.20.0/24,fd00::/64} to any -> (pppoe0:0) '
             'port 1024:65535 # Guests',
     'source': 'snat', 'uuid': 'aaaaaaaa-0000-4000-8000-000000000002', 'descr': 'Guests', 'prio': 50, 'order': 1,
     'derived': False},
    {'line': 'nat on pppoe0 inet from (igb1:network) to any port 500 -> (pppoe0:0) static-port '
             '# Automatic outbound rule',
     'source': 'auto_snat', 'uuid': None, 'descr': 'Automatic outbound rule', 'prio': 200, 'order': 2,
     'derived': False},
    {'line': 'rdr on pppoe0 inet proto tcp from any to (pppoe0) port $WebPorts -> $LAN_Servers # Web servers',
     'source': 'dnat', 'uuid': 'bbbbbbbb-0000-4000-8000-000000000001', 'descr': 'Web servers', 'prio': 600,
     'order': 3, 'derived': False},
    {'line': 'nat on igb1 inet proto tcp from (igb1:network) to $LAN_Servers port $WebPorts -> (igb1) '
             'port 1024:65535 # Web servers',
     'source': 'dnat', 'uuid': 'bbbbbbbb-0000-4000-8000-000000000001', 'descr': 'Web servers', 'prio': 600,
     'order': 4, 'derived': True},
    {'line': PS5_LINE, 'source': 'dnat', 'uuid': 'cccccccc-0000-4000-8000-000000000001', 'descr': 'PS5 Outbound',
     'prio': 600, 'order': 5, 'derived': False},
]


class TestParsing(unittest.TestCase):
    def setUp(self):
        self.macros, self.entries = pfnat.parse_rules_debug(fixture('rules.debug'))
        self.pf = pfnat.parse_pfctl_rules(fixture('pfctl_nat.txt'))

    def test_rule_kind(self):
        self.assertEqual(pfnat.rule_kind('no nat proto carp all'), 'nat')
        self.assertEqual(pfnat.rule_kind('rdr-anchor "miniupnpd"'), 'rdr')
        self.assertEqual(pfnat.rule_kind('binat on igb0 from 10.0.0.1 to any -> 1.2.3.4'), 'binat')
        self.assertIsNone(pfnat.rule_kind('pass in quick on igb1 all'))

    def test_pfctl_numbering_per_kind(self):
        self.assertEqual(len(self.pf['nat']), 11)
        self.assertEqual(len(self.pf['rdr']), 4)
        self.assertTrue(self.pf['nat'][2].startswith('nat on pppoe0 inet proto udp from <PS5_IPs>'))
        self.assertTrue(self.pf['rdr'][0].startswith('rdr-anchor'))

    def test_rules_debug_skips_disabled_and_filter_rules(self):
        lines = [e['line'] for e in self.entries]
        self.assertFalse(any('disabled rule' in line for line in lines))
        self.assertFalse(any(line.startswith('pass') for line in lines))
        self.assertEqual(self.macros['WebPorts'], '{ 80 443 }')

    def test_expansion_count(self):
        self.assertEqual(pfnat.expansion_count('nat on pppoe0 inet proto udp from $PS5_IPs to any', self.macros), 1)
        # {tcp udp} x {v4, v6->skipped for inet}
        self.assertEqual(pfnat.expansion_count(
            'nat on pppoe0 inet proto {tcp udp} from {172.16.20.0/24,fd00::/64} to any -> (pppoe0:0)',
            self.macros), 2)
        self.assertEqual(pfnat.expansion_count(
            'rdr on pppoe0 inet proto tcp from any to (pppoe0) port $WebPorts -> $LAN_Servers', self.macros), 2)
        # "0 <> 65535" is one port item
        self.assertEqual(pfnat.expansion_count('rdr on em0 proto tcp to any port $EmptyPorts -> 1.2.3.4',
                                               self.macros), 1)
        # target pools are not expanded
        self.assertEqual(pfnat.expansion_count('nat on em0 from any to any -> { 1.1.1.1 2.2.2.2 } round-robin',
                                               self.macros), 1)

    def test_alignment_consistent(self):
        for kind in ('nat', 'rdr'):
            result = pfnat.align(self.entries, self.macros, kind, self.pf[kind])
            self.assertTrue(result['consistent'], (kind, result['generated'], result['loaded']))

    def test_pair_check_all_consistent(self):
        for kind in ('nat', 'rdr'):
            alignment = pfnat.align(self.entries, self.macros, kind, self.pf[kind])
            self.assertEqual(pfnat.verify_alignment(self.entries, self.macros, alignment, self.pf[kind]), {})

    def test_pair_check_detects_compensating_count_errors(self):
        # same number of rules (sum check passes), but two rules swapped: PS5 vs. guest rule
        pf = dict(self.pf['nat'])
        pf[2], pf[3] = pf[3], pf[2]
        alignment = pfnat.align(self.entries, self.macros, 'nat', pf)
        self.assertTrue(alignment['consistent'])
        broken = pfnat.verify_alignment(self.entries, self.macros, alignment, pf)
        self.assertIn(2, broken)
        self.assertIn('proto', broken[2])

    def test_pair_check_target_and_interface(self):
        rule = 'nat on pppoe0 inet proto udp from $PS5_IPs to any -> (pppoe0:0) static-port'
        self.assertEqual(pfnat.pair_check(self.pf['nat'][2], rule, self.macros), [])
        self.assertIn('target', pfnat.pair_check(self.pf['nat'][2], rule.replace('(pppoe0:0)', '(igb0:0)'),
                                                 self.macros))
        self.assertIn('interface', pfnat.pair_check(self.pf['nat'][2], rule.replace('on pppoe0', 'on igb0'),
                                                    self.macros))
        # anchors
        self.assertEqual(pfnat.pair_check('nat-anchor "natearly/*" all', 'nat-anchor "natearly/*"', {}), [])
        self.assertIn('anchor', pfnat.pair_check('nat-anchor "nattail/*" all', 'nat-anchor "natearly/*"', {}))

    def test_alignment_detects_mismatch(self):
        pf = dict(self.pf['nat'])
        del pf[max(pf)]
        self.assertFalse(pfnat.align(self.entries, self.macros, 'nat', pf)['consistent'])


class TestPS5Example(unittest.TestCase):
    """ example 6.4 of the requirements: nat, pppoe0, rulenr 4 in that installation """

    def setUp(self):
        self.macros, self.entries = pfnat.parse_rules_debug(fixture('rules.debug'))
        self.pf = pfnat.parse_pfctl_rules(fixture('pfctl_nat.txt'))
        self.packet = {'interface': 'pppoe0', 'ipversion': '4', 'protoname': 'udp', 'src': '172.16.10.60',
                       'dst': '198.51.100.20', 'srcport': '52929', 'dstport': '22222'}

    def resolve(self, nr):
        alignment = pfnat.align(self.entries, self.macros, 'nat', self.pf['nat'])
        idx, _offset = alignment['map'][nr]
        return idx, pfnat.match_config(self.entries, idx, CONFIG_LINES)

    def test_resolves_to_first_ps5_rule(self):
        idx, match = self.resolve(2)
        self.assertEqual(self.entries[idx]['descr'], 'PS5 Outbound')
        self.assertEqual(match['status'], 'matched')
        self.assertEqual(match['item']['uuid'], 'aaaaaaaa-0000-4000-8000-000000000001')

    def test_identical_line_resolves_by_occurrence(self):
        _idx, match = self.resolve(9)
        self.assertEqual(match['status'], 'matched')
        self.assertEqual(match['item']['uuid'], 'cccccccc-0000-4000-8000-000000000001')

    def test_logging_toggle_keeps_identity(self):
        # logging enabled in config.xml (saved, not yet applied): generated text gains "log"
        lines = [dict(c) for c in CONFIG_LINES]
        lines[0]['line'] = lines[0]['line'].replace('nat on', 'nat log on')
        alignment = pfnat.align(self.entries, self.macros, 'nat', self.pf['nat'])
        match = pfnat.match_config(self.entries, alignment['map'][2][0], lines)
        self.assertEqual(match['status'], 'matched')
        self.assertEqual(match['item']['uuid'], 'aaaaaaaa-0000-4000-8000-000000000001')
        # ... and the pending change of exactly this rule is recognized
        idx = alignment['map'][2][0]
        self.assertFalse(pfnat.unchanged_since_load(match['item'], self.entries[idx]))
        _idx, unchanged = self.resolve(2)
        self.assertTrue(pfnat.unchanged_since_load(unchanged['item'], self.entries[idx]))
        self.assertFalse(pfnat.unchanged_since_load(None, self.entries[idx]))

    def test_expanded_rule_maps_to_generating_line(self):
        for nr in (3, 4):
            idx, match = self.resolve(nr)
            self.assertEqual(self.entries[idx]['descr'], 'Guests')
            self.assertEqual(match['item']['uuid'], 'aaaaaaaa-0000-4000-8000-000000000002')

    def test_reflection_rule_is_derived(self):
        _idx, match = self.resolve(8)
        self.assertEqual(match['item']['source'], 'dnat')
        self.assertTrue(match['item']['derived'])

    def test_unattributed_line_falls_back_to_description(self):
        # second automatic outbound line is missing from CONFIG_LINES -> fuzzy by description
        _idx, match = self.resolve(6)
        self.assertEqual(match['status'], 'probable')

    def test_packet_validation(self):
        tables = {('PS5_IPs', '172.16.10.60'): True}
        checks = pfnat.validate_packet(self.pf['nat'][2], self.packet, lambda t, a: tables.get((t, a), False))
        self.assertTrue(all(c['result'] == 'ok' for c in checks), checks)
        # same packet cannot have matched the guest rule
        checks = pfnat.validate_packet(self.pf['nat'][4], self.packet)
        self.assertIn('fail', [c['result'] for c in checks])

    def test_stale_rule_number_detected_by_validation(self):
        # rule @2 after a reload is something else: protocol mismatch must be reported
        checks = pfnat.validate_packet(self.pf['nat'][3], self.packet)
        self.assertIn(('protocol', 'fail'), [(c['name'], c['result']) for c in checks])


class TestPortAndAddress(unittest.TestCase):
    def test_ports(self):
        self.assertTrue(pfnat.port_matches('= 500', '500'))
        self.assertTrue(pfnat.port_matches('1024:65535', '2000'))
        self.assertFalse(pfnat.port_matches('1024:65535', '80'))
        self.assertTrue(pfnat.port_matches('0 <> 65535', '0') is False)
        self.assertIsNone(pfnat.port_matches('= no-such-service', '500'))
        self.assertTrue(pfnat.port_matches(None, ''))

    def test_addresses(self):
        self.assertTrue(pfnat.address_matches('172.16.0.0/12', '172.16.10.60'))
        self.assertFalse(pfnat.address_matches('!172.16.0.0/12', '172.16.10.60'))
        self.assertIsNone(pfnat.address_matches('(igb1:network)', '172.16.10.60'))
        self.assertIsNone(pfnat.address_matches('<PS5_IPs>', '172.16.10.60'))
        # real pfctl -vv output (OPNsense 26.7) carries the table entry count
        tester = {('PS5_IPs', '172.16.10.60'): True}
        self.assertTrue(pfnat.address_matches('<PS5_IPs:2>', '172.16.10.60', lambda t, a: tester.get((t, a))))


if __name__ == '__main__':
    unittest.main()
