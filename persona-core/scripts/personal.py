"""Private profile workspace. Only a current, explicitly selected edition can leave it."""
import base64
import binascii
import hashlib
import json
import secrets
import struct
import unicodedata
import zlib

SOCIAL = ("nickname", "city", "tagline", "bio", "interests", "looking", "contact", "photo")
CAREER = ("name", "role", "city", "email", "phone", "site", "summary", "extras")
LIMITS = {"nickname": 45, "city": 80, "tagline": 100, "bio": 500, "interests": 200,
          "looking": 240, "contact": 120, "name": 80, "role": 140, "email": 180,
          "phone": 48, "site": 300, "summary": 1400, "extras": 1200}
SKILL = {"name": 80, "level": 48, "years": 40, "proof": 600}
ENTRY = {"title": 150, "org": 180, "period": 90, "detail": 3600}
GROUPS = ("skills", "experience", "projects", "education")
IMAGE_PREFIX = "data:image/jpeg;base64,"
READ_OPS = ("profileRead", "profileSuggest", "profileScan", "profileExport")
WRITE_OPS = ("profilePut", "profileClear")


def _text(value, limit):
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError("文字过长，请精简后重试。")
    s = value.replace("\r\n", "\n").replace("\r", "\n").strip()
    if any((unicodedata.category(c) in ("Cc", "Cs") and c not in "\n\t")
           or c in "\ufffe\uffff" for c in s):
        raise ValueError("请移除无效的控制字符。")
    return s


def _fields(row, limits):
    if not isinstance(row, dict) or not row.keys() <= limits.keys():
        raise ValueError("有无法识别的字段，请刷新。")
    return {key: _text(row.get(key, ""), limit) for key, limit in limits.items()}


def _photo(url):
    if url == "":
        return url
    if not isinstance(url, str) or not url.startswith(IMAGE_PREFIX) or len(url) > 16*1024*1024:
        raise ValueError("请选一张较小的照片。")
    try:
        raw = base64.b64decode(url[len(IMAGE_PREFIX):], validate=True)
    except ValueError:
        raw = b""
    if not raw.startswith(b"\xff\xd8\xff") or not raw.endswith(b"\xff\xd9"):
        raise ValueError("照片不可读，请重新选择。")
    return url


def normalize(data):
    if not isinstance(data, dict) or set(data) - set(LIMITS) - set(GROUPS) - {"photo"}:
        raise ValueError("请刷新后重新编辑资料。")
    out = _fields({k: v for k, v in data.items() if k in LIMITS}, LIMITS)
    out["photo"] = _photo(data.get("photo", ""))
    seen = set()
    for group in GROUPS:
        rows = data.get(group, [])
        if not isinstance(rows, list) or len(rows) > (100 if group == "skills" else 40):
            raise ValueError("技能最多 100 项，每类经历最多 40 条。")
        out[group] = []
        for row in rows:
            value = _fields(row, SKILL if group == "skills" else ENTRY)
            if group == "skills":
                key = unicodedata.normalize("NFKC", value["name"]).casefold()
                if not key or key in seen:
                    raise ValueError("请填写技能名称，同一项技能只需保留一次。")
                seen.add(key)
            elif not value["title"] and not value["org"]:
                raise ValueError("请至少填写一个标题、单位或学校。")
            out[group].append(value)
    return out


def read(db):
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='personal_card'").fetchone():
        row = db.execute("SELECT revision,body FROM personal_card WHERE id=1").fetchone()
        if row:
            return {"revision": row[0], "profile": json.loads(row[1])}
    return {"revision": "", "profile": normalize({})}


def _checked(selection, choices):
    if (not isinstance(selection, list) or any(type(v) is not str or v not in choices for v in selection)
            or len(set(selection)) != len(selection)):
        raise ValueError("所选内容有变化，请重新核对。")
    return selection


def _rows(indices, data):
    if (not isinstance(indices, list) or any(type(i) is not int or not 0 <= i < len(data) for i in indices)
            or len(set(indices)) != len(indices)):
        raise ValueError("请重新勾选经历或技能。")
    return [data[i] for i in indices]


