"""Generalized OrangeFox R12 vendor_boot repacker for Xiaomi zircon (mt6886).

Merges a compiled OrangeFox userspace ramdisk with any target ROM's matching
kernel modules, dtb, cmdline, and first_stage_ramdisk, applies all verified
device-tree fixes, verifies ELF .modinfo vermagic alignment, and asserts a
clean VNDRBOOT v4 roundtrip.
"""

import argparse
import hashlib
import lz4.block
import pathlib
import re
import struct
import xml.etree.ElementTree as ET

CHUNK_SIZE = 8 * 1024 * 1024  # 8 MiB (matches AOSP lz4 -l)
PART_SIZE = 67108864  # 64 MiB vendor_boot partition on zircon

DEFAULT_OFOX_VB = pathlib.Path(r'D:\zircon\OrangeFox_R12_zircon\OrangeFox-R12.0_1-Unofficial-zircon-generic_5.15.104-vendor_boot.img')
DEFAULT_DT_ROOT = pathlib.Path(r'D:\zircon\orangefox_device_xiaomi_zircon\recovery\root')
DEFAULT_LIBS_DIR = pathlib.Path(__file__).resolve().parent / 'live_fixes' / 'libs'
DEFAULT_OUT = pathlib.Path(r'D:\zircon\OrangeFox_R12_zircon\OrangeFox-R12.0_1-Unofficial-zircon-vendor_boot.img')


def decompress_lz4_legacy(data: bytes) -> bytes:
    """Decompress an AOSP legacy LZ4 ramdisk buffer."""
    assert data[:4] == b'\x02\x21\x4c\x18', f'Bad LZ4 legacy magic: {data[:4]!r}'
    pos = 4
    out = bytearray()
    n = len(data)
    while pos + 4 <= n:
        cs, = struct.unpack_from('<I', data, pos)
        pos += 4
        if cs == 0x184c2102:
            continue
        out.extend(lz4.block.decompress(data[pos:pos + cs], uncompressed_size=16 * 1024 * 1024))
        pos += cs
    return bytes(out)


def compress_lz4_legacy(raw: bytes) -> bytes:
    """Compress raw CPIO bytes into AOSP legacy LZ4 format."""
    out = bytearray(b'\x02\x21\x4c\x18')
    for off in range(0, len(raw), CHUNK_SIZE):
        blk = raw[off:off + CHUNK_SIZE]
        cblk = lz4.block.compress(blk, mode='high_compression', compression=9, store_size=False)
        out.extend(struct.pack('<I', len(cblk)))
        out.extend(cblk)
    return bytes(out)


def parse_cpio_list(cpio: bytes) -> list[dict]:
    """Parse an SVR4 newc CPIO archive into a list of entry dicts."""
    pos = 0
    items = []
    while pos + 110 <= len(cpio):
        if cpio[pos:pos + 6] != b'070701':
            raise ValueError(f'Bad cpio magic at {pos}: {cpio[pos:pos+6]!r}')
        hdr = cpio[pos:pos + 110]
        fields = [int(hdr[6 + i * 8:14 + i * 8], 16) for i in range(13)]
        _, mode, uid, gid, nlink, mtime, filesize, devmaj, devmin, rdevmaj, rdevmin, namesize, _ = fields
        nstart = pos + 110
        name = cpio[nstart:nstart + namesize - 1].decode('utf-8', 'replace')
        dstart = (nstart + namesize + 3) & ~3
        if name == 'TRAILER!!!':
            break
        items.append({
            'name': name, 'mode': mode, 'uid': uid, 'gid': gid,
            'nlink': nlink, 'mtime': mtime, 'devmaj': devmaj, 'devmin': devmin,
            'rdevmaj': rdevmaj, 'rdevmin': rdevmin,
            'data': cpio[dstart:dstart + filesize],
        })
        pos = (dstart + filesize + 3) & ~3
    return items


