#!/usr/bin/env python3
"""Post-build OrangeFox CI vendor_boot.img baker and verifier for zircon.

Ensures every CI build automatically includes:
- Maintainer: PR (@Thetradergod) credit on twres/splash.xml & twres/themes/sed/splash.xml
- /system/bin/mkfs.f2fs -> /system/bin/make_f2fs symlink
- /sys/class/thermal/thermal_zone47/temp monitor path
- LF + 0750/0755 permissions on .rc and .sh overlays + 0 SELinux context gaps
- Verified flashlight.ko, zircon_lm3644.ko, haptic.ko in lib/modules/
- Optional --emit-pair <out_dir> <prefix> to output clean Enforcing + Permissive images
"""

import argparse
import hashlib
import lz4.block
import pathlib
import re
import struct
import sys
import xml.etree.ElementTree as ET

CHUNK_SIZE = 8 * 1024 * 1024
PART_SIZE = 67108864
CMD_ENFORCING = b"bootopt=64S3,32N2,64N2"
CMD_PERMISSIVE = b"bootopt=64S3,32N2,64N2 androidboot.selinux=permissive"


def decompress_lz4_legacy(data: bytes) -> bytes:
    """Decompress AOSP legacy LZ4 ramdisk data."""
    assert data[:4] == b"\x02\x21\x4c\x18"
    pos = 4
    out = bytearray()
    n = len(data)
    while pos + 4 <= n:
        (cs,) = struct.unpack_from("<I", data, pos)
        pos += 4
        if cs == 0x184C2102:
            continue
        out.extend(lz4.block.decompress(data[pos : pos + cs], uncompressed_size=16 * 1024 * 1024))
        pos += cs
    return bytes(out)


def compress_lz4_legacy(raw: bytes) -> bytes:
    """Compress raw CPIO payload using AOSP legacy LZ4 framing."""
    out = bytearray(b"\x02\x21\x4c\x18")
    for off in range(0, len(raw), CHUNK_SIZE):
        blk = raw[off : off + CHUNK_SIZE]
        cblk = lz4.block.compress(blk, mode="high_compression", compression=9, store_size=False)
        out.extend(struct.pack("<I", len(cblk)))
        out.extend(cblk)
    return bytes(out)


def parse_cpio(cpio: bytes) -> list[dict]:
    """Parse SVR4 newc CPIO entries."""
    pos = 0
    items = []
    while pos + 110 <= len(cpio):
        if cpio[pos : pos + 6] != b"070701":
            raise ValueError(f"Bad cpio magic at {pos}")
        hdr = cpio[pos : pos + 110]
        fields = [int(hdr[6 + i * 8 : 14 + i * 8], 16) for i in range(13)]
        _, mode, uid, gid, nlink, mtime, fsz, dm, dn, rdm, rdn, nsz, _ = fields
        ns = pos + 110
        nm = cpio[ns : ns + nsz - 1].decode("utf-8", "replace")
        ds = (ns + nsz + 3) & ~3
        if nm == "TRAILER!!!":
            break
        items.append({
            "name": nm, "mode": mode, "uid": uid, "gid": gid,
            "nlink": nlink, "mtime": mtime, "devmaj": dm, "devmin": dn,
            "rdevmaj": rdm, "rdevmin": rdn, "data": cpio[ds : ds + fsz],
        })
        pos = (ds + fsz + 3) & ~3
    return items


def write_cpio(items: list[dict]) -> bytes:
    """Serialize CPIO entry list into padded SVR4 newc bytes."""
    out = bytearray()
    for idx, it in enumerate(items, 1):
        nb = it["name"].encode("utf-8") + b"\x00"
        d = it["data"]
        is_dir = (it["mode"] & 0o170000) == 0o040000
        nlink = it["nlink"] if is_dir else 1
        hdr = (
            f"070701{idx:08x}{it['mode']:08x}{it['uid']:08x}{it['gid']:08x}"
            f"{nlink:08x}{it['mtime']:08x}{len(d):08x}"
            f"{it['devmaj']:08x}{it['devmin']:08x}{it['rdevmaj']:08x}{it['rdevmin']:08x}"
            f"{len(nb):08x}{0:08x}"
        ).encode("ascii")
        out.extend(hdr)
        out.extend(nb)
        while len(out) & 3:
            out.append(0)
        out.extend(d)
        while len(out) & 3:
            out.append(0)
    tr = b"TRAILER!!!\x00"
    out.extend(
        f"070701{'0'*8}{'0'*8}{'0'*8}{'0'*8}{1:08x}{'0'*8}{'0'*8}{'0'*8}{'0'*8}{'0'*8}{'0'*8}{len(tr):08x}{'0'*8}".encode("ascii")
    )
    out.extend(tr)
    while len(out) % 512 != 0:
        out.append(0)
    return bytes(out)


