"""Merges the CheatDevicePS2 database and pcsx2_cheats_collection into one cheats.zip of pnach files.

usage: build_cheats.py CheatDatabase.txt COLLECTION_DIR GameIndex.yaml patches.zip cheats.zip

CheatDatabase.txt is from https://github.com/root670/CheatDevicePS2 (7d9c525a3a83) and COLLECTION_DIR is a checkout of
https://github.com/xs1l3n7x/pcsx2_cheats_collection (6cb57b55939f). The database's codes are for US discs and name a game
by its title only, so a game is packed only when its title leads to one program: one US disc (or several with the same
CRC) with one known CRC.
"""
import collections, glob, os, re, sys, zipfile

DB, COLLECTION, GAMEINDEX, PATCHES, OUT = sys.argv[1:6]
CODE = re.compile(r'^([0-9A-Fa-f]{8}) ([0-9A-Fa-f]{8})$')
CODELIKE = re.compile(r'^[0-9A-Fa-fxXyYzZ?*]{6,9}\s+[0-9A-Fa-fxXyYzZ?*]{6,9}$')
ENABLE = re.compile(r'^(?:enable|activate|activation) cod|^\(m\)', re.I)
VERSION = re.compile(r'\bv(?:er(?:sion)?)?\.? ?\d\.\d|\bversion \d|\bv[12]\b', re.I)
RAM = 0x02000000
drop = collections.Counter()
stats = collections.Counter()


def check(lines):
    """None if the core runs these lines as a cheat device would, else the reason it doesn't."""
    i = 0
    while i < len(lines):
        a, d = lines[i]
        t = a >> 28
        addr, two = a & 0x0FFFFFFF, False
        if t in (0, 1, 2):
            if (t == 1 and addr & 1) or (t == 2 and addr & 3):
                return 'unaligned address'
        elif t == 3:
            kind = a >> 16
            if kind not in (0x3000, 0x3010, 0x3020, 0x3030, 0x3040, 0x3050):
                return 'unsupported code type'
            addr, two = d, kind in (0x3040, 0x3050)
        elif t == 4:
            two = True
            count, step = d >> 16, (d & 0xFFFF) * 4
            if addr & 3:
                return 'unaligned address'
            if not count or addr + (count - 1) * step >= RAM:
                return 'address outside RAM'
        elif t == 5:
            two = True
            if i + 1 < len(lines) and (lines[i + 1][0] & 0x0FFFFFFF) + d > RAM or addr + d > RAM:
                return 'address outside RAM'
        elif t == 6:
            two = True
            if i + 1 < len(lines):
                more = (lines[i + 1][0] & 0xFFFF) or 1
                if lines[i + 1][0] >> 16 > 2:
                    return 'unsupported code type'
                i += more // 2  # further pointer levels, two to a line
        elif t == 7:
            if (d >> 20) & 0xF > 5:
                return 'unsupported code type'
        elif t in (0xD, 0xE):
            if t == 0xE:
                addr = d & 0x0FFFFFFF
                cond, size, skip = d >> 28, (a >> 24) & 0xF, (a >> 16) & 0xFF
            else:
                cond, size, skip = (d >> 20) & 0xF, (d >> 16) & 0xF, d >> 24
            if cond > 5 or size > 1:
                return 'unsupported code type'
            if size == 0 and addr & 1:
                return 'unaligned address'
            if i + 1 >= len(lines):
                return 'condition without its codes'
        else:
            return 'unsupported code type'
        if addr >= RAM:
            return 'address outside RAM'
        i += 2 if two else 1
    return 'incomplete code' if i > len(lines) else None


def clean(name):
    name = re.sub(r'\s+', ' ', name.replace('\\', '/').replace('[', '(').replace(']', ')')).strip(' -:')
    return ''.join(c for c in name if 32 <= ord(c) < 127)