def _edition(profile, req):
    mode = req.get("mode")
    from resume_render import _LABELS
    lang = req.get("lang", "en")
    if mode not in ("social", "resume") or not isinstance(lang, str) or lang not in _LABELS:
        raise ValueError("请选择用途和语言。")
    social = mode == "social"
    fields = _checked(req.get("fields"), SOCIAL if social else CAREER)
    out = {k: profile[k] for k in fields if profile[k]}
    out["lang"] = lang
    if social:
        theme = req.get("theme", "journal")
        if theme not in ("journal", "lake", "sun", "ink"):
            raise ValueError("请选择卡片样式。")
        out["theme"] = theme
    groups = req.get("groups", {})
    if not isinstance(groups, dict) or set(groups) - ({"skills"} if social else set(GROUPS)):
        raise ValueError("交友卡不包含工作或教育经历。")
    extra = _checked(req.get("skillFields", []), () if social else ("level", "years", "proof"))
    # No other part of the profile is passed to the formatter. In particular a
    # social card cannot include the proof text even for a selected skill.
    skills = _rows(groups.get("skills", []), profile["skills"])
    out["skills"] = [{k: row[k] for k in ("name", *extra) if row[k]} for row in skills]
    if social:
        if not out.get("nickname"):
            raise ValueError("请填写并选中昵称。可以使用网名。")
        if not (skills or any(out.get(k) for k in ("tagline", "bio", "interests", "looking"))):
            raise ValueError("再选一项兴趣、介绍或技能，让别人知道怎么和你开场。")
    else:
        for key in GROUPS[1:]:
            out[key] = _rows(groups.get(key, []), profile[key])
        if not out.get("name"):
            raise ValueError("请先填写并选中简历姓名。")
        if not (any(out.get(k) for k in GROUPS) or out.get("summary") or out.get("extras")):
            raise ValueError("请选中至少一段简介、技能或经历。")
    return out


def _plain(data, social):
    from resume_render import _LABELS
    labels = _LABELS[data["lang"]]
    def join(*keys):
        return "  ·  ".join(data.get(k, "") for k in keys if data.get(k))
    def line(title, value):
        return title + ("　" if data["lang"].startswith("zh") else "  ") + value if value else ""
    if social:
        return "\n".join(filter(None, [
            join("nickname", "city"), data.get("tagline"), data.get("bio"),
            line(labels["interests"], data.get("interests")),
            line(labels["skills"], " · ".join(r["name"] for r in data["skills"])),
            line(labels["looking"], data.get("looking")),
            line(labels["contact"], data.get("contact"))]))
    rows = _render_resume(data)["lines"]
    lines = []
    for row in rows:
        kind = row["style"]
        if kind == "Heading1":
            lines.append("")
        prefix = "• " if kind == "Bullet" else ""
        lines.append(prefix + " · ".join(filter(None, (row["text"], row["meta"], row["date"]))))
    return "\n".join(lines)


def _render_resume(data):
    import resume_render
    lang, rows = resume_render._layout(data)
    return {"lang":lang, "lines":[r._asdict() for r in rows]}


