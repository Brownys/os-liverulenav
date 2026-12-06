"""
    Off-box tests for anchor / UPnP (miniupnpd) parsing in lib/pfnat.py

    run: python -m unittest discover -s tests -v
"""
import os
import sys
import unittest

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'liverulenav'))

from lib import pfnat  # noqa: E402

# formats as matched by the UPnP plugin's status_upnp.php (pfctl -P -a miniupnpd -s nat / -s rules)
RDR = ('rdr pass on pppoe0 inet proto udp from any to any port = 3074 keep state '
       'label "PS5 3074 UDP" rtable 0 -> 172.16.10.60 port 3074')
PASS = ('pass in quick on pppoe0 inet proto udp from any to 172.16.10.60 port = 3074 '
        'keep state label "PS5 3074 UDP" rtable 0')
PCP = ('rdr pass on pppoe0 inet proto tcp from any to any port = 40000 keep state '
       'label "PCP MAP 0123456789abcdef01234567" rtable 0 -> 172.16.10.61 port 4000')
LEASES = """UDP:3074:172.16.10.60:3074:1796600000:PS5 3074 UDP
TCP:40000:172.16.10.61:4000:0:PCP MAP 0123456789abcdef01234567
garbage line
"""


class TestUpnp(unittest.TestCase):
    def test_numbered_listing(self):
        listing = '@0 %s\n  [ Evaluations: 1 ]\n@1 %s\n' % (RDR, PCP)
        self.assertEqual(sorted(pfnat.parse_pfctl_numbered(listing)), [0, 1])

    def test_rdr_rule(self):
        info = pfnat.parse_upnp_rule(RDR)
        self.assertEqual((info['internal_ip'], info['internal_port'], info['external_port'], info['protocol']),
                         ('172.16.10.60', '3074', '3074', 'UDP'))
        self.assertEqual(info['description'], 'UPnP IGD / PS5 3074 UDP')

    def test_pass_rule(self):
        info = pfnat.parse_upnp_rule(PASS)
        self.assertEqual((info['internal_ip'], info['internal_port'], info['external_port']),
                         ('172.16.10.60', '3074', None))

    def test_pcp_description_and_port_translation(self):
        info = pfnat.parse_upnp_rule(PCP)
        self.assertEqual(info['description'], 'PCP (nonce 0123456789abcdef01234567)')
        self.assertEqual((info['external_port'], info['internal_port']), ('40000', '4000'))

    def test_leases(self):
        leases = pfnat.parse_upnp_leases(LEASES)
        self.assertEqual(len(leases), 2)
        lease = pfnat.find_lease(leases, pfnat.parse_upnp_rule(RDR))
        self.assertEqual(lease['expires'], 1796600000)
        self.assertEqual(pfnat.find_lease(leases, pfnat.parse_upnp_rule(PCP))['expires'], 0)
        # pass rules carry no external port, still unique here
        self.assertIsNotNone(pfnat.find_lease(leases, pfnat.parse_upnp_rule(PASS)))

    def test_real_box_rules_with_log_and_nat_counterpart(self):
        # pfctl -a miniupnpd -s nat on OPNsense 26.7 (os-upnp, packet logging enabled)
        nat = ('nat log quick on pppoe0 inet proto udp from 172.16.10.60 port = 9308 to any keep state '
               'label "172.16.10.60:9308 to 9308 (UDP)" rtable 0 -> 203.0.113.14 port 9308')
        rdr = ('rdr pass log quick on pppoe0 inet proto udp from any to any port = 9308 keep state '
               'label "172.16.10.60:9308 to 9308 (UDP)" rtable 0 -> 172.16.10.60 port 9308')
        for text in (nat, rdr):
            info = pfnat.parse_upnp_rule(text)
            self.assertEqual((info['internal_ip'], info['internal_port'], info['external_port'], info['protocol']),
                             ('172.16.10.60', '9308', '9308', 'UDP'), text)
            self.assertEqual(info['interface'], 'pppoe0')
        lease = pfnat.find_lease(pfnat.parse_upnp_leases('UDP:9308:172.16.10.60:9308:0:x\n'),
                                 pfnat.parse_upnp_rule(nat))
        self.assertEqual(lease['expires'], 0)
        rules = pfnat.parse_pfctl_rules('@0 %s\n@0 %s\n' % (nat, rdr))
        self.assertIn(0, rules['nat'])
        self.assertIn(0, rules['rdr'])

    def test_port_parsing_stops_before_rule_options(self):
        # "keep state label ..." must not end up in the port specification
        info = pfnat.parse_pf_rule(PASS)
        self.assertEqual(info['to_port'], '= 3074')
        checks = pfnat.validate_packet(PASS, {'interface': 'pppoe0', 'ipversion': '4', 'protoname': 'udp',
                                              'src': '1.2.3.4', 'dst': '172.16.10.60', 'dstport': '3074'})
        self.assertTrue(all(c['result'] == 'ok' for c in checks), checks)


if __name__ == '__main__':
    unittest.main()