def finish(raw, source):
    """raw: [(heading, name, lines or None if it has placeholders)] -> checked, unique cheats."""
    out, names, bodies = [], collections.Counter(), {}
    for heading, name, lines in raw:
        stats[source + ' read'] += 1
        why = 'placeholder code' if lines is None else 'for one version of the game' if VERSION.search(name) else check(lines)
        if why:
            drop[why] += 1
            continue
        body = tuple(lines)
        if body in bodies:
            drop['same codes twice in a game'] += 1
            continue
        full = (heading + '\\' + name) if heading else name
        bodies[body] = full
        out.append((full, body))
    count = collections.Counter(n.lower() for n, _ in out)
    seen, result = collections.Counter(), []
    for n, b in out:
        k = n.lower()
        seen[k] += 1
        result.append((n if count[k] == 1 else '%s (%d)' % (n, seen[k]), b))
    return result


def parse_db(text):
    games = {}
    parts = re.split(r'^"(.+?)"\s*$', text.replace('\r', ''), flags=re.M)
    for title, body in zip(parts[1::2], parts[2::2]):
        blocks, name, lines = [], None, []
        for l in [x.strip() for x in body.split('\n')] + [None]:
            if l == '':
                continue
            m = l and CODE.match(l)
            if m:
                if lines is not None:
                    lines.append((int(m[1], 16), int(m[2], 16)))
            elif l and CODELIKE.match(l):
                lines = None
            else:
                if name is not None:
                    blocks.append((name, lines))
                name, lines = l, []
        heading, enable, raw, broken, versioned = '', [], [], False, False
        for n, ls in blocks:
            if ENABLE.search(n):
                # 9 and F lines (and the delay after one) place a cheat device's hook, which an emulator has no use for.
                rest = [c for c in ls or [] if c[0] >> 28 not in (9, 0xF) and c[0] != 0xB0000001]
                if VERSION.search(n):
                    versioned = True
                if rest:
                    # What the game needs besides the hook goes in front of every cheat after it.
                    if check(rest):
                        broken = True
                    enable += rest
            elif ls == []:
                heading = clean(n)
            else:
                kept = None if ls is None else [c for c in ls if c[0] >> 28 != 9]
                if kept != []:
                    raw.append((heading, clean(n), None if kept is None else enable + kept))
        if broken:
            drop['needs an enable code the core cannot run'] += len(raw)
            continue
        if versioned:
            stats['games dropped: several versions'] += 1
            continue
        games[title] = finish(raw, 'CheatDevice')
    return games


def parse_pnach(text):
    raw, name, lines, author = [], None, [], ''
    def flush():
        if name is None or not lines:
            return
        # The collection writes one group per line: put a cheat back together.
        if raw and raw[-1][1] == name and raw[-1][2] is not None and None not in lines:
            raw[-1] = ('', name, raw[-1][2] + lines)
        else:
            raw.append(('', name, None if None in lines else list(lines)))
    grouped = re.search(r'^\[', text, re.M)
    for l in text.replace('\r', '').split('\n'):
        if not grouped and l.startswith('//'):
            flush()
            name, lines = clean(re.sub(r' by [^()]*$', '', l[2:])), []
            continue
        l = l.split('//')[0].strip()
        if l.startswith('[') and l.endswith(']'):
            flush()
            name, lines = '\\'.join(filter(None, (clean(x) for x in l[1:-1].split('\\')))), []
            continue
        if l.startswith('author='):
            author = l[7:].strip()
        m = re.match(r'patch\s*=\s*\d+\s*,\s*(\w+)\s*,\s*([0-9A-Fa-f]{1,8})\s*,\s*(\w+)\s*,\s*([0-9A-Fa-f]{1,8})$', l, re.I)
        if m:
            kind = m[3].lower()
            a, d = int(m[2], 16), int(m[4], 16)
            if m[1].upper() == 'EE' and kind == 'extended':
                lines.append((a, d))
            elif m[1].upper() == 'EE' and kind in ('word', 'short', 'byte') and a < RAM:
                lines.append((a | {'word': 2, 'short': 1, 'byte': 0}[kind] << 28, d))
            else:
                lines.append(None)
        elif l.startswith('patch'):
            lines.append(None)
    flush()
    raw = [r for r in raw if not (r[1] and ENABLE.search(r[1]) and (r[2] is None or check(r[2])))]
    return raw, author