def write_cpio_list(items: list[dict]) -> bytes:
    """Serialize entry dicts back to 512-byte-aligned newc CPIO bytes."""
    out = bytearray()
    for idx, it in enumerate(items, 1):
        name_b = it['name'].encode('utf-8') + b'\x00'
        data = it['data']
        is_dir = (it['mode'] & 0o170000) == 0o040000
        nlink = it['nlink'] if is_dir else 1
        hdr = (
            f"070701"
            f"{idx:08x}{it['mode']:08x}{it['uid']:08x}{it['gid']:08x}"
            f"{nlink:08x}{it['mtime']:08x}{len(data):08x}"
            f"{it['devmaj']:08x}{it['devmin']:08x}{it['rdevmaj']:08x}{it['rdevmin']:08x}"
            f"{len(name_b):08x}{0:08x}"
        ).encode('ascii')
        assert len(hdr) == 110
        out.extend(hdr)
        out.extend(name_b)
        while len(out) & 3:
            out.append(0)
        out.extend(data)
        while len(out) & 3:
            out.append(0)
    tr_name = b'TRAILER!!!\x00'
    out.extend(
        f"070701{'0'*8}{'0'*8}{'0'*8}{'0'*8}{1:08x}{'0'*8}{'0'*8}{'0'*8}{'0'*8}{'0'*8}{'0'*8}{len(tr_name):08x}{'0'*8}".encode('ascii')
    )
    out.extend(tr_name)
    while len(out) % 512 != 0:
        out.append(0)
    return bytes(out)


