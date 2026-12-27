"""Looks for things that must not be published: keys, tokens, passwords, personal data, paths of this PC, private notes.

usage:
  python Tools/release/audit.py <folder or file> [...]     scan a source copy or a packaged game; exit code 1 when something is found
  python Tools/release/audit.py --history [repo]           every blob in the Git store (also unreachable ones), commit texts, authors, file names
  python Tools/release/audit.py --untracked [repo]         files a careless "git add" would take, in every worktree
  python Tools/release/audit.py --selftest                 plants made-up secrets in a temporary folder and shows that they are found
options: --json FILE (full list), --jobs N (default 8), --notes (print the notes too), --max N (lines printed, default 200)

Two levels: FAIL (exit code 1) and note (to be read by a person, does not fail; random tokens of unknown format inside binary files are only
notes, because programs are full of names that look like that). A secret is never printed: only its kind, the place and
its first 3 characters. What it looks into: text in UTF-8, UTF-16 and Windows-1254; strings in any binary file, 8 bit and UTF-16; the
metadata of PNG and JPEG, also inside GLB, FBX and other files; gz, zip, npz and zlib text chunks. What it cannot see: text inside
compressed containers of Unreal (.ucas and .pak with Oodle); for those, scan the cooked files (Saved/Cooked/Windows) as well: it says so.

Personal words are not written here: the Windows user, the full name of the account, the PC name, the Git identity and the names of the
neighbour projects are read from this PC at run time. More words, one per line, can go into .locks/private_terms.txt (not in Git) or into
the file named by SUNSET_PRIVATE_TERMS. Reviewed harmless hits: Tools/release/audit_ok.json, [{"kind", "file" (glob), "why"}].
"""
import argparse, collections, concurrent.futures as cf, fnmatch, gzip, io, json, math, os, re, struct, subprocess, sys, tempfile, time, zipfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
CHUNK, LAP = 48 << 20, 1 << 12                # big files are read in pieces that overlap
FAIL, NOTE = "FAIL", "note"

# ---------------------------------------------------------------- known key formats: kind, pattern
B = rb"(?<![A-Za-z0-9_\-])"
KEYS = [(k, re.compile(p)) for k, p in (
    ("Hugging Face token", B + rb"(?:hf|api_org)_[A-Za-z0-9]{30,}"),
    ("Anthropic key", B + rb"sk-ant-[A-Za-z0-9_\-]{20,}"),
    ("OpenAI style key", B + rb"sk-(?!ant-)(?:proj-|svcacct-|admin-|or-v1-)?[A-Za-z0-9_\-]{24,}"),
    ("Google API key", B + rb"AIza[0-9A-Za-z_\-]{35}"),
    ("Google OAuth token", B + rb"(?:ya29\.[0-9A-Za-z_\-]{20,}|1//0[0-9A-Za-z_\-]{30,}|GOCSPX-[0-9A-Za-z_\-]{20,})"),
    ("Google OAuth client", rb"\d{6,}-[a-z0-9]{32}\.apps\.googleusercontent\.com"),
    ("GitHub token", B + rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})"),
    ("GitLab token", B + rb"gl(?:pat|dt|rt|ptt)-[A-Za-z0-9_\-]{20,}"),
    ("Slack token", B + rb"xox[abeoprs]-[A-Za-z0-9\-]{10,}"),
    ("webhook address", rb"(?:hooks\.slack\.com/services/|discord(?:app)?\.com/api/webhooks/)[A-Za-z0-9/_\-]{20,}"),
    ("Discord bot token", B + rb"[MNO][A-Za-z0-9_\-]{23,27}\.[A-Za-z0-9_\-]{6}\.[A-Za-z0-9_\-]{27,}"),
    ("Telegram bot token", B + rb"\d{8,10}:AA[A-Za-z0-9_\-]{32,}"),
    ("AWS key id", B + rb"(?:AKIA|ASIA|ABIA|ACCA)[A-Z2-7]{16}(?![A-Za-z0-9])"),
    ("Azure key", rb"(?:AccountKey|SharedAccessKey|sig)=[A-Za-z0-9+/%]{40,}={0,2}"),
    ("JWT", B + rb"eyJ[A-Za-z0-9_\-]{8,}\.eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"),
    ("private key", rb"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----\s*[A-Za-z0-9+/=\r\n\\]{40,}"),
    ("PuTTY key", rb"PuTTY-User-Key-File-\d"),
    ("Stripe key", B + rb"(?:sk|rk|pk)_(?:live|test)_[A-Za-z0-9]{16,}"),
    ("ElevenLabs key", B + rb"sk_[0-9a-f]{40,}"),
    ("npm token", B + rb"npm_[A-Za-z0-9]{36}"),
    ("PyPI token", B + rb"pypi-[A-Za-z0-9_\-]{40,}"),
    ("Replicate, Groq, xAI or Perplexity key", B + rb"(?:r8_[A-Za-z0-9]{35,}|gsk_[A-Za-z0-9]{40,}|xai-[A-Za-z0-9]{40,}|pplx-[A-Za-z0-9]{40,})"),
    ("SendGrid key", B + rb"SG\.[A-Za-z0-9_\-]{16,}\.[A-Za-z0-9_\-]{30,}"),
    ("Roblox cookie", rb"_\|WARNING:-DO-NOT-SHARE"),
    ("password in an address", rb"[a-z][a-z0-9+.\-]{2,12}://[A-Za-z0-9._%\-]{1,40}:[^\s/:@\"'<>{}$]{3,60}@[A-Za-z0-9.\-]+"),
    ("authorization header", rb"(?i:authorization|x-api-key|xi-api-key)[\"']?\s*[:=,]\s*[\"']?(?:(?i:bearer|basic|token)\s+)?[A-Za-z0-9+/_\-.=]{16,}"),
)]
# a name that promises a secret, then a value; the value must look like one (see secret_like)
ASSIGN = re.compile(rb"""(?i)(?:api[_\-]?key|secret|token|passwd|password|passphrase|parola|sifre|\xc5[\x9e\x9f]ifre|[\xde\xfe]ifre|anahtar|access[_\-]?key|auth[_\-]?key|private[_\-]?key|credential)[a-z0-9_\-]{0,40}["']?\s*(?:[:=]|=>|:=)\s*(?:r|b|f|TEXT\()?["']?([^\s"',;<>(){}\[\]]{8,200})""")
PLACE = re.compile(rb"(?i)^(?:your|my|the|xxx+|\*+|\.\.\.|example|change|dummy|placeholder|none|null|true|false|os\.|self\.|args?\.|env|getenv|process\.|\$|%|/|\.\.?/|[a-z]:[\\/]|https?://|f?string|int\b|std::|const\b)|(?i:example|placeholder|xxxx)")
# ordinary forms, in which the secret may be a plain word (letters only): kind, pattern with the value in the last group
_P = rb"(?:password|passwd|passphrase|pwd|parola|sifre|\xc5[\x9e\x9f]ifre|[\xde\xfe]ifre)"; _S = rb"(?:password|passwd|passphrase|parola|sifre|\xc5[\x9e\x9f]ifre|token|secret|api[_\-]?key|anahtar)"
WORDS = [(k, re.compile(p)) for k, p in (
    ("password in quotes", rb"(?i)(?<![A-Za-z])" + _P + rb"[a-z0-9_]{0,20}[\"']?\s*(?:=|:|=>|:=)\s*[rbf]?[\"']([^\"'\s<>{}$%]{6,80})[\"']"),
    ("password in a settings line", rb"(?im)^\s*(?:export\s+|set\s+|\$env:)?[a-z0-9_.]*(?:password|passwd|passphrase|secret|parola|sifre|\xc5[\x9e\x9f]ifre)[a-z0-9_]*\s*=\s*([^\s\"'$<>{}()\[\],;]{6,80})[ \t]*\r?$"),
    ("password on a command line", rb"(?i)(?<![A-Za-z0-9\-])--?" + _S + rb"(?:[ =]|\s*[\"'],\s*)[\"']?([^\s\"'<>{}$%\-=(\[|,][^\s\"'<>{}$,)]{5,120})"),
    ("password between tags", rb"(?i)<" + _S + rb"(?:\s[^<>]*)?>\s*([^\s<>{}$%][^<>{}$\n]{3,200}?)\s*</"),
    ("secret put into the environment", rb"(?i)(?:environ(?:\.setdefault\()?\[?|putenv\()\s*[\"'][A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASS|PWD)[A-Z0-9_]*[\"']\s*(?:\]\s*=|,)\s*[rbf]?[\"']([^\"'\s<>{}$]{6,300})[\"']"),
    ("user and password for curl or wget", rb"(?i)\b(?:curl|wget)\b[^\n]{0,300}?\s(?:-u|--user|--proxy-user)[ =]?[\"']?[^\s\"':$<>{}]{1,60}:([^\s\"'$<>{}]{4,120})"),
    ("UUID after a word like key or token", rb"(?i)(?:key|token|secret|anahtar|passw|parola|sifre|\xc5[\x9e\x9f]ifre|bearer)[a-z0-9_\-]{0,20}[\"']?\s*[=: ,(]{1,4}[\"']?([0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12})(?![0-9a-f\-])"),
)]
NOWORD = re.compile(rb"(?i)^(?:password|passwd|passphrase|parola|sifre|secret|token|required|optional|string|value|hidden|incorrect|invalid|missing|changeme|_+|-+|\*+|\.+)$")
# long tokens of unknown format: checked for randomness in looks_random
TOKEN = re.compile(rb"(?<![A-Za-z0-9+/_\-=.])[A-Za-z0-9+/_\-]{24,512}={0,2}(?![A-Za-z0-9+/_\-])")
HEX = re.compile(rb"(?<![0-9A-Za-z])(?:[0-9a-f]{128}|[0-9a-f]{96}|[0-9a-f]{64}|[0-9a-f]{56}|[0-9a-f]{48}|[0-9a-f]{40}|[0-9a-f]{32}|[0-9A-F]{64}|[0-9A-F]{40}|[0-9A-F]{32})(?![0-9A-Za-z])")

