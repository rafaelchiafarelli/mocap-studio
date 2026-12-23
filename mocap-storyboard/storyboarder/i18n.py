"""The window's texts: English in the code, a pt-BR translation (shell/1).

As in the writer, gettext; the .po is read and compiled in memory, so there is
no build step and no .mo to keep in step. The language: STORYBOARDER_LANG, else
the system's (pt* -> pt_BR), else English.
"""
import ast
import gettext
import io
import locale
import os
import struct

from storyboarder import HERE

PO = HERE / "locale" / "{lang}" / "LC_MESSAGES" / "storyboarder.po"
_translation = gettext.NullTranslations()


def read_po(text):
    """msgid -> msgstr of a .po (no plurals, no contexts); empty translations left out."""
    out, key, field = {}, None, None
    parts = {"msgid": [], "msgstr": []}

    def done():
        k, v = "".join(parts["msgid"]), "".join(parts["msgstr"])
        if k and v:
            out[k] = v

    for line in text.splitlines():
        line = line.strip()
        if line.startswith("msgid "):
            if key is not None:
                done()
            key, field = True, "msgid"
            parts = {"msgid": [], "msgstr": []}
            parts[field].append(ast.literal_eval(line[6:]))
        elif line.startswith("msgstr "):
            field = "msgstr"
            parts[field].append(ast.literal_eval(line[7:]))
        elif line.startswith('"') and field:
            parts[field].append(ast.literal_eval(line))
    if key is not None:
        done()
    return out


def to_mo(messages):
    """A .mo file's bytes for these messages (GNU format, little-endian)."""
    keys = sorted(messages)
    ids = [k.encode("utf-8") for k in keys]
    strs = [messages[k].encode("utf-8") for k in keys]
    n = len(keys)
    start = 7 * 4 + 16 * n
    id_table, str_table, data = [], [], b""
    for s in ids:
        id_table += [len(s), start + len(data)]
        data += s + b"\0"
    for s in strs:
        str_table += [len(s), start + len(data)]
        data += s + b"\0"
    header = struct.pack("<7I", 0x950412DE, 0, n, 7 * 4, 7 * 4 + 8 * n, 0, 0)
    return header + struct.pack(f"<{4 * n}I", *id_table, *str_table) + data


def language():
    lang = os.environ.get("STORYBOARDER_LANG")
    if lang is None:
        lang = (locale.getlocale()[0] or "")
        if not lang and os.name == "nt":
            import ctypes
            lang = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), "")
    return "pt_BR" if lang.lower().startswith(("pt", "portuguese")) else "en"


def install(lang=None):
    """Use lang ("pt_BR", "en"; None: language()) for _() from now on."""
    global _translation
    lang = lang or language()
    po = str(PO).replace("{lang}", lang)
    if lang != "en" and os.path.exists(po):
        with open(po, encoding="utf-8") as f:
            messages = read_po(f.read())
        messages[""] = "Content-Type: text/plain; charset=UTF-8\n"  # gettext reads the charset here
        _translation = gettext.GNUTranslations(io.BytesIO(to_mo(messages)))
    else:
        _translation = gettext.NullTranslations()
    return lang


def _(text):
    return _translation.gettext(text)