def unpack_vb(vb_bytes: bytes) -> dict:
    """Unpack a v4 VNDRBOOT image."""
    fmt = '<8sIIIII2048sI16sIIQIIII'
    fields = struct.unpack_from(fmt, vb_bytes, 0)
    magic, hdr_ver, page_sz, k_addr, r_addr, r_sz, cmdline, tags_addr, name, hdr_sz, dtb_sz, dtb_addr, _, _, vr_tbl_ent_sz, _ = fields
    assert magic == b'VNDRBOOT' and hdr_ver == 4, f'Unexpected vendor_boot header: {magic!r} v{hdr_ver}'

    def align(sz: int) -> int:
        return ((sz + page_sz - 1) // page_sz) * page_sz

    ram_off = align(hdr_sz)
    dtb_off = ram_off + align(r_sz)
    return {
        'page_sz': page_sz, 'k_addr': k_addr, 'r_addr': r_addr,
        'cmdline': cmdline, 'tags_addr': tags_addr, 'name': name,
        'hdr_sz': hdr_sz, 'dtb_addr': dtb_addr,
        'dtb': vb_bytes[dtb_off:dtb_off + dtb_sz],
        'vr_tbl_ent_sz': vr_tbl_ent_sz,
        'items': parse_cpio_list(decompress_lz4_legacy(vb_bytes[ram_off:ram_off + r_sz])),
    }


def extract_modinfo(ko_bytes: bytes) -> tuple[str, list[str]]:
    """Return (vermagic, direct_depends_list) from a kernel module's .modinfo."""
    vm = re.findall(rb'vermagic=([^\x00]+)', ko_bytes)
    vermagic = vm[0].decode('utf-8', 'replace') if vm else ''
    deps_m = re.findall(rb'depends=([^\x00]*)', ko_bytes)
    deps = [d.decode('utf-8', 'replace').strip() for d in deps_m[0].split(b',') if d.strip()] if deps_m else []
    return vermagic, deps


def is_vermagic_compatible(mod_vm: str, target_vm: str) -> bool:
    """Allow exact match or same Android GKI KMI family (e.g. 5.15.*-android13-8-*)."""
    if mod_vm == target_vm:
        return True
    gki_re = re.compile(r'^(\d+\.\d+)\.\d+-(android\d+-\d+)-')
    m1, m2 = gki_re.match(mod_vm), gki_re.match(target_vm)
    return bool(m1 and m2 and m1.groups() == m2.groups())


def inject_extra_modules(by_name: dict[str, dict], mods_dir: pathlib.Path, target_vermagic: str) -> list[str]:
    """Inject torch/haptic modules from mods_dir in topological order with vermagic checks."""
    candidates = ['v4l2-fwnode.ko', 'v4l2-async.ko', 'v4l2-flash-led-class.ko', 'mtk_bp_thl.ko', 'flashlight.ko', 'lm3644.ko', 'zircon_lm3644.ko', 'haptic.ko', 'awinic_haptic.ko', 'haptic_hv.ko']
    present = []
    for mod in candidates:
        p = mods_dir / mod
        if not p.exists():
            continue
        raw = p.read_bytes()
        vm, deps = extract_modinfo(raw)
        assert is_vermagic_compatible(vm, target_vermagic), f'Vermagic mismatch on {mod}: got {vm!r}, expected {target_vermagic!r}'
        cpio_name = 'lib/modules/' + mod
        by_name[cpio_name] = {
            'name': cpio_name, 'mode': 0o100644, 'uid': 0, 'gid': 0,
            'nlink': 1, 'mtime': 0, 'devmaj': 0, 'devmin': 0,
            'rdevmaj': 0, 'rdevmin': 0, 'data': raw,
        }
        present.append((mod, deps))

    # Append to modules.load.recovery if missing
    mlr = by_name['lib/modules/modules.load.recovery']['data'].decode('utf-8').splitlines()
    for mod, _ in present:
        if mod not in mlr:
            mlr.append(mod)
    by_name['lib/modules/modules.load.recovery']['data'] = ('\n'.join(mlr) + '\n').encode('utf-8')

    # Build lookup of existing modules.dep + stem->filename map so we emit valid transitive deps
    existing_mods = {
        nm.split('/')[-1]: nm
        for nm in by_name
        if nm.startswith('lib/modules/') and nm.endswith('.ko')
    }
    stem_to_file = {fn[:-3].replace('-', '_'): '/' + path for fn, path in existing_mods.items()}
    dep_map: dict[str, list[str]] = {}
    mdep_lines = by_name['lib/modules/modules.dep']['data'].decode('utf-8').splitlines()
    for line in mdep_lines:
        if ':' not in line:
            continue
        k, rest = line.split(':', 1)
        dep_map[k.strip()] = [d.strip() for d in rest.split() if d.strip()]

    def resolve_deps(mod_file: str, direct_stems: list[str]) -> list[str]:
        seen = []
        for s in direct_stems:
            norm = s.replace('-', '_')
            dep_path = stem_to_file.get(norm)
            if not dep_path:
                continue
            if dep_path not in seen:
                seen.append(dep_path)
            for trans in dep_map.get(dep_path, []):
                if trans not in seen:
                    seen.append(trans)
        return seen

    mdep_set = set(dep_map.keys())
    for mod, direct_stems in present:
        key = '/lib/modules/' + mod
        full_deps = resolve_deps(mod, direct_stems)
        dep_map[key] = full_deps
        if key not in mdep_set:
            line = f'{key}:' + ((' ' + ' '.join(full_deps)) if full_deps else '')
            mdep_lines.append(line)
            mdep_set.add(key)

    by_name['lib/modules/modules.dep']['data'] = ('\n'.join(l for l in mdep_lines if l) + '\n').encode('utf-8')
    return [m for m, _ in present]


def patch_ofox_splash(by_name: dict[str, dict]) -> None:
    """Inject Maintainer: PR (@Thetradergod) credit onto OrangeFox default and SED splash screens."""
    if 'twres/splash.xml' in by_name:
        s = by_name['twres/splash.xml']['data'].decode('utf-8', 'replace')
        if 'Maintainer: PR (@Thetradergod)' not in s:
            s = s.replace(
                '<font name="recovery" filename="InterDisplay-Regular.ttf" size="52"/>',
                '<font name="recovery" filename="InterDisplay-Regular.ttf" size="52"/>\n\t\t<font name="maintainer" filename="InterDisplay-Regular.ttf" size="34"/>',
                1,
            )
            s = s.replace(
                '<variable name="rec" value="%screen_h%-320"/>',
                '<variable name="rec" value="%screen_h%-320"/>\n\t\t<variable name="maintainer_y" value="%screen_h%-220"/>',
                1,
            )
            s = s.replace(
                '\t\t</page>',
                '\n\t\t\t<text style="menu_text">\n\t\t\t\t<placement x="540" y="%maintainer_y%" placement="4"/>\n\t\t\t\t<font resource="maintainer" color="#FF8000"/>\n\t\t\t\t<text>Maintainer: PR (@Thetradergod)</text>\n\t\t\t</text>\n\t\t</page>',
                1,
            )
        ET.fromstring(s)
        by_name['twres/splash.xml']['data'] = s.encode('utf-8')

    if 'twres/themes/sed/splash.xml' in by_name:
        sed = by_name['twres/themes/sed/splash.xml']['data'].decode('utf-8', 'replace')
        if 'Maintainer: PR (@Thetradergod)' not in sed:
            sed = sed.replace(
                '\t</resources>',
                '\t\t<font name="maintainer" filename="EuclidFlex-Regular.ttf" size="34"/>\n\t</resources>',
                1,
            )
            sed = sed.replace(
                '\t</variables#SHOWOFR#>',
                '\t</variables#SHOWOFR#>\n\n\t<variables>\n\t\t<variable name="maintainer_y" value="%screen_h%-220"/>\n\t</variables>',
                1,
            )
            sed = sed.replace(
                '\t\t</page>',
                '\n\t\t\t<text style="menu_text">\n\t\t\t\t<placement x="540" y="%maintainer_y%" placement="4"/>\n\t\t\t\t<font resource="maintainer" color="#FF8000"/>\n\t\t\t\t<text>Maintainer: PR (@Thetradergod)</text>\n\t\t\t</text>\n\t\t</page>',
                1,
            )
        by_name['twres/themes/sed/splash.xml']['data'] = sed.encode('utf-8')


def build_vendor_boot(
    rom_vb_path: pathlib.Path,
    ofox_vb_path: pathlib.Path,
    dt_root: pathlib.Path,
    libs_dir: pathlib.Path,
    mods_dir: pathlib.Path | None,
    out_path: pathlib.Path,
) -> pathlib.Path:
    """Merge OrangeFox userspace + device-tree fixes onto a target ROM vendor_boot."""
    r_vb = unpack_vb(rom_vb_path.read_bytes())
    o_vb = unpack_vb(ofox_vb_path.read_bytes())

    rom_names = {it['name'] for it in r_vb['items']}
    rom_takes = {
        'adb_keys', 'null', 'plat_service_contexts', 'product_service_contexts',
        'system_ext_service_contexts', 'vendor_service_contexts', 'linkerconfig/ld.config.txt',
    } & rom_names

    def is_rom_take(name: str) -> bool:
        return (
            name == 'lib/modules' or name.startswith('lib/modules/')
            or name == 'first_stage_ramdisk' or name.startswith('first_stage_ramdisk/')
            or name == 'system_dlkm' or name.startswith('system_dlkm/')
            or name == 'bootstrap-apex' or name.startswith('bootstrap-apex/')
            or name in rom_takes
        )

    by_name: dict[str, dict] = {}
    for it in r_vb['items']:
        if is_rom_take(it['name']):
            ent = dict(it)
            if ent['name'].startswith('first_stage_ramdisk/fstab.'):
                txt = ent['data'].decode('utf-8', 'replace')
                txt = re.sub(r',avb_keys=[^,\s]+', '', txt)
                txt = re.sub(r',avb=[^,\s]+', '', txt)
                txt = re.sub(r',avb\b', '', txt)
                ent['data'] = txt.encode('utf-8')
            by_name[ent['name']] = ent

    for it in o_vb['items']:
        nm = it['name']
        if nm in by_name:
            continue
        if nm == 'lib/modules' or nm.startswith('lib/modules/'):
            continue
        if nm == 'first_stage_ramdisk' or nm.startswith('first_stage_ramdisk/'):
            continue
        if nm == 'vendor/lib/modules/1.1/haptic.ko':
            continue
        by_name[nm] = it

    # Overlay verified device-tree configs/manifests with LF line endings
    dt_overlays = [
        ('miteelog.rc', 'miteelog.rc'),
        ('tee-supplicant.rc', 'tee-supplicant.rc'),
        ('init.recovery.mt6886.rc', 'init.recovery.mt6886.rc'),
        ('init.recovery.usb.rc', 'init.recovery.usb.rc'),
        ('system/bin/overrideprops.sh', 'system/bin/overrideprops.sh'),
        ('system/bin/postfastboot.sh', 'system/bin/postfastboot.sh'),
        ('system/etc/twrp.flags', 'system/etc/twrp.flags'),
        ('system/etc/recovery.fstab', 'system/etc/recovery.fstab'),
        ('system/etc/vintf/manifest.xml', 'system/etc/vintf/manifest.xml'),
    ]
    for src_rel, dst_cpio in dt_overlays:
        src_p = dt_root / src_rel
        assert src_p.exists(), f'Missing device-tree file: {src_p}'
        default_mode = 0o100755 if src_rel.endswith('.sh') else (0o100750 if src_rel.endswith('.rc') and '/' not in src_rel else 0o100644)
        existing = by_name.get(dst_cpio, {
            'name': dst_cpio, 'mode': default_mode, 'uid': 0, 'gid': 0,
            'nlink': 1, 'mtime': 0, 'devmaj': 0, 'devmin': 0, 'rdevmaj': 0, 'rdevmin': 0,
        })
        if src_rel.endswith('.sh'):
            existing['mode'] = 0o100755
        elif src_rel.endswith('.rc') and '/' not in src_rel:
            existing['mode'] = 0o100750
        existing['data'] = src_p.read_bytes().replace(b'\r\n', b'\n')
        by_name[dst_cpio] = existing

    # Thermal zone path check/patch (54 -> 47)
    old_tz = b'/sys/class/thermal/thermal_zone54/temp'
    new_tz = b'/sys/class/thermal/thermal_zone47/temp'
    rec_bin = by_name['system/bin/recovery']['data']
    if old_tz in rec_bin:
        by_name['system/bin/recovery']['data'] = rec_bin.replace(old_tz, new_tz)
    else:
        assert new_tz in rec_bin, 'Neither thermal_zone54 nor thermal_zone47 found in recovery binary'

    # Ensure mkfs.f2fs symlink
    by_name['system/bin/mkfs.f2fs'] = {
        'name': 'system/bin/mkfs.f2fs', 'mode': 0o120777, 'uid': 0, 'gid': 0,
        'nlink': 1, 'mtime': 0, 'devmaj': 0, 'devmin': 0,
        'rdevmaj': 0, 'rdevmin': 0, 'data': b'/system/bin/make_f2fs',
    }

    # Inject staged vibrator HAL shared libraries
    for lib_p in sorted(libs_dir.glob('*.so')):
        cpio_name = ('system/lib64/' if lib_p.name == 'libc++_a15.so' else 'vendor/lib64/') + lib_p.name
        by_name[cpio_name] = {
            'name': cpio_name, 'mode': 0o100644, 'uid': 0, 'gid': 0,
            'nlink': 1, 'mtime': 0, 'devmaj': 0, 'devmin': 0,
            'rdevmaj': 0, 'rdevmin': 0, 'data': lib_p.read_bytes(),
        }

    # Detect base ROM vermagic
    sample_ko = next((v['data'] for k, v in by_name.items() if k.startswith('lib/modules/') and k.endswith('.ko')), b'')
    target_vermagic, _ = extract_modinfo(sample_ko)
    assert target_vermagic, 'Could not detect target kernel vermagic from ROM vendor_boot'
    print('Target kernel vermagic:', target_vermagic)
    print('Target cmdline:', r_vb['cmdline'].split(b'\x00', 1)[0].decode('utf-8', 'replace'))

    injected_mods = []
    if mods_dir and mods_dir.exists():
        injected_mods = inject_extra_modules(by_name, mods_dir, target_vermagic)
        print('Injected matching modules:', injected_mods)

    patch_ofox_splash(by_name)

    # Guarantee every parent directory exists before children
    for nm in list(by_name):
        parts = nm.split('/')
        for i in range(1, len(parts)):
            par = '/'.join(parts[:i])
            if par not in by_name:
                by_name[par] = {
                    'name': par, 'mode': 0o040755, 'uid': 0, 'gid': 0,
                    'nlink': 2, 'mtime': 0, 'devmaj': 0, 'devmin': 0,
                    'rdevmaj': 0, 'rdevmin': 0, 'data': b'',
                }

    merged = sorted(
        by_name.values(),
        key=lambda x: (x['name'].count('/'), 0 if (x['mode'] & 0o170000) == 0o040000 else 1, x['name']),
    )

    raw_cpio = write_cpio_list(merged)
    ram_lz4 = compress_lz4_legacy(raw_cpio)
    print(f'Merged CPIO entries: {len(merged)} | CPIO: {len(raw_cpio):,d} B | LZ4_legacy: {len(ram_lz4):,d} B')

    pg = r_vb['page_sz']
    hdr_sz = r_vb['hdr_sz']
    dtb = r_vb['dtb']
    r_sz = len(ram_lz4)
    dtb_sz = len(dtb)
    vr_tbl_sz = 108

    def align(sz: int) -> int:
        return ((sz + pg - 1) // pg) * pg

    total_used = align(hdr_sz) + align(r_sz) + align(dtb_sz) + align(vr_tbl_sz)
    print(f'Total used: {total_used:,d} / {PART_SIZE:,d} B (free headroom: {PART_SIZE - total_used:,d} B)')
    assert total_used <= PART_SIZE, f'Image exceeds 64 MiB limit: {total_used} > {PART_SIZE}'

    out_img = bytearray(PART_SIZE)
    struct.pack_into(
        '<8sIIIII2048sI16sIIQIIII', out_img, 0,
        b'VNDRBOOT', 4, pg, r_vb['k_addr'], r_vb['r_addr'], r_sz,
        r_vb['cmdline'], r_vb['tags_addr'], r_vb['name'], hdr_sz,
        dtb_sz, r_vb['dtb_addr'], vr_tbl_sz, 1, 108, 0,
    )
    ram_off = align(hdr_sz)
    dtb_off = ram_off + align(r_sz)
    tbl_off = dtb_off + align(dtb_sz)
    out_img[ram_off:ram_off + r_sz] = ram_lz4
    out_img[dtb_off:dtb_off + dtb_sz] = dtb
    struct.pack_into('<III32s16I', out_img, tbl_off, r_sz, 0, 1, b'\x00' * 32, *([0] * 16))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(out_img)

    # Strict roundtrip checks
    check_vb = unpack_vb(bytes(out_img))
    seen_dirs: set[str] = set()
    for x in check_vb['items']:
        parts = x['name'].split('/')
        for i in range(1, len(parts)):
            assert '/'.join(parts[:i]) in seen_dirs, f'Bad dir order: {x["name"]}'
        if (x['mode'] & 0o170000) == 0o040000:
            seen_dirs.add(x['name'])

    c_map = {x['name']: x['data'] for x in check_vb['items']}
    for mod in injected_mods:
        assert ('lib/modules/' + mod) in c_map
        vm, _ = extract_modinfo(c_map['lib/modules/' + mod])
        assert is_vermagic_compatible(vm, target_vermagic), f'Roundtrip vermagic mismatch on {mod}'
    assert 'system/bin/keystore2' in c_map
    assert 'system/etc/init/keystore2.rc' in c_map
    assert b'android.hidl.manager' in c_map['system/etc/vintf/manifest.xml']
    assert b'lptools map' in c_map['system/bin/overrideprops.sh']
    assert 'system/lib64/libc++_a15.so' in c_map
    assert 'vendor/lib64/android.hardware.camera.provider@2.4.so' in c_map
    assert 'vendor/lib64/android.hardware.camera.provider@2.5.so' in c_map
    assert 'vendor/etc/vintf/manifest/android.hardware.health@2.1.xml' in c_map
    assert 'system/bin/mkfs.f2fs' in c_map
    assert b'/sys/class/thermal/thermal_zone47/temp' in c_map['system/bin/recovery']
    assert b'start miteelog' not in c_map['miteelog.rc']
    assert b'Maintainer: PR (@Thetradergod)' in c_map['twres/splash.xml']
    assert b'Maintainer: PR (@Thetradergod)' in c_map['twres/themes/sed/splash.xml']
    ET.fromstring(c_map['twres/splash.xml'].decode('utf-8'))
    print('ROUNDTRIP + ALL VERIFICATIONS PASSED!')
    print('Output:', out_path)
    print('SHA256:', hashlib.sha256(out_img).hexdigest())
    return out_path


def main():
    ap = argparse.ArgumentParser(description='Merge OrangeFox R12 with any Xiaomi zircon ROM vendor_boot')
    ap.add_argument('--rom-vb', required=True, type=pathlib.Path, help='Target ROM vendor_boot.img')
    ap.add_argument('--ofox-vb', default=DEFAULT_OFOX_VB, type=pathlib.Path, help='Compiled OrangeFox vendor_boot.img')
    ap.add_argument('--dt-root', default=DEFAULT_DT_ROOT, type=pathlib.Path, help='Device tree recovery/root path')
    ap.add_argument('--libs-dir', default=DEFAULT_LIBS_DIR, type=pathlib.Path, help='Staged shared libraries directory')
    ap.add_argument('--mods-dir', default=None, type=pathlib.Path, help='Optional matching-vermagic .ko directory')
    ap.add_argument('--out', default=DEFAULT_OUT, type=pathlib.Path, help='Output merged vendor_boot.img path')
    args = ap.parse_args()
    build_vendor_boot(args.rom_vb, args.ofox_vb, args.dt_root, args.libs_dir, args.mods_dir, args.out)


if __name__ == '__main__':
    main()