MAIL = re.compile(rb"(?<![A-Za-z0-9._%+\-/])[A-Za-z0-9][A-Za-z0-9._%+\-]{2,40}@(?:[A-Za-z0-9\-]{2,40}\.){1,3}(?:com|org|net|io|de|tr|edu|gov|ai|dev|me|co|info|uk|eu|fr|app|gg)(?![A-Za-z0-9])")
MAIL_OK = re.compile(rb"(?i)noreply@anthropic\.com$|@example\.(?:com|org|net)$|^git@")
PHONE = re.compile(rb"(?<![\d.])(?:\+90|0090|0)[ \-]?\(?5\d{2}\)?[ \-]?\d{3}[ \-]?\d{2}[ \-]?\d{2}(?![\d.])")
HOME = re.compile(rb"(?i)(?:[a-z]:[\\/]+users[\\/]+|/(?:[a-z]|mnt/[a-z])/users/|(?<![A-Za-z0-9_.])/users/(?=[a-z0-9._\-]+/)|(?<![A-Za-z0-9_.])/home/)([A-Za-z0-9._\-]+(?: [A-Z][A-Za-z0-9._\-]+)?)")
HOME_OK = {b"public", b"default", b"runner", b"user", b"username", b"name", b"you", b"<user>", b"buildmachine"}
DRIVE = re.compile(rb"(?<![A-Za-z0-9_%\\])([A-Za-z]):(?:/|\\{1,4})(?![/\\])([A-Za-z0-9_.+$ \-]{2,60})(?=[\\/\"'\s;,)]|$)((?:[\\/]+[^\\/\"'\s<>|*?:]+){0,3})")
DRIVE2 = re.compile(rb"(?<![A-Za-z0-9_.$}/\\])/([a-z])/(?=[A-Z][A-Za-z0-9_\-]{3,}/)[A-Za-z0-9_\-]+")          # Git Bash style
DRIVE3 = re.compile(rb"(?i)(?<![A-Za-z0-9_.$}/\\])/mnt/([a-z])/([a-z0-9_.\- ]{2,60}?)(?=[/\"'\s;,)]|$)|\bfile:/{1,3}([a-z])(?::|%3a)(?:/|%2f)([a-z0-9_.%\-]{2,60})")          # WSL, address of a file
DRIVE4 = re.compile(rb"(?<![A-Za-z0-9_.$}/\\])/([a-z])/([a-z0-9][A-Za-z0-9_.\-]{2,40})(?=/)")          # Git Bash, small letters: only when the folder exists on this PC
DRIVE_OK = re.compile(rb"(?i)^(?:windows|program files(?: \(x86\))?|programdata|build$|\+\+ue|p4|perforce|users$|dummy|foo|path|temp|tmp|jenkins|workspace)")
_T = os.path.join(HERE, "agent_terms.json")          # optional, not in the public copy: [[kind, "FAIL" or "note", pattern], ...] for private notes of the makers
AGENT = [(k, l, re.compile(p.encode("utf-8"))) for k, l, p in (json.load(open(_T, encoding="utf-8")) if os.path.exists(_T) else [])]
TELL = {b"prompt", b"workflow", b"parameters", b"comment", b"author", b"artist", b"source", b"description", b"title", b"copyright"}        # in a picture inside another file; a loose picture fails with any metadata
STR8, STR16, STR16B = re.compile(rb"[\x20-\x7e\t]{6,}"), re.compile(rb"(?:[\x20-\x7e]\x00){6,}"), re.compile(rb"(?:\x00[\x20-\x7e]){6,}")
TEXT = {"py", "sh", "md", "txt", "json", "ini", "cs", "cpp", "h", "hpp", "inl", "c", "hlsl", "usf", "ush", "uproject", "uplugin", "csv", "xml", "html", "js", "yml", "yaml", "toml", "cfg", "bat", "ps1", "log", "svg", "gitignore"}
RISKY = re.compile(r"(?i)(?:^|/)(?:\.env[^/]*|id_(?:rsa|dsa|ecdsa|ed25519)[^/]*|\.netrc|\.npmrc|\.pypirc|credentials?(?:\.\w+)?|secrets?\.\w+|[^/]*\.(?:pem|pfx|p12|key|kdbx|keystore|jks|ppk|pdb|dmp|rdp|ovpn|blend1))$|(?:^|/)_raw/|\.(?:claude|codex|gemini)/")