def norm(title):
    t = title.lower().replace('&', ' and ').replace("'", '')
    t = re.sub(r'\((?:version|v) ?[\d.]+\)', '', t)
    m = re.match(r'^(.*), (the|a|an)\b(.*)$', t)
    if m:
        t = m[2] + ' ' + m[1] + m[3]
    t = re.sub(r'[^a-z0-9]+', ' ', t).strip()
    t = re.sub(r'\bvol\b', 'volume', re.sub(r'^(the|a|an) ', '', t))
    return t.replace(' ', '')


# The game database: which US discs have a given title.
gi, us = {}, collections.defaultdict(set)
for s, b in re.findall(r'^([A-Z]{4}-\d{5}):\n((?:  .*\n)+)', open(GAMEINDEX, encoding='utf-8').read(), re.M):
    name = (re.search(r'^  name: "?([^"\n]+)', b, re.M) or [0, ''])[1]
    region = (re.search(r'^  region: "?([^"\n]+)', b, re.M) or [0, ''])[1]
    gi[s] = (name, region)
    if region == 'NTSC-U' and not re.match(r'SLUS-2[89]', s) and not re.search(r'demo|beta|trial|preview|prototype|sampler', name, re.I):
        us[norm(re.sub(r'\[[^\]]*\]', '', name))].add(s)

# Which CRCs each disc is known to have, and the reverse.
crcs, owner = collections.defaultdict(set), collections.defaultdict(set)
for n in zipfile.ZipFile(PATCHES).namelist():
    m = re.match(r'([A-Z]{4}-\d{5})_([0-9A-Fa-f]{8})\.pnach$', os.path.basename(n))
    if m:
        crcs[m[1]].add(m[2].upper())
        owner[m[2].upper()].add(m[1])

db = parse_db(open(DB, encoding='utf-8', errors='replace').read())
versions = collections.Counter(norm(t) for t in db)
collection_serial, custom = collections.defaultdict(set), []
for f in sorted(glob.glob(os.path.join(COLLECTION, 'cheats', '*.pnach'))):
    text = open(f, encoding='utf-8', errors='replace').read()
    m = re.match(r'^(?:([A-Z]{4}-\d{5})_)?([0-9A-Fa-f]{8})\.pnach$', os.path.basename(f))
    if not m:
        stats['collection files dropped: no CRC'] += 1
        continue
    serial, crc = m[1], m[2].upper()
    title = (re.search(r'^gametitle=(.*?)(?: \[|$)', text, re.M) or [0, ''])[1].strip()
    if 'CheatDevicePS2(codes)' in text:
        # The same codes as the database, under a disc found by title: only the disc is news.
        if serial and gi.get(serial, ('', ''))[1] == 'NTSC-U':
            crcs[serial].add(crc)
            owner[crc].add(serial)
            collection_serial[title.lower()].add(serial)
        else:
            stats['collection files dropped: US codes on another region'] += 1
        continue
    custom.append((serial, crc, title, text))

def writes(cheats):
    return {a & 0x0FFFFFFF for _, body in cheats for a, _ in body if a >> 28 in (0, 1, 2)}


us_writes = {norm(t): writes(cheats) for t, cheats in db.items()}
files = {}
for title, cheats in db.items():
    key = norm(title)
    if not cheats:
        stats['games without a usable cheat'] += 1
        continue
    if versions[key] > 1 or re.search(r'\(version|\bv\d\.\d', title, re.I):
        stats['games dropped: several versions'] += 1
        continue
    serials = us.get(key) or collection_serial.get(title.lower(), set())
    if not serials:
        stats['games dropped: no US disc with that title'] += 1
        continue
    # Several discs are fine only when they are known to boot the same program.
    if len({frozenset(crcs.get(s, ())) for s in serials}) > 1:
        stats['games dropped: several US discs'] += 1
        continue
    known = crcs.get(next(iter(serials)), set())
    if len(known) != 1:
        stats['games dropped: ' + ('several revisions' if known else 'CRC not known')] += 1
        continue
    crc = next(iter(known))
    for serial in serials:
        if (serial, crc) in files:
            stats['games dropped: two entries for a disc'] += 1
            files[(serial, crc)] = None
        else:
            files[(serial, crc)] = (title, {'CheatDevicePS2': list(cheats)})
