"""The licence texts of other people's work that is in the packaged game. finish.py asks which parts the program was really linked with (response file of the linker).
Each row: name and licence, word in the linker's list ("" = always there: fonts, or code inside the engine's own modules), file with the text (L/ = Engine/Source/ThirdParty/Licenses, T/ = Engine/Source/ThirdParty, E/ = Engine).
A header file (.h) gives its first comment; "=" is the text itself. Run it alone to see the list: python Tools/release/notices.py <response file>"""
import os as _os
UE_ROOT = _os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")
import glob, os, re, sys
ENGINE = os.environ.get("UE_ROOT", UE_ROOT).replace("\\", "/") + "/Engine"; ACL = "E/Plugins/Animation/ACLPlugin/Source/ThirdParty/acl"
ROWS = [
    ("Roboto, font (Apache License 2.0)", "", "L/ROBOTO_License.txt"), ("Noto, fonts (SIL Open Font License 1.1)", "", "L/Noto_License.txt"), ("Droid Sans, fonts, from The Android Open Source Project (Apache License 2.0)", "", "L/The Android Open Source Project.license"),
    ("Animation Compression Library (MIT)", "", ACL + "/LICENSE"), ("Realtime Math, part of the Animation Compression Library (MIT)", "", ACL + "/external/rtm/LICENSE"),
    ("LZ4 (BSD)", "", "L/LZ4_License.txt"), ("xxHash (BSD)", "", "L/xxHash_License.txt"), ("CityHash (MIT)", "", "L/CityHash_License.txt"), ("RapidJSON (MIT)", "", "L/RapidJSON_v1.1.0.LICENSE"), ("Eigen (MPL 2.0)", "", "L/Eigen_v3.4.0.license"),
    ("ICU (Unicode License)", "icu.lib", "L/ICU_v78.1.license"), ("OpenSSL (OpenSSL and SSLeay licences)", "openssl/", "L/OpenSSL_License.txt"), ("curl (curl licence)", "libcurl", "L/libcurl_v8.16.0.license"), ("nghttp2 (MIT)", "nghttp2", "L/nghttp2_v1.64.0.license"), ("libwebsockets (LGPL 2.1 with static linking exception; MIT)", "websockets", "L/libwebsockets_notice.txt"),
    ("libogg (BSD)", "libogg", "L/libOgg_v1.3.5.LICENSE.txt"), ("libvorbis (BSD)", "libvorbis", "L/libvorbis_v1.3.7.LICENSE.txt"), ("Opus, with the Speex resampler (BSD)", "opus", "L/Opus_License.txt"),
    ("libpng (libpng licence)", "libpng", "L/libPNG_v1.6.44_License.txt"), ("zlib (zlib licence)", "zlib", "L/madler_zlib_v1.3.1.license"), ("libjpeg-turbo (IJG, BSD, zlib)", "turbojpeg", "L/libjpeg-turbo_License.txt"), ("LibTIFF (LibTIFF licence)", "tiff.lib", "L/LibTiff_License.txt"),
    ("OpenEXR, with OpenJPH (BSD)", "openexr", "L/OpenEXR_License.txt"), ("Imath (BSD)", "imath", "L/Imath_LICENSE.txt"), ("Draco (Apache License 2.0)", "draco", "L/MarketplacePlugins/ArcGISMapsSDK_draco15_License.txt"),
    ("FreeType (FreeType Project License)", "freetype", "L/Freetype2.14.1_License.TXT"), ("HarfBuzz (MIT)", "harfbuzz", "L/HarfBuzz_License.txt"), ("oneTBB (Apache License 2.0)", "/tbb/", "L/oneTBB_LICENSE.txt"),
    ("BLAKE3 (CC0 or Apache License 2.0)", "blake3", "L/Blake3_License.txt"), ("MikkTSpace (zlib licence)", "mikktspace", "L/MikkTSpace_License.txt"), ("Microsoft Detours (MIT)", "detours", "L/Detours_LICENSE.txt"), ("DirectShow base classes (Microsoft sample licence)", "directshow", "L/WindowsSDKDirectShow_License.txt"),
    ("ITT API (BSD or GPL 2)", "libittnotify", "L/ITTAPI_License.txt"), ("AMD GPU Services (MIT)", "amd_ags", "T/AMD/AMD_AGS/inc/amd_ags.h"), ("Intel Extensions Framework (MIT)", "igdext", "T/Intel/ExtensionsFramework/igdext.h"), ("NVAPI (MIT)", "nvapi", "L/NVAPI_v615.license"),
    ("libpas, memory allocator from WebKit, changed by Epic Games (BSD)", "libpas", "=Copyright Apple Inc. All rights reserved. BSD licence with two clauses, text: https://webkit.org/licensing-webkit/"),
    ("DirectX 12 Agility SDK (Microsoft)", "d3d12.lib", "L/AgilitySDK_v1.619.3.license"),
]
MINE = r"/(LiveCoding|ConcurrencyVisualizer|SuperLuminal|VSPerfExternalProfiler|Windows/DirectX|Windows/PIX|NVaftermath|BinkAudio|OodleDataCompression|RadAudioCodec|UEJpegComp|speex_resampler)"      # Epic's own parts, system import libraries, empty stand-ins


def path(f): return f.replace("L/", f"{ENGINE}/Source/ThirdParty/Licenses/", 1) if f[:2] == "L/" else f.replace("T/", f"{ENGINE}/Source/ThirdParty/", 1) if f[:2] == "T/" else f.replace("E/", ENGINE + "/", 1)


def text(f):
    if f[0] == "=": return f[1:]
    b = open(path(f), "rb").read()
    try: t = b.decode("utf-8-sig")
    except UnicodeDecodeError: t = b.decode("cp1252")
    t = t.replace("\r\n", "\n").replace("\r", "\n")
    if f.endswith(".h"):
        m = re.match(r"\s*(/\*.*?\*/|(?://[^\n]*\n)+)", t, re.S); t = re.sub(r"(?m)^\s*(/\*+|\*+/|\*|//)? ?", "", m.group(1)) if m else ""
    return t.strip()


def linked(rsp):
    """The third party libraries in the linker's list."""
    return sorted({m.replace("\\", "/") for m in re.findall(r'"([^"]+\.lib)"', open(rsp, encoding="utf-8-sig", errors="replace").read()) if "thirdparty" in m.lower().replace("\\", "/")})


def collect(rsp):
    """-> all texts in one string, names, libraries without a text."""
    libs = linked(rsp) if rsp else []; low = "\n".join(libs).lower(); out, names = "", []
    for name, word, f in ROWS:
        if word and rsp and word not in low: continue
        t = text(f)
        if len(t) < 60: sys.exit(f"no licence text for {name}: {path(f)}")
        out += f"\n\n{'=' * 100}\n{name}\n{'=' * 100}\n\n{t}\n"; names.append(name)
    left = [l for l in libs if not re.search(MINE, l, re.I) and not any(w and w in l.lower() for _, w, _ in ROWS)]
    return out, names, left


if __name__ == "__main__":
    o, n, left = collect(sys.argv[1] if len(sys.argv) > 1 else None); print(f"{len(n)} texts, {len(o.encode()) / 1e3:.0f} kB"); [print("  ", x) for x in n]; print("linked without a text:", left or "none")
