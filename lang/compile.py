#!/usr/bin/env python3
"""
    Compile the plugin's translation catalogs (lang/<locale>.po) into gettext .mo files at
    src/share/locale/<locale>/LC_MESSAGES/liverulenav.mo (installed to /usr/local/share/locale).

    No gettext tools needed (msgfmt is not part of OPNsense). Also checks every catalog against the
    texts the controller uses, so a new or changed text cannot be forgotten:

        python lang/compile.py          compile all catalogs
        python lang/compile.py --check  only check, exit 1 on missing / obsolete / empty entries

    Texts are kept in English in the code (gettext msgid). Translations into further languages:
    copy lang/de_DE.po to lang/<locale>.po (e.g. fr_FR) and translate the msgstr lines.
"""
import ast
import glob
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONTROLLER = os.path.join(ROOT, 'src', 'opnsense', 'mvc', 'app', 'controllers', 'OPNsense', 'LiveRuleNav',
                          'Api', 'ResolveController.php')
OUTPUT = os.path.join(ROOT, 'src', 'share', 'locale', '%s', 'LC_MESSAGES', 'liverulenav.mo')


def _unquote(text):
    return ast.literal_eval(text)


def parse_po(path):
    """ minimal .po reader: msgid / msgstr with continuation lines, no plurals or contexts """
    entries = {}
    msgid = msgstr = None
    current = None
    with open(path, encoding='utf-8') as fh:
        for raw in fh:
            line = raw.strip()
            if line.startswith('#') or not line:
                continue
            if line.startswith('msgid '):
                if msgid is not None:
                    entries[msgid] = msgstr
                msgid, msgstr, current = _unquote(line[6:]), '', 'id'
            elif line.startswith('msgstr '):
                msgstr, current = _unquote(line[7:]), 'str'
            elif line.startswith('"'):
                if current == 'id':
                    msgid += _unquote(line)
                else:
                    msgstr += _unquote(line)
    if msgid is not None:
        entries[msgid] = msgstr
    return entries


def write_mo(entries, path):
    """ GNU .mo format: header, sorted original and translation tables, strings """
    items = sorted((k, v) for k, v in entries.items() if v)
    ids = b''
    strs = b''
    offsets = []
    for msgid, msgstr in items:
        bid, bstr = msgid.encode('utf-8'), msgstr.encode('utf-8')
        offsets.append((len(ids), len(bid), len(strs), len(bstr)))
        ids += bid + b'\0'
        strs += bstr + b'\0'
    count = len(items)
    key_start = 7 * 4 + count * 16
    value_start = key_start + len(ids)
    table = []
    for id_off, id_len, str_off, str_len in offsets:
        table.append((id_len, key_start + id_off, str_len, value_start + str_off))
    output = struct.pack('<7I', 0x950412de, 0, count, 7 * 4, 7 * 4 + count * 8, 0, 0)
    output += b''.join(struct.pack('<2I', length, off) for length, off, _l, _o in table)
    output += b''.join(struct.pack('<2I', length, off) for _l, _o, length, off in table)
    output += ids + strs
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as fh:
        fh.write(output)


def controller_texts():
    """ every literal gettext('...') of the controller, the same texts xgettext -L PHP extracts """
    with open(CONTROLLER, encoding='utf-8') as fh:
        src = fh.read()
    texts = []
    for m in re.finditer(r"""gettext\(\s*(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")\s*\)""", src):
        text = m.group(1).replace("\\'", "'") if m.group(1) is not None else m.group(2)
        if text not in texts:
            texts.append(text)
    return texts


def main():
    texts = set(controller_texts())
    problems = 0
    for po in sorted(glob.glob(os.path.join(HERE, '*.po'))):
        locale = os.path.splitext(os.path.basename(po))[0]
        entries = parse_po(po)
        entries.pop('', None)
        for text in sorted(texts - set(entries)):
            print('%s: missing "%s"' % (locale, text))
            problems += 1
        for text in sorted(set(entries) - texts):
            print('%s: obsolete "%s"' % (locale, text))
            problems += 1
        for text in sorted(t for t in texts & set(entries) if not entries[t]):
            print('%s: untranslated "%s"' % (locale, text))
            problems += 1
        for text, translated in entries.items():
            if text.count('%s') != translated.count('%s') and translated:
                print('%s: placeholder mismatch "%s"' % (locale, text))
                problems += 1
        if '--check' not in sys.argv:
            header = 'Content-Type: text/plain; charset=UTF-8\n'
            write_mo(dict(entries, **{'': header}), OUTPUT % locale)
            print('%s: %d texts -> %s' % (locale, len(entries), os.path.relpath(OUTPUT % locale, ROOT)))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
