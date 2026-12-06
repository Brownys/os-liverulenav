"""
    Translations: every catalog covers exactly the texts of the controller, and every text key the
    dialog (liverulenav.js) uses is provided by ResolveController::stringsAction().

    run: python -m unittest discover -s tests -v
"""
import gettext
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
JS = os.path.join(ROOT, 'src', 'opnsense', 'www', 'js', 'diagnostics', 'fw_log', 'liverulenav.js')
CONTROLLER = os.path.join(ROOT, 'src', 'opnsense', 'mvc', 'app', 'controllers', 'OPNsense', 'LiveRuleNav',
                          'Api', 'ResolveController.php')
MO = os.path.join(ROOT, 'src', 'share', 'locale', 'de_DE', 'LC_MESSAGES', 'liverulenav.mo')


class TestTranslations(unittest.TestCase):
    def test_catalogs_complete(self):
        proc = subprocess.run([sys.executable, '-B', os.path.join(ROOT, 'lang', 'compile.py'), '--check'],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_js_keys_defined(self):
        with open(JS, encoding='utf-8') as fh:
            js = fh.read()
        with open(CONTROLLER, encoding='utf-8') as fh:
            src = fh.read()
        block = src[src.index('public function stringsAction'):]
        block = block[:block.index('];')]
        defined = set(re.findall(r"^\s*'([a-z_]+)' => gettext\(", block, re.M))
        used = set(re.findall(r"\bt\('([a-z_]+)'\)", js))
        # dynamic keys: status_<status>, flag_<flag>
        used |= {'status_' + s for s in re.findall(r"^\s*(\w+): 'label-", js, re.M)}
        used.discard('status_historical')
        used.discard('status_auto_generated')
        self.assertEqual(sorted(used - defined), [])

    def test_compiled_catalog_matches_source(self):
        with open(MO, 'rb') as fh:
            catalog = gettext.GNUTranslations(fh)
        self.assertEqual(catalog.gettext('Associated Rule'), 'Zugehörige Regel')
        self.assertIn('%s', catalog.gettext("Enable logging for rule '%s'? The change is saved and needs to be "
                                            "applied."))


if __name__ == '__main__':
    unittest.main()