def verify_ofox_vendor_boot(raw: bytes, expect_permissive: bool | None = None) -> tuple[int, str]:
    """Run strict roundtrip checks on a built OrangeFox v4 vendor_boot image."""
    fmt = "<8sIIIII2048sI16sIIQIIII"
    magic, ver, pg, _, _, rsz, cmd, _, _, hsz, dtbsz, _, _, _, _, _ = struct.unpack_from(fmt, raw, 0)
    assert magic == b"VNDRBOOT" and ver == 4, f"Bad v4 header: {magic!r} v{ver}"
    align = lambda x: ((x + pg - 1) // pg) * pg
    ram_off = align(hsz)
    total_used = align(hsz) + align(rsz) + align(dtbsz) + align(108)
    assert len(raw) == PART_SIZE and total_used <= PART_SIZE, f"Invalid size {len(raw)} / {total_used}"

    cmd_s = cmd.split(b"\x00", 1)[0].decode("utf-8", "replace")
    if expect_permissive is not None:
        assert ("androidboot.selinux=permissive" in cmd_s) == expect_permissive, f"Unexpected cmdline: {cmd_s!r}"

    c_map = {x["name"]: x["data"] for x in parse_cpio(decompress_lz4_legacy(raw[ram_off : ram_off + rsz]))}
    assert b"Maintainer: PR (@Thetradergod)" in c_map["twres/splash.xml"]
    if "twres/themes/sed/splash.xml" in c_map:
        assert b"Maintainer: PR (@Thetradergod)" in c_map["twres/themes/sed/splash.xml"]
    assert "system/bin/mkfs.f2fs" in c_map
    for req_mod in (
        "lib/modules/miev.ko",
        "lib/modules/xiaomi_touch.ko",
        "lib/modules/goodix_core.ko",
        "lib/modules/flashlight.ko",
        "lib/modules/zircon_lm3644.ko",
        "lib/modules/haptic.ko",
    ):
        assert req_mod in c_map, f"Missing required module {req_mod}"
    ml = c_map["lib/modules/modules.load"].decode("utf-8", "replace").splitlines()
    mlr = c_map["lib/modules/modules.load.recovery"].decode("utf-8", "replace").splitlines()
    mdep = c_map["lib/modules/modules.dep"].decode("utf-8", "replace")
    assert "miev.ko" in ml, "miev.ko missing from Stage-1 modules.load"
    assert "xiaomi_touch.ko" not in ml and "goodix_core.ko" not in ml, "Touch drivers must not be in Stage-1 modules.load"
    assert "miev.ko" in mlr and "xiaomi_touch.ko" in mlr and "goodix_core.ko" in mlr, "Recovery touch stack incomplete"
    assert "/lib/modules/miev.ko" in mdep and "/lib/modules/xiaomi_touch.ko: /lib/modules/miev.ko" in mdep, "modules.dep missing miev chain"
    assert b"/sys/class/thermal/thermal_zone47/temp" in c_map["system/bin/recovery"]
    assert struct.pack("<I", 500000000) not in c_map["system/bin/recovery"]
    for ctx_nm in ("plat_property_contexts", "vendor_property_contexts", "system_ext_property_contexts", "vendor_file_contexts"):
        txt = c_map.get(ctx_nm, b"").decode("utf-8", "replace")
        miss = [t for t in sorted(set(re.findall(r"u:object_r:([a-zA-Z0-9_]+):s0", txt))) if t.encode("ascii") not in c_map["sepolicy"]]
        assert not miss, f"{ctx_nm} SELinux type missing: {miss[:8]}"
    return total_used, hashlib.sha256(raw).hexdigest()


def bake_vendor_boot(raw: bytes, dt_dir: pathlib.Path, cmdline: bytes | None = None) -> bytes:
    """Apply permanent zircon fixes and repack an OrangeFox v4 vendor_boot image."""
    fmt = "<8sIIIII2048sI16sIIQIIII"
    magic, ver, pg, ka, ra, rsz, cmd, ta, nm, hsz, dtbsz, dtba, _, _, _, _ = struct.unpack_from(fmt, raw, 0)
    assert magic == b"VNDRBOOT" and ver == 4
    align = lambda x: ((x + pg - 1) // pg) * pg
    ram_off = align(hsz)
    dtb_off = ram_off + align(rsz)
    dtb_path = dt_dir / "prebuilt" / "dtb"
    dtb = dtb_path.read_bytes() if dtb_path.exists() else raw[dtb_off : dtb_off + dtbsz]
    dtbsz = len(dtb)

    items = parse_cpio(decompress_lz4_legacy(raw[ram_off : ram_off + rsz]))
    by_name = {it["name"]: it for it in items}

    if "twres/splash.xml" in by_name:
        s = by_name["twres/splash.xml"]["data"].decode("utf-8", "replace")
        if "Maintainer: PR (@Thetradergod)" not in s:
            s = s.replace(
                '<font name="recovery" filename="InterDisplay-Regular.ttf" size="52"/>',
                '<font name="recovery" filename="InterDisplay-Regular.ttf" size="52"/>\n\t\t<font name="maintainer" filename="InterDisplay-Regular.ttf" size="34"/>',
                1,
            ).replace(
                '<variable name="rec" value="%screen_h%-320"/>',
                '<variable name="rec" value="%screen_h%-320"/>\n\t\t<variable name="maintainer_y" value="%screen_h%-220"/>',
                1,
            ).replace(
                "\t\t</page>",
                '\n\t\t\t<text style="menu_text">\n\t\t\t\t<placement x="540" y="%maintainer_y%" placement="4"/>\n\t\t\t\t<font resource="maintainer" color="#FF8000"/>\n\t\t\t\t<text>Maintainer: PR (@Thetradergod)</text>\n\t\t\t</text>\n\t\t</page>',
                1,
            )
        ET.fromstring(s)
        by_name["twres/splash.xml"]["data"] = s.encode("utf-8")

    if "twres/themes/sed/splash.xml" in by_name:
        sed = by_name["twres/themes/sed/splash.xml"]["data"].decode("utf-8", "replace")
        if "Maintainer: PR (@Thetradergod)" not in sed:
            sed = sed.replace(
                "\t</resources>",
                '\t\t<font name="maintainer" filename="EuclidFlex-Regular.ttf" size="34"/>\n\t</resources>',
                1,
            ).replace(
                "\t</variables#SHOWOFR#>",
                '\t</variables#SHOWOFR#>\n\n\t<variables>\n\t\t<variable name="maintainer_y" value="%screen_h%-220"/>\n\t</variables>',
                1,
            ).replace(
                "\t\t</page>",
                '\n\t\t\t<text style="menu_text">\n\t\t\t\t<placement x="540" y="%maintainer_y%" placement="4"/>\n\t\t\t\t<font resource="maintainer" color="#FF8000"/>\n\t\t\t\t<text>Maintainer: PR (@Thetradergod)</text>\n\t\t\t</text>\n\t\t</page>',
                1,
            )
        by_name["twres/themes/sed/splash.xml"]["data"] = sed.encode("utf-8")

    rec = by_name["system/bin/recovery"]["data"]
    if b"/sys/class/thermal/thermal_zone54/temp" in rec:
        by_name["system/bin/recovery"]["data"] = rec.replace(
            b"/sys/class/thermal/thermal_zone54/temp", b"/sys/class/thermal/thermal_zone47/temp"
        )

    dt_root = dt_dir / "recovery" / "root"
    for rel in (
        "miteelog.rc", "tee-supplicant.rc", "init.recovery.mt6886.rc", "init.recovery.usb.rc",
        "system/bin/overrideprops.sh", "system/bin/postfastboot.sh",
        "first_stage_ramdisk/fstab.mt6886", "first_stage_ramdisk/fstab.emmc",
    ):
        sp = dt_root / rel
        if sp.exists():
            ent = dict(by_name.get(rel, {
                "name": rel, "mode": 0o100644, "uid": 0, "gid": 0,
                "nlink": 1, "mtime": 0, "devmaj": 0, "devmin": 0, "rdevmaj": 0, "rdevmin": 0,
            }))
            ent["data"] = sp.read_bytes().replace(b"\r\n", b"\n")
            if rel.endswith(".sh"):
                ent["mode"] = 0o100755
            elif rel.endswith(".rc") and "/" not in rel:
                ent["mode"] = 0o100750
            by_name[rel] = ent

    dt_mods = dt_root / "lib" / "modules"
    if dt_mods.exists():
        keep_kos = {f"lib/modules/{mp.name}" for mp in dt_mods.iterdir() if mp.is_file() and mp.suffix == ".ko"}
        for stale in [k for k in list(by_name) if k.startswith("lib/modules/") and k.endswith(".ko") and k not in keep_kos]:
            by_name.pop(stale, None)
        for mp in sorted(dt_mods.iterdir()):
            if mp.is_file():
                cp_name = f"lib/modules/{mp.name}"
                by_name[cp_name] = {
                    "name": cp_name, "mode": 0o100644, "uid": 0, "gid": 0,
                    "nlink": 1, "mtime": 0, "devmaj": 0, "devmin": 0, "rdevmaj": 0, "rdevmin": 0,
                    "data": mp.read_bytes() if mp.suffix == ".ko" else mp.read_bytes().replace(b"\r\n", b"\n"),
                }
        if "lib/modules/haptic.ko" in by_name:
            by_name.pop("vendor/lib/modules/1.1/haptic.ko", None)

    by_name["system/bin/mkfs.f2fs"] = {
        "name": "system/bin/mkfs.f2fs", "mode": 0o120777, "uid": 0, "gid": 0,
        "nlink": 1, "mtime": 0, "devmaj": 0, "devmin": 0, "rdevmaj": 0, "rdevmin": 0,
        "data": b"/system/bin/make_f2fs",
    }

    for k in list(by_name):
        parts = k.split("/")
        for i in range(1, len(parts)):
            par = "/".join(parts[:i])
            if par not in by_name:
                by_name[par] = {
                    "name": par, "mode": 0o040755, "uid": 0, "gid": 0,
                    "nlink": 2, "mtime": 0, "devmaj": 0, "devmin": 0, "rdevmaj": 0, "rdevmin": 0,
                    "data": b"",
                }

    merged = sorted(
        by_name.values(),
        key=lambda x: (x["name"].count("/"), 0 if (x["mode"] & 0o170000) == 0o040000 else 1, x["name"]),
    )
    ram_lz4 = compress_lz4_legacy(write_cpio(merged))
    new_rsz = len(ram_lz4)
    total_used = align(hsz) + align(new_rsz) + align(dtbsz) + align(108)
    assert total_used <= PART_SIZE, f"Exceeds 64 MiB: {total_used}"

    use_cmd = cmdline.ljust(2048, b"\x00") if cmdline is not None else cmd
    out = bytearray(PART_SIZE)
    struct.pack_into(
        fmt, out, 0, b"VNDRBOOT", 4, pg, ka, ra, new_rsz, use_cmd, ta, nm, hsz, dtbsz, dtba, 108, 1, 108, 0
    )
    n_ram = align(hsz)
    n_dtb = n_ram + align(new_rsz)
    n_tbl = n_dtb + align(dtbsz)
    out[n_ram : n_ram + new_rsz] = ram_lz4
    out[n_dtb : n_dtb + dtbsz] = dtb
    struct.pack_into("<III32s16I", out, n_tbl, new_rsz, 0, 1, b"\x00" * 32, *([0] * 16))
    return bytes(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="Bake & verify OrangeFox zircon vendor_boot.img")
    ap.add_argument("vendor_boot", type=pathlib.Path)
    ap.add_argument("device_tree", type=pathlib.Path)
    ap.add_argument("--emit-pair", nargs=2, metavar=("OUT_DIR", "PREFIX"), help="Write clean Enforcing + Permissive pair")
    args = ap.parse_args()

    enforcing_bytes = bake_vendor_boot(args.vendor_boot.read_bytes(), args.device_tree, cmdline=CMD_ENFORCING)
    used, sha_enf = verify_ofox_vendor_boot(enforcing_bytes, expect_permissive=False)

    if args.emit_pair:
        out_dir = pathlib.Path(args.emit_pair[0])
        prefix = args.emit_pair[1]
        out_dir.mkdir(parents=True, exist_ok=True)
        enf_p = out_dir / f"{prefix}-Enforcing-vendor_boot.img"
        perm_p = out_dir / f"{prefix}-Permissive-vendor_boot.img"

        perm_buf = bytearray(enforcing_bytes)
        perm_buf[28 : 28 + 2048] = CMD_PERMISSIVE.ljust(2048, b"\x00")
        perm_bytes = bytes(perm_buf)
        used_p, sha_perm = verify_ofox_vendor_boot(perm_bytes, expect_permissive=True)

        enf_p.write_bytes(enforcing_bytes)
        perm_p.write_bytes(perm_bytes)
        (out_dir / "sha256sums.txt").write_text(
            f"{sha_enf}  {enf_p.name}\n{sha_perm}  {perm_p.name}\n", encoding="utf-8"
        )
        print(f"[OFOX CI BAKER OK] {enf_p.name} ({used:,d}/{PART_SIZE:,d} B) SHA256={sha_enf}")
        print(f"[OFOX CI BAKER OK] {perm_p.name} ({used_p:,d}/{PART_SIZE:,d} B) SHA256={sha_perm}")
    else:
        args.vendor_boot.write_bytes(enforcing_bytes)
        print(f"[OFOX CI BAKER OK] {args.vendor_boot.name}: {used:,d}/{PART_SIZE:,d} B SHA256={sha_enf}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