files = {k: v for k, v in files.items() if v}

for serial, crc, title, text in custom:
    raw, author = parse_pnach(text)
    cheats = finish(raw, 'collection')
    if not cheats:
        stats['collection files dropped: nothing usable'] += 1
        continue
    owners = owner.get(crc, set())
    if not owners:
        stats['collection files dropped: CRC of no known disc'] += 1
        continue
    if serial and serial not in owners:
        stats['collection files dropped: CRC of another disc'] += 1
        continue
    if not any(gi.get(o, ('', ''))[1] == 'NTSC-U' for o in owners) and \
            writes(cheats) & us_writes.get(norm(title), set()):
        stats['collection files dropped: US codes on another region'] += 1
        continue
    stats['collection files with codes of their own'] += 1
    if len({norm(gi.get(o, (o,))[0]) for o in owners}) > 1 and not serial:
        stats['collection files dropped: CRC of several games'] += 1
        continue
    hit = [k for k in files if k[1] == crc]
    if len(hit) > 1:
        stats['collection files dropped: several discs'] += 1
        continue
    if not hit:
        key = (next(iter(owners)) if len(owners) == 1 else None, crc)
        files[key] = (title, {author or 'pcsx2_cheats_collection': cheats})
        continue
    have = files[hit[0]][1]['CheatDevicePS2']
    bodies = {b for _, b in have}
    short = lambda n: re.sub(r'[^a-z0-9]+', '', n.split('\\')[-1].lower())
    fresh = [(n, b) for n, b in cheats if b not in bodies]
    drop['in both sources'] += len(cheats) - len(fresh)
    clash = {short(n) for n, _ in have} & {short(n) for n, _ in fresh}
    drop['same name, different codes in the two sources'] += sum(short(n) in clash for n, _ in have + fresh)
    files[hit[0]][1]['CheatDevicePS2'] = [c for c in have if short(c[0]) not in clash]
    files[hit[0]][1][author or 'pcsx2_cheats_collection'] = [c for c in fresh if short(c[0]) not in clash]

CREDITS = """Cheats bundled with ARMSX2-nx, converted from:
- CheatDevicePS2 by root670 and its contributors (GPL-3.0): https://github.com/root670/CheatDevicePS2
- pcsx2_cheats_collection by xs1l3n7x: https://github.com/xs1l3n7x/pcsx2_cheats_collection
"""
total = 0
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    def put(name, text):
        info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, text)
    put('CREDITS.txt', CREDITS)
    for (serial, crc), (title, sources) in sorted(files.items(), key=lambda kv: (kv[0][0] or '', kv[0][1])):
        out, used = ['gametitle=' + (clean(title) or clean(gi.get(serial, ('',))[0]) or serial or crc), ''], set()
        for author, cheats in sources.items():
            for n, body in cheats:
                label = n
                i = 2
                while label.lower() in used:
                    label, i = '%s (%d)' % (n, i), i + 1
                used.add(label.lower())
                out += ['[%s]' % label, 'author=' + author]
                out += ['patch=1,EE,%08X,extended,%08X' % c for c in body] + ['']
                total += 1
        if used:
            put(('%s_%s.pnach' % (serial, crc)) if serial else crc + '.pnach', '\n'.join(out))
            stats['games packed'] += 1
for k, v in sorted(stats.items()):
    print('%6d %s' % (v, k))
print('cheats dropped:')
for k, v in drop.most_common():
    print('%6d %s' % (v, k))
print('%d cheats, %d bytes' % (total, os.path.getsize(OUT)))