def _png(value):
    """Accept only a bounded, single canvas image. Drop comments and time chunks, retain color profiles."""
    message = "图片生成失败，请减少卡片内容后重试。"
    if not isinstance(value, str) or len(value) > 32 * 1024 * 1024:
        raise ValueError(message)
    try:
        raw = base64.b64decode(value, validate=True)
    except ValueError:
        raise ValueError(message)
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError(message)
    pos, result, pixels = 8, bytearray(raw[:8]), bytearray()
    while pos + 12 <= len(raw):
        size, tag = struct.unpack_from(">I4s", raw, pos)
        end = pos + 12 + size
        if end > len(raw) or binascii.crc32(raw[pos+4:end-4]) != struct.unpack_from(">I", raw, end-4)[0]:
            raise ValueError(message)
        if pos == 8:
            if tag != b"IHDR" or size != 13:
                raise ValueError(message)
            w, h, depth, color, method, filtering, interlace = struct.unpack_from(">IIBBBBB", raw, pos+8)
            if (w != 1080 or not 1 <= h <= 3600 or depth != 8 or color not in (2, 6)
                    or method or filtering or interlace):
                raise ValueError(message)
            expected = h * (1 + w * (3 if color == 2 else 4))
        elif tag == b"IHDR":
            raise ValueError(message)
        if tag in (b"IHDR", b"PLTE", b"tRNS", b"sRGB", b"gAMA", b"cHRM", b"iCCP"):
            if pixels:
                raise ValueError(message)
            result.extend(raw[pos:end])
        if tag == b"IDAT":
            pixels.extend(raw[pos+8:end-4])
        if tag == b"IEND":
            if size or not pixels or end != len(raw):
                raise ValueError(message)
            # Some local WebViews only support our uncompressed RGB fallback.
            # Repack its scanlines losslessly, limiting decompression to the canvas.
            decoder = zlib.decompressobj()
            try:
                rows = decoder.decompress(pixels, expected + 1)
            except zlib.error:
                raise ValueError(message) from None
            if len(rows) != expected or not decoder.eof or decoder.unused_data:
                raise ValueError(message)
            body = b"IDAT" + zlib.compress(rows)
            result.extend(struct.pack(">I", len(body) - 4) + body + struct.pack(">I", zlib.crc32(body)))
            result.extend(raw[pos:end])
            return base64.b64encode(result).decode("ascii")
        pos = end
    raise ValueError(message)


def dispatch(db, req):
    op = req["op"]
    if op == "profileSuggest":
        import profile_suggestions, studio_data
        return {"ideas": profile_suggestions.suggest(studio_data.list_items(db))}
    current = read(db)
    if op == "profileRead":
        return current
    if current["revision"] != req.get("revision"):
        raise ValueError("资料已在别处修改，请刷新后重新核对。")
    if op == "profileClear":
        if req.get("confirmed") is not True:
            raise ValueError("请确认清空信息卡。")
        if current["revision"]:
            db.execute("DELETE FROM personal_card WHERE id=1")
        return read(db)
    if op == "profilePut":
        profile = normalize(req.get("profile"))
        revision = secrets.token_hex(16)
        db.execute("CREATE TABLE IF NOT EXISTS personal_card(id INTEGER PRIMARY KEY CHECK(id=1), revision TEXT, body TEXT)")
        db.execute("INSERT OR REPLACE INTO personal_card VALUES (1,?,?)",
                   (revision, json.dumps(profile, ensure_ascii=False)))
        return {"revision": revision, "profile": profile}
    if op not in ("profileScan", "profileExport"):
        raise ValueError("无法识别这项操作。")
    out = _edition(current["profile"], req)
    plain = _plain(out, req["mode"] == "social")
    stamp = hashlib.sha256(json.dumps([req["mode"], current["revision"], out], sort_keys=True,
                                      ensure_ascii=False).encode()).hexdigest()
    if op == "profileScan":
        import family_book
        from language import get_language
        scan = family_book.scan([{"id": 1, "text": plain}], lang=get_language(db))
        return {"stamp": stamp, "preview": out, "plain": plain,
                "lines": _render_resume(out)["lines"] if req["mode"] == "resume" else [],
                "warnings": sorted({x["kind"] for x in scan["issues"]})}
    if req.get("stamp") != stamp or req.get("confirmed") is not True:
        raise ValueError("请重新预览并确认对外内容。")
    fmt = req.get("format")
    if fmt == "copy":
        body = plain
    elif req["mode"] == "social" and fmt == "png":
        body = _png(req.get("image"))
    elif req["mode"] == "resume" and fmt in ("html", "docx", "pdf"):
        if fmt == "pdf":
            body = _render_resume(out)
        else:
            import resume_render
            body = (resume_render.html(out) if fmt == "html" else
                    base64.b64encode(resume_render.docx(out)).decode("ascii"))
    else:
        raise ValueError("请选择适合这份资料的文件格式。")
    return {"format": fmt, "data": body}