# ---------------------------------------------------------------- personal words, read from this PC
def private_terms():
    """[(kind, level, word, whole)]: whole = also a hit outside a path"""
    T = []; add = lambda k, l, w, whole=True: w and T.append((k, l, w.strip(), whole))
    u = os.environ.get("USERNAME") or os.environ.get("USER") or ""
    if len(u) >= 4 and u.lower() not in ("user", "admin", "administrator", "runner", "root"): add("Windows user name", FAIL, u)
    c = os.environ.get("COMPUTERNAME", ""); add("name of this PC", FAIL, c if len(c) >= 6 else "")
    try:                                                          # full name of the Windows account
        import ctypes
        class U10(ctypes.Structure): _fields_ = [(k, ctypes.c_wchar_p) for k in ("name", "comment", "usr", "full")]
        p = ctypes.POINTER(U10)()
        if u and ctypes.windll.netapi32.NetUserGetInfo(None, ctypes.c_wchar_p(u), 10, ctypes.byref(p)) == 0:
            full = p.contents.full or ""; ctypes.windll.netapi32.NetApiBufferFree(p)
            if len(full) >= 6: add("full name of the account", FAIL, full)
            for w in full.split()[1:]: add("surname of the account", FAIL, w if len(w) >= 5 else "")
    except (ImportError, AttributeError, OSError): pass
    top = None; d = ROOT                                          # outermost Git repository around this script
    while os.path.dirname(d) != d:
        if os.path.exists(os.path.join(d, ".git")): top = d
        d = os.path.dirname(d)
    if top:
        g = lambda k: subprocess.run(["git", "-C", top, "config", k], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
        m = g("user.email"); add("Git e-mail", FAIL, m); add("Git user name", NOTE, g("user.name") if len(g("user.name")) >= 5 else "")
        if "+" in m: add("number of the Git account", FAIL, m.split("+")[0] if len(m.split("+")[0]) >= 6 else "")
        inside = {x.lower() for x in os.listdir(top)}; d = os.path.dirname(top); home = os.path.expanduser("~").lower()
        while os.path.dirname(d) != d and d.lower() != home and os.path.dirname(d).lower() != home:
            for x in os.listdir(d):
                p = os.path.join(d, x)
                if p.lower() == top.lower() or top.lower().startswith(p.lower() + os.sep) or x.lower() in inside or not os.path.isdir(p) or len(x) < 4 or x[0] in ".$": continue
                add("name of another project", FAIL, x, bool(re.search(r"[_\-]|\d", x)) and len(x) >= 6)
            d = os.path.dirname(d)
    for f in (os.environ.get("SUNSET_PRIVATE_TERMS", ""), os.path.join(top or ROOT, ".locks", "private_terms.txt")):
        if f and os.path.isfile(f):
            for l in open(f, encoding="utf-8-sig"):
                if len(l.strip()) >= 4 and l[0] != "#": add("private word", FAIL, l)
    return T


def term_rules():
    R = []
    for k, l, w, whole in private_terms():
        e = {w.encode(c, "ignore") for c in ("utf-8", "cp1254")}; w8 = b"(?:" + b"|".join(re.escape(x) for x in e) + b")"
        R.append((k, l, re.compile(rb"(?i)(?<![A-Za-z0-9])" + w8 + rb"(?![A-Za-z0-9])" if whole else rb"(?i)[\\/]" + w8 + rb"[\\/]"), w.encode("utf-16-le") if any(ord(c) > 126 for c in w) else None))
    return R


# ---------------------------------------------------------------- tests for single values
def entropy(s):
    n = len(s); return -sum(c / n * math.log2(c / n) for c in collections.Counter(s).values())


def cls(c): return 0 if 48 <= c <= 57 else 1 if 65 <= c <= 90 else 2 if 97 <= c <= 122 else 3


def looks_random(s):
    """True for tokens that a generator made: high entropy and letters, capitals and digits in no order. Names in code change class seldom."""
    s = s.rstrip(b"="); n = len(s)
    if n < 24 or n > 400: return False
    k = [cls(c) for c in s]; sym = k.count(3)
    if sym > n * 0.2 or not k.count(0) or not (k.count(1) or k.count(2)): return False
    if sum(map(len, re.findall(rb"(?:^|[/_\-])([A-Za-z]{4,})(?=[/_\-]|$)", s))) >= n * 0.3 or s.count(b"/") >= 2 and max(map(len, s.split(b"/"))) < 20: return False    # a path or a name with words
    if re.fullmatch(rb"[0-9a-fA-F\-]+", s): return False                                         # hex and GUID: see HEX
    turn = sum(a != b for a, b in zip(k, k[1:])) / (n - 1); mixed = k.count(1) >= 2 and k.count(2) >= 2
    if re.search(rb"[a-z]{7,}|[A-Z]{8,}|\d{9,}", s) and turn < 0.45 or s == b"W5M0MpCehiHzreSzNTczkc9d": return False     # the last one stands in every XMP block
    if not mixed and max(map(len, re.split(rb"[/_\-]", s))) < 24: return False                    # NAMES_LIKE_THIS_16X8
    return entropy(s) >= (3.9 if n < 40 else 4.3) and turn >= (0.42 if mixed else 0.36) and (mixed or k.count(0) >= 4)


def secret_like(v):
    v = v.strip(b"\"'`)"); n = len(v)
    if n < 8 or PLACE.search(v) or re.fullmatch(rb"[A-Za-z_][A-Za-z_.:\->]*", v) or re.fullmatch(rb"[\d.,:\-]+", v): return False
    if re.fullmatch(rb"[A-Za-z_]\w*(?:[.(\[].*|::.*)", v) and entropy(v) < 4: return False                   # an expression in code
    return entropy(v) >= 2.75 and (any(cls(c) == 0 for c in v) or entropy(v) >= 3.6)


_seen = {}
def on_this_pc(drive, folder):
    """programs carry paths of the computers they were built on; only those that exist here are ours (the engine's own folder is no secret)"""
    k = f"{drive}:/{folder}".lower()
    if k not in _seen: _seen[k] = os.path.isdir(k) and folder.lower() != "epic games"
    return _seen[k]


def mask(v):
    v = v if isinstance(v, bytes) else str(v).encode(); return v[:3].decode("latin-1") + "***" + f" ({len(v)} chars)"


# ---------------------------------------------------------------- scanning
class Scan:
    def __init__(self, rules): self.rules = rules; self.out = []

    def hit(self, level, kind, name, where, val=b""): self.out.append([level, kind, name, where, mask(val) if val else ""])

    def text(self, d, name, at, binary=False, numbers=False):
        """d: bytes; at: function from offset to a place; numbers: the text may be a table of numbers in disguise, so no test for randomness"""
        for k, r in KEYS:
            for m in r.finditer(d):
                v = m.group(0)
                if k == "authorization header" and (PLACE.search(re.split(rb"[\s:=,\"']+", v)[-1]) or not re.search(rb"\d", v)): continue
                if k in ("OpenAI style key", "Azure key") and entropy(v) < 3.6: continue
                if k == "password in an address" and re.search(rb"(?i)//(?:foo|abc|user|username|name):|:password@|@(?:abc|host|example)\.", v): continue
                if binary and k in ("Discord bot token", "Telegram bot token") and entropy(v) < 4: continue
                self.hit(FAIL, k, name, at(m.start()), v)
        seen = set()
        for k, x in WORDS:
            for m in x.finditer(d):
                v = m.group(1)
                if PLACE.search(v) or NOWORD.search(v) or k.startswith(("password on", "password in a s")) and re.fullmatch(rb"[A-Z_]+|[A-Za-z_]+\.[A-Za-z_.]+|\d+(?:\.\d+)?", v) or k != "UUID after a word like key or token" and len(set(v)) < 4: continue
                seen.add(m.start(1)); self.hit(NOTE if binary else FAIL, k, name, at(m.start()), v)
        for m in ASSIGN.finditer(d):
            if m.start(1) in seen: continue
            if secret_like(m.group(1)): seen.add(m.start(1)); self.hit(NOTE if binary else FAIL, "value of a name like key, token or password", name, at(m.start()), m.group(1))
        for m in () if numbers else TOKEN.finditer(d):
            if m.start() not in seen and looks_random(m.group(0)): self.hit(NOTE if binary else FAIL, "random token of unknown format", name, at(m.start()), m.group(0))
        n = 0
        for m in HEX.finditer(d):
            v = m.group(0)
            if entropy(v) < 3 or v.isdigit(): continue
            if re.search(rb"(?i)key|token|secret|auth|passw", d[max(0, m.start() - 40):m.start()]) and not binary: self.hit(FAIL, "hex string after a word like key or token", name, at(m.start()), v)
            elif n < 3: n += 1; self.hit(NOTE, "long hex string (hash or key)", name, at(m.start()), v)
        for m in MAIL.finditer(d):
            if not MAIL_OK.search(m.group(0)): self.hit(NOTE if binary else FAIL, "e-mail address", name, at(m.start()), m.group(0))
        if not binary:
            for m in PHONE.finditer(d): self.hit(FAIL, "phone number", name, at(m.start()), m.group(0))
        for m in HOME.finditer(d):
            if m.group(1).lower() not in HOME_OK: self.hit(FAIL, "home folder path", name, at(m.start()), m.group(1))
        for m in DRIVE.finditer(d):
            f = m.group(2).strip()
            if DRIVE_OK.search(f) or binary and (len(f) < 4 or not m.group(3)): continue
            self.hit(NOTE if binary and not on_this_pc(m.group(1).decode(), f.decode("latin-1")) else FAIL, "absolute path", name, at(m.start()), m.group(0))
        if not binary:
            for m in DRIVE2.finditer(d): self.hit(FAIL, "absolute path", name, at(m.start()), m.group(0))
            for m in DRIVE4.finditer(d):
                if on_this_pc(m.group(1).decode(), m.group(2).decode()): self.hit(FAIL, "absolute path", name, at(m.start()), m.group(0))
        for m in DRIVE3.finditer(d):
            if not DRIVE_OK.search(m.group(2) or m.group(4)): self.hit(NOTE if binary and not on_this_pc((m.group(1) or m.group(3)).decode(), (m.group(2) or m.group(4)).decode()) else FAIL, "absolute path", name, at(m.start()), m.group(0))
        for k, l, r in AGENT:
            for m in r.finditer(d): self.hit(NOTE if binary and k == "note about the owner" else l, k, name, at(m.start()), m.group(0))
        for k, l, r, _ in self.rules:
            for m in r.finditer(d): self.hit(l, k, name, at(m.start()), m.group(0).strip(b"\\/"))

    def strings(self, d, name, base=0, tag=""):
        """8 bit and UTF-16 strings of binary data"""
        for r, w, step in ((STR8, "", 1), (STR16, " UTF-16", 2), (STR16B, " UTF-16 big endian", 2)):
            pos, parts, off = [], [], 0
            for m in r.finditer(d if r is not STR16B else STR16.sub(lambda m: b"\1" * len(m.group(0)), d)):
                s = m.group(0); s = s if step == 1 else s[::2] if r is STR16 else s[1::2]
                pos.append((off, m.start())); parts.append(s); off += len(s) + 1
            if not parts: continue
            j = b"\n".join(parts); starts = [p[0] for p in pos]
            import bisect
            def at(o, pos=pos, starts=starts, step=step, w=w): i = bisect.bisect_right(starts, o) - 1; return f"{tag}byte {base + pos[i][1] + (o - pos[i][0]) * step}{w}"
            self.text(j, name, at, True, d[:4] == b"glTF" and step == 2)
        for k, l, _, u in self.rules:
            if u and (i := d.find(u)) >= 0: self.hit(l, k, name, f"{tag}byte {base + i} UTF-16", u)

    def lines(self, d, name, tag=""):
        """text; a place is a line number"""
        import bisect
        nl = [m.start() for m in re.finditer(rb"\n", d)]
        self.text(d, name, lambda o: f"{tag}line {bisect.bisect_left(nl, o) + 1}")

    def png(self, d, name, tag, i):
        """chunks of the PNG at offset i; pixels are skipped. returns its end"""
        i += 8
        while i + 12 <= len(d):
            n, t = struct.unpack(">I4s", d[i:i + 8]); c = d[i + 8:i + 8 + n]
            if not t.isalpha(): break
            if t in (b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME") or t not in (b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS", b"gAMA", b"cHRM", b"sRGB", b"iCCP", b"pHYs", b"sBIT", b"bKGD", b"cICP", b"acTL", b"fcTL", b"fdAT", b"hIST", b"mDCV", b"cLLI"):
                k, _, v = c.partition(b"\0")
                try: v = zlib.decompress(v[1:]) if t == b"zTXt" else (lambda f, r: zlib.decompress(r) if f else r)(v[0], v[2:].split(b"\0", 2)[-1]) if t == b"iTXt" else v
                except (zlib.error, IndexError): pass
                if t != b"tIME": self.hit(NOTE if "picture at" in tag and k.lower() not in TELL else FAIL, "picture metadata", name, f"{tag}PNG {t.decode('latin-1')} '{k[:20].decode('latin-1') if t[1:] != b'XIf' else ''}'", v[:3] and v)
                self.lines(v, name, f"{tag}PNG {t.decode('latin-1')} "); (b"\0" in v[:200]) and self.strings(v, name, 0, f"{tag}PNG {t.decode('latin-1')} ")
            i += 12 + n
            if t == b"IEND": break
        return i

    def jpeg(self, d, name, tag, i):
        i += 2
        while i + 4 <= len(d) and d[i] == 0xFF and d[i + 1] not in (0xDA, 0xD9):
            t, n = d[i + 1], struct.unpack(">H", d[i + 2:i + 4])[0]; c = d[i + 4:i + 2 + n]
            if n < 2: break
            if t == 0xE1 and re.search(rb"\x88\x25\x00\x04|\x25\x88\x04\x00", c[:600]): self.hit(FAIL, "picture with a place (GPS)", name, tag + "JPEG Exif")
            if t == 0xFE or t in (0xE1, 0xED) or 0xE3 <= t <= 0xEC: self.hit(NOTE if "picture at" in tag else FAIL, "picture metadata", name, f"{tag}JPEG {'comment' if t == 0xFE else 'APP%d' % (t - 0xE0)}", c); self.strings(c, name, i + 4, tag + "JPEG ")
            i += 2 + n
        return i

    def pictures(self, d, name, tag=""):
        """pictures inside any other file (GLB, FBX, FLAC covers, packages)"""
        for m in re.finditer(rb"\x89PNG\r\n\x1a\n", d): self.png(d, name, f"{tag}picture at byte {m.start()} ", m.start())
        for m in re.finditer(rb"\xff\xd8\xff(?:\xe0..JFIF\0|\xe1..(?:Exif\0|http:)|\xfe..[\x20-\x7e]{8})", d, re.S): self.jpeg(d, name, f"{tag}picture at byte {m.start()} ", m.start())

    def inside(self, d, name, tag=""):
        """readable parts of binary files, tested like text: the JSON of a GLB, the tags of a FLAC"""
        if d[:4] == b"glTF" and d[16:20] == b"JSON": self.text(d[20:20 + struct.unpack("<I", d[12:16])[0]], name, lambda o: f"{tag}GLB text, byte {20 + o}", numbers=True)
        if d[:4] == b"fLaC":
            i = 4
            while i + 4 <= len(d):
                k, n = d[i], int.from_bytes(d[i + 1:i + 4], "big")
                if k & 127 == 4: self.text(d[i + 4:i + 4 + n], name, lambda o, i=i: f"{tag}FLAC tag, byte {i + 4 + o}")
                i += 4 + n
                if k & 128: break

    def data(self, d, name, tag="", depth=0, ext=""):
        if not d: return
        ext = ext or name.rsplit("/", 1)[-1].rsplit(".", 1)[-1].lower()
        if d[:2] in (b"\xff\xfe", b"\xfe\xff"):
            try: return self.lines(d.decode("utf-16").encode("utf-8"), name, tag)
            except UnicodeError: pass
        if d[:8] == b"\x89PNG\r\n\x1a\n":
            e = self.png(d, name, tag, 0)
            if len(d) > e: self.hit(NOTE, "data after the end of a picture", name, f"{tag}byte {e}"); self.strings(d[e:], name, e, tag)
            return
        if d[:3] == b"\xff\xd8\xff": self.jpeg(d, name, tag, 0); return self.strings(d[-4096:], name, max(0, len(d) - 4096), tag)
        if d[:2] == b"\x1f\x8b" and depth < 4:
            n = d.find(b"\0", 10) if d[3] & 8 else -1
            if n > 0: self.lines(d[10:n], name, f"{tag}gz name ")
            try: return self.data(gzip.decompress(d), name, f"{tag}gz: ", depth + 1, "bin")
            except (OSError, EOFError, zlib.error): self.hit(NOTE, "cannot be unpacked", name, tag + "gz")
        if d[:4] == b"PK\3\4" and depth < 4:
            try:
                with zipfile.ZipFile(io.BytesIO(d)) as z:
                    if z.comment: self.lines(z.comment, name, tag + "zip comment ")
                    for i in z.infolist(): self.lines(i.filename.encode(), name, f"{tag}zip entry name "); self.data(z.read(i), name, f"{tag}{i.filename}: ", depth + 1, i.filename.rsplit(".", 1)[-1].lower())
                return
            except (zipfile.BadZipFile, RuntimeError, NotImplementedError, zlib.error): self.hit(NOTE, "cannot be unpacked", name, tag + "zip")
        if d[:7] == b"BLENDER" or d[:4] == b"\x28\xb5\x2f\xfd":
            if d[:4] == b"\x28\xb5\x2f\xfd":
                try:
                    try: from compression import zstd
                    except ImportError: import zstandard as zstd
                    d = zstd.decompress(d) if hasattr(zstd, "decompress") else d
                except Exception: self.hit(NOTE, "cannot be unpacked", name, tag + "zstd")
        head = d[:8192]
        if b"\0" not in head and (ext in TEXT or not re.search(rb"[\x01-\x08\x0e-\x1a]", head)):
            return self.lines(d[3:] if d[:3] == b"\xef\xbb\xbf" else d, name, tag)
        self.strings(d, name, 0, tag); self.pictures(d, name, tag); self.inside(d, name, tag)


# ---------------------------------------------------------------- work for one process
_R = None
def rules():
    global _R
    if _R is None: _R = term_rules()
    return _R


def calm():
    try: import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)    # below normal: others work here too
    except (ImportError, AttributeError): pass


def do_files(tasks):
    s = Scan(rules()); n = b = 0
    for path, name, off, size in tasks:
        try:
            with open(path, "rb") as f: f.seek(off); d = f.read(size)
        except OSError as e: s.hit(NOTE, "cannot be read", name, type(e).__name__); continue
        n += off == 0; b += len(d)
        if off == 0:
            s.lines(name.encode("utf-8", "replace"), name, "file name ")
            if RISKY.search(name): s.hit(FAIL, "file of a private kind", name, "file name")
        try:
            if size > CHUNK: s.strings(d, name, off); s.pictures(d, name, f"from byte {off}: ")
            else: s.data(d, name)
        except Exception as e: s.hit(NOTE, "scan error", name, f"{type(e).__name__}: {e}"[:80])
    return s.out, n, b


def do_blobs(a):
    repo, items = a; s = Scan(rules()); n = b = 0
    p = subprocess.Popen(["git", "-C", repo, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    for sha, name in items:
        p.stdin.write(sha.encode() + b"\n"); p.stdin.flush(); h = p.stdout.readline().split()
        d = p.stdout.read(int(h[2])); p.stdout.read(1); n += 1; b += len(d)
        try: s.data(d, name)
        except Exception as e: s.hit(NOTE, "scan error", name, f"{type(e).__name__}: {e}"[:80])
    p.stdin.close(); p.wait(); return s.out, n, b


def spread(sized, jobs):
    """lists of about equal work, largest first"""
    k = max(1, min(len(sized), jobs * 6)); box = [[0, i, []] for i in range(k)]
    import heapq
    for size, t in sorted(sized, key=lambda x: -x[0]): x = heapq.heappop(box); x[0] += size + 20000; x[2].append(t); heapq.heappush(box, x)
    return [x[2] for x in sorted(box, reverse=True) if x[2]]


def run(fn, parts, jobs):
    out, n, b = [], 0, 0
    if jobs <= 1 or len(parts) <= 1: res = map(fn, parts)
    else: ex = cf.ProcessPoolExecutor(jobs, initializer=calm); res = ex.map(fn, parts)
    for o, i, j in res: out += o; n += i; b += j
    return out, n, b


def scan_files(files, jobs=8):
    """files: [(path, name)]"""
    sized = []
    for p, name in files:
        try: n = os.path.getsize(p)
        except OSError: n = 0
        if n <= CHUNK: sized.append((n, (p, name, 0, CHUNK)))
        else: sized += [(CHUNK, (p, name, o, CHUNK + LAP)) for o in range(0, n, CHUNK)]
    out, n, b = run(do_files, spread(sized, jobs), jobs)
    for p, name in files:
        if name.lower().endswith((".ucas", ".pak")): out.append([NOTE, "packed container: only its uncompressed parts are readable; scan the cooked files too", name, "", ""])
    return out, n, b


def scan_folder(top, jobs=8):
    files = [(top, os.path.basename(top))] if os.path.isfile(top) else []
    for d, ds, fs in os.walk(top):
        if ".git" in ds: ds.remove(".git")
        files += [(os.path.join(d, f), os.path.relpath(os.path.join(d, f), top).replace("\\", "/")) for f in fs]
    return scan_files(files, jobs)


def git(repo, *a, data=None): return subprocess.run(["git", "-C", repo, *a], capture_output=True, input=data, check=True).stdout


def scan_history(repo, jobs=8):
    names = {}
    for l in git(repo, "rev-list", "--all", "--objects", "--reflog").decode("utf-8", "replace").splitlines():
        sha, _, n = l.partition(" "); names.setdefault(sha, n)
    objs = [l.split() for l in git(repo, "cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype) %(objectsize)").decode().splitlines()]
    blobs = [(int(s), (h, f"{names.get(h) or '(no name: not reachable)'} @{h[:8]}")) for h, t, s in objs if t == "blob"]
    out, n, b = run(do_blobs, [(repo, p) for p in spread(blobs, jobs)], jobs); s = Scan(rules())
    seen = set()
    for h, t, _ in objs:
        if t in ("commit", "tag"):
            d = git(repo, "cat-file", t, h); s.lines(d.split(b"\n\n", 1)[-1], f"{t} {h[:8]}", "message ")
            for l in d.split(b"\n\n", 1)[0].splitlines():
                if l.split(b" ")[0] in (b"author", b"committer", b"tagger"): seen.add(re.sub(rb" \d+ [+\-]\d+$", b"", l.split(b" ", 1)[1]))
    for w in seen: s.lines(w, "authors in the history", "")
    allnames = set(names.values()) | set(git(repo, "log", "--all", "--reflog", "--format=", "--name-only", "-z").decode("utf-8", "replace").replace("\n", "\0").split("\0"))
    for f in sorted(allnames):
        if f: s.lines(f.encode(), f, "file name "); RISKY.search(f) and s.hit(FAIL, "file of a private kind", f, "file name")
    for r in git(repo, "for-each-ref", "--format=%(refname)").decode().split(): s.lines(r.encode(), r, "ref name ")
    print(f"history: {len(blobs)} blobs, {sum(o[1] == 'commit' for o in objs)} commits, {len(allnames)} file names, {len(seen)} author fields")
    return out + s.out, n, b


def scan_untracked(repo, jobs=8):
    files = []
    for w in [l[9:] for l in git(repo, "worktree", "list", "--porcelain").decode("utf-8", "replace").splitlines() if l.startswith("worktree ")]:
        u = [x for x in git(w, "ls-files", "-o", "-m", "--exclude-standard", "-z").decode("utf-8", "replace").split("\0") if x and os.path.isfile(os.path.join(w, x))]
        print(f"untracked or changed: {len(u):5d} in {os.path.basename(w)}"); files += [(os.path.join(w, x), f"[{os.path.basename(w)}] {x}") for x in dict.fromkeys(u)]
    return scan_files(files, jobs)


# ---------------------------------------------------------------- report
def report(out, a, t0, n, b):
    ok = json.load(open(os.path.join(HERE, "audit_ok.json"), encoding="utf-8")) if os.path.exists(os.path.join(HERE, "audit_ok.json")) else []
    G = collections.OrderedDict(); passed = 0
    for l, k, f, w, m in sorted(out, key=lambda x: (x[0], x[1], x[2])):
        if any(k == o["kind"] and fnmatch.fnmatch(f, o["file"]) for o in ok): passed += 1; continue
        G.setdefault((l, k, f), []).append((w, m))
    fails = [g for g in G if g[0] == FAIL]; notes = [g for g in G if g[0] == NOTE]
    show = fails + (notes if a.notes else [])
    for l, k, f in show[:a.max]:
        v = G[l, k, f]; print(f"{l}  {k}\n      {f}: " + "; ".join(dict.fromkeys(f"{w} {m}".strip() for w, m in v[:4])) + (f"; and {len(v) - 4} more" if len(v) > 4 else ""))
    if len(show) > a.max: print(f"... {len(show) - a.max} more, see --json")
    if a.json: json.dump([{"level": l, "kind": k, "file": f, "places": v} for (l, k, f), v in G.items()], open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    c = collections.Counter(g[1] for g in fails); d = collections.Counter(g[1] for g in notes)
    if c: print("FAIL by kind (files):", ", ".join(f"{k} {v}" for k, v in c.most_common()))
    if d: print("notes by kind (files):", ", ".join(f"{k} {v}" for k, v in d.most_common()))
    print(f"{'FOUND' if fails else 'CLEAN'}: {n} files, {b / 1e6:.0f} MB, {len(fails)} findings, {len(notes)} notes, {passed} reviewed hits passed over, {time.time() - t0:.0f} s")
    return 1 if fails else 0


# ---------------------------------------------------------------- self test: secrets made up on the spot, never stored
def selftest(jobs=1):
    import random
    from PIL import Image
    from PIL.PngImagePlugin import PngInfo
    R = random.Random(); an = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"; r = lambda n, s=an: "".join(R.choice(s) for _ in range(n))
    b64 = lambda n: r(n, an + "-_")
    S = {"Hugging Face token": "hf_" + r(34), "Anthropic key": "sk-ant-api03-" + b64(80), "OpenAI style key": "sk-proj-" + b64(60), "Google API key": "AIza" + b64(35),
         "GitHub token": "ghp_" + r(36), "Slack token": "xoxb-" + r(12, "0123456789") + "-" + r(24), "AWS key id": "AKIA" + r(16, "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"),
         "JWT": "eyJ" + b64(20) + ".eyJ" + b64(40) + "." + b64(43), "Stripe key": "sk_live_" + r(24), "Discord bot token": "M" + b64(23) + "." + b64(6) + "." + b64(30),
         "private key": "-----BEGIN RSA PRIVATE KEY-----\n" + r(64) + "\n" + r(64), "random token of unknown format": r(12) + "7a" + r(6) + "Q3" + r(18), "e-mail address": "someone.private" + "@some-mail.com",
         "password in an address": "https://admin:" + r(12) + "@files.some-host.com/x"}
    while not looks_random(S["random token of unknown format"].encode()): S["random token of unknown format"] = r(40)
    pw = 'db_password = "' + r(6) + "!7" + r(6) + '"'
    with tempfile.TemporaryDirectory() as t:
        w = lambda f, d: open(os.path.join(t, f), "wb").write(d); made = []
        noise = lambda n: R.randbytes(n)
        for i, (k, v) in enumerate(S.items()):
            w(f"{i:02d}_text.py", f"# setup\nx = 1\ny = '{v}'\n".encode()); made.append((f"{i:02d}_text.py", k))
            p = PngInfo(); p.add_text("workflow", json.dumps({"nodes": [{"value": v}]}), zip=bool(i % 2)); f = f"{i:02d}_meta.png"; Image.new("RGB", (16, 16)).save(os.path.join(t, f), pnginfo=p); made += [(f, k), (f, "picture metadata")]
            w(f"{i:02d}_utf16.bin", noise(5000) + b"\0\0" + v.replace("\n", " ").encode("utf-16-le") + b"\0\0" + noise(5000)); made.append((f"{i:02d}_utf16.bin", k))
            w(f"{i:02d}_ascii.uasset", noise(3000) + b"\0" + v.encode() + b"\0" + noise(3000)); made.append((f"{i:02d}_ascii.uasset", k))
        v = S["Hugging Face token"].encode(); w("a.json.gz", gzip.compress(b'{"t": "' + v + b'"}')); made.append(("a.json.gz", "Hugging Face token"))
        with zipfile.ZipFile(os.path.join(t, "b.npz"), "w", zipfile.ZIP_DEFLATED) as z: z.writestr("names.npy", b"\x93NUMPY\1\0" + v)
        made.append(("b.npz", "Hugging Face token")); w("c.py", pw.encode()); made.append(("c.py", "password in quotes"))
        g = open(os.path.join(t, "00_meta.png"), "rb").read(); w("d.glb", b"glTF" + noise(400) + g + noise(400)); made += [("d.glb", "picture metadata"), ("d.glb", "Hugging Face token")]
        w("e.md", ("see C:" + "\\Users\\somebody\\Desktop and E:" + "/Work/Secret Game/x.txt\n").encode()); made += [("e.md", "home folder path"), ("e.md", "absolute path")]
        word = r(4, an[26:52]) + "sunny" + r(3, an[26:52]); uid = "-".join(r(n, "0123456789abcdef") for n in (8, 4, 4, 4, 12)); eq = " = "
        for i, (k, l) in enumerate((("password in quotes", f'password{eq}"{word}"'), ("password in quotes", f"'passwd': '{word}',"), ("password in quotes", f'şifre{eq}"{word}"'), ("password in quotes", f'{{"parola": "{word}"}}'), ("password in a settings line", f"DB_PASSWORD={word}"),
                                    ("password on a command line", f"tool --password {word} --quiet"), ("password on a command line", f'run(["tool", "--password", "{word}"])'), ("password between tags", f"<password>{word}</password>"), ("secret put into the environment", f'os.environ["MY_API_KEY"]{eq}"{word}"'),
                                    ("user and password for curl or wget", f"curl -s -u admin:{word} https://some-host.com/x"), ("UUID after a word like key or token", f"api_key: {uid}"), ("value of a name like key, token or password", f"anahtar{eq}{r(7)}7{r(8)}"), ("absolute path", "cp /mnt/d" + "/Secret_Game/x ."),
                                    ("absolute path", "see file:///E" + "%3A/Work/x.html"), ("absolute path", "see file:///E" + ":/Work/x.html"))):
            w(f"o{i:02d}.txt", ("first line\n" + l + "\nlast line\n").encode()); made.append((f"o{i:02d}.txt", k))
        up = os.path.abspath(ROOT).replace("\\", "/").split("/")
        if len(up) > 2 and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.\-]{2,40}", up[1]): w("p.sh", f"cd /{up[0][0].lower()}/{up[1].lower()}/x\n".encode()); made.append(("p.sh", "absolute path"))
        j = json.dumps({"asset": {"version": "2.0"}, "extras": {"note": S["GitHub token"], "password": word}}).encode(); j += b" " * (-len(j) % 4); w("e.glb", b"glTF" + struct.pack("<III", 2, 28 + len(j) + 64, len(j)) + b"JSON" + j + struct.pack("<I", 64) + b"BIN\0" + noise(64)); made += [("e.glb", "GitHub token"), ("e.glb", "password in quotes")]
        c = f"comment=password: '{word}'".encode(); c = struct.pack("<I", 4) + b"test" + struct.pack("<I", 1) + struct.pack("<I", len(c)) + c; w("f.flac", b"fLaC\0\0\0\x22" + bytes(34) + b"\x84" + len(c).to_bytes(3, "big") + c + noise(500)); made.append(("f.flac", "password in quotes"))
        w(".env", b"A=1\n"); made.append((".env", "file of a private kind"))
        with open(os.path.join(t, "big.ucas"), "wb") as f:                                  # a key that lies across the border of two pieces
            f.write(noise(CHUNK - 20)); f.write(b"\0" + v + b"\0"); f.write(noise(1 << 20))
        made.append(("big.ucas", "Hugging Face token"))
        for k, l, word, _ in private_terms():
            if k in ("Windows user name", "full name of the account", "name of this PC"): f = k.replace(" ", "_") + ".dll"; w(f, noise(999) + b"\0\0" + f"x {word} y".encode("utf-16-le") + noise(999)); made.append((f, k))
        w("clean.py", b"import os\ntoken = os.environ['HF_TOKEN']\npassword = getpass()\nclass FSunsetVehicleMovementComponentSettings2D: pass\nA_SM_Building_Downtown_Tower_01_LOD0_Collision = 'D9'\n"
             b"parser.add_argument('--password', help='password of the user')\npassword = None\nsifre = input('Parola: ')\ncurl -u \"$USER:$PASS\" x\n<password>$PASS</password>\nos.environ['HF_TOKEN'] = token\nProjectID=0f0e0d0c-0b0a-4908-8706-050403020100\n/a/small/path /api/users/list\n"
             b"path = '/Game/Sunset/Characters/Teo/SKM_Teo_LOD0_Physics'\nmail = 'noreply@anthropic.com'\nE = 'C:/Program Files/Epic" b" Games/UE_5.9'\n"); w("clean.bin", noise(3 << 20))
        out, n, b = scan_folder(t, jobs)
    got = {(f, k) for l, k, f, _, _ in out if l == FAIL or not f.startswith(("o", "p.", "e.", "f."))}; miss = [m for m in made if m not in got]; false = [x for x in out if x[2].startswith("clean")]
    print(f"self test: {len(made)} planted, {len(made) - len(miss)} found, {len(S)} kinds of secret x (text, PNG metadata, UTF-16 in a binary, 8 bit in a binary), ordinary passwords, tags in GLB and FLAC, paths, {n} files, {b / 1e6:.0f} MB")
    for m in miss: print("MISSED", *m)
    for x in false: print("FALSE ALARM", *x)
    full = [v for v in [*S.values(), word] if any(v in str(x) for x in out)]; print("a secret is printed in full:", "YES" if full else "no")
    return 1 if miss or false or full else 0


def main():
    a = argparse.ArgumentParser(usage=__doc__); a.add_argument("paths", nargs="*"); a.add_argument("--history", action="store_true"); a.add_argument("--untracked", action="store_true")
    a.add_argument("--selftest", action="store_true"); a.add_argument("--json"); a.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1)); a.add_argument("--notes", action="store_true"); a.add_argument("--max", type=int, default=200)
    a = a.parse_args(); t0 = time.time(); out, n, b = [], 0, 0; sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if a.selftest: return selftest(a.jobs)
    if not a.paths and not (a.history or a.untracked): sys.exit(__doc__)
    for p in a.paths or [ROOT]:
        if not os.path.exists(p): sys.exit(f"not found: {p}")
        for on, f in ((a.history, scan_history), (a.untracked, scan_untracked), (not (a.history or a.untracked), scan_folder)):
            if on: o, i, j = f(os.path.abspath(p), a.jobs); out += o; n += i; b += j
    return report(out, a, t0, n, b)


if __name__ == "__main__": sys.exit(main())
