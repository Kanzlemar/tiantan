"""Compile the atlas, studio links and reviewable issue drafts from the same questions.

Offline by design. Never execute film code, change a model or contact GitHub.
"""

from __future__ import annotations

import ast
import base64
import gzip
import json
import math
import re
import struct
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research"
ATLAS = ROOT / "docs/atlas"
STUDIO = ROOT / "docs/explore"
REPO = "https://github.com/kelaocai/tiantan"
WEB = "https://kelaocai.github.io/tiantan/"
STATUS = {
    "verified": ["已核实", "Verified"],
    "supported": ["有据复原", "Supported"],
    "conflict": ["存在异说", "Conflicting accounts"],
    "inferred": ["推定", "Inferred"],
    "open": ["待考", "Open question"],
}
STATIC = ("index.html", "research.css", "research.js", "section.js", "compare.js", "detail.js", "locator.js")


def check(ok, context):
    if not ok:
        raise ValueError(str(context))


def read(path):
    check(path.is_file() and not path.is_symlink(), path)

    def unique(pairs):
        obj = dict(pairs)
        check(len(obj) == len(pairs), f"Duplicate key in {path.name}")
        return obj

    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def plain(value):
    return isinstance(value, str) and value.strip() and not re.search(r"[\x00-\x1f<>]", value)


def pair(values):
    return isinstance(values, list) and len(values) == 2 and all(plain(v) for v in values)


def js(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )


def references(private):
    refs = read(RESEARCH / "references.json")
    sources = read(ROOT / "sources.json")
    result = {}
    for key, item in refs.items():
        check(re.fullmatch("[A-Z][A-Z0-9]*", key) and pair(item["label"]), key)
        if key in sources:
            check(set(item) == {"label"}, f"Use sources.json for {key}")
            target = sources[key]["url"]
        else:
            check(set(item) == {"label", "target"}, key)
            target = item["target"]
        if not target.startswith("https://"):
            m = re.fullmatch(r"((?:src|gujian|tools)/[\w/]+\.py)(?:#L(\d+)-L(\d+))?", target)
            check(m, target)
            path = ROOT / m[1]
            check(path.is_file() and not path.is_symlink(), path)
            if m[2]:
                check(0 < int(m[2]) <= int(m[3]) <= len(path.read_bytes().splitlines()), target)
            target = REPO + "/blob/main/" + target
        url = urlsplit(target)
        check(url.hostname and url.username is None and not private.search(target), key)
        check(not re.search(r"[\s<>\\]", target), key)
        result[key] = {"label": item["label"], "url": target}
    return result


def model_tables():
    """Read literals without importing the renderer or requiring a local build."""

    def constants(name):
        tree = ast.parse((ROOT / "src" / name).read_bytes())
        return {
            node.targets[0].id: node.value
            for node in tree.body
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
        }

    hall = constants("tiantan.py")
    altar = ast.literal_eval(constants("stone.py")["QIGU"])
    mound = constants("measures.py")["QING"]

    # Keep the section drawing tied to the same radius expressions as the model.
    def radius(node):
        check(
            isinstance(node, ast.BinOp)
            and isinstance(node.op, ast.Div)
            and ast.literal_eval(node.right) == 2,
            "Review the QING diameter expressions",
        )
        return ast.literal_eval(node.left) / 2

    tiers = [ast.literal_eval(row.elts[1]) for row in mound.elts]
    roofs = ast.literal_eval(hall["ROOFS"])
    check(math.isclose(sum(h for _, h in altar), ast.literal_eval(hall["CZ"])), "CZ vs QIGU")
    profile = {
        "altar": [r for r, _ in altar],
        "roofs": [row[:5] for row in roofs],
        "mound": [radius(row.elts[0]) for row in mound.elts],
    }
    return profile, {
        "QN-001": {"tiers": [h for _, h in altar], "floor": ast.literal_eval(hall["H"])},
        "QN-002": {"tiers": tiers},
        "QN-003": {"radii": [row[0] for row in roofs]},
    }


def hall_parts():
    """Resolve IDs against the shipped model, without the Blender toolchain."""
    script = (STUDIO / "models/hall.js").read_text(encoding="ascii")
    prefix = 'GujianModels("hall","'
    check(script.startswith(prefix) and script.endswith('");\n'), "Unexpected Hall wrapper")
    glb = gzip.decompress(base64.b64decode(script[len(prefix) : -4], validate=True))
    magic, version, size, length, tag = struct.unpack_from("<4sIII4s", glb)
    check((magic, version, size, tag) == (b"glTF", 2, len(glb), b"JSON"), "Invalid Hall model")
    nodes = json.loads(glb[20 : 20 + length])["nodes"]
    return {
        part: (meta["group"], meta["kind"])
        for node in nodes
        if (meta := node.get("extras")) and "ids" in meta
        for part in meta["ids"]
    }


def validate_dimensions(key, values, expected):
    extra = {"QN-001": {"tip", "step"}, "QN-002": {"reported"}, "QN-003": set()}
    if key not in expected:
        check(values is None, key)
        return
    check(isinstance(values, dict) and values.get("unit") == "m", f"{key} unit")
    check(set(values) == set(expected[key]) | extra[key] | {"unit"}, f"{key} dimensions")
    for name, v in expected[key].items():
        check(values[name] == v, f"{key} model drift: {name}")
    for name in extra[key]:
        n = values[name]
        check(type(n) in (float, int) and math.isfinite(n) and n > 0, (key, name))
    if key == "QN-001":
        check(values["step"] == 0.174, "Recheck the three risers in qigu()")
        check(
            abs(sum(values["tiers"]) + 3 * values["step"] - values["floor"]) < 0.005, "Treads vs floor datum"
        )
        check(values["tip"] == 36.8, "Recheck the documented finial height")
    if key == "QN-002":
        check(values["reported"] == 5.71, "Recheck the quoted total")


def comparisons(questions, refs, readings):
    """Keep reported quantities apart from coordinates. Only the latter can be subtracted."""

    def mm(value):
        exact = Decimal(str(value)) * 1000
        check(
            exact.is_finite() and exact > 0 and int(exact) == exact,
            "Expected a whole millimetre",
        )
        return int(exact)

    result = {}
    check(set(readings) == {"QN-001", "QN-002"}, "Unexpected measurement topic")
    for key, rows in readings.items():
        q = questions[key]
        d = q["dimensions"]
        points = {"ground": 0}
        level = 0
        for name, height in zip(("lower", "middle", "upper"), d["tiers"], strict=True):
            level += mm(height)
            points[name] = level
        if key == "QN-001":
            points.update(
                floor=mm(d["floor"]), tread=level + 3 * mm(d["step"]), tip=mm(d["tip"])
            )
        cited = {k for claim in q["claims"] for k in claim["refs"]}
        seen = set()
        check(isinstance(rows, list) and rows, key)
        for row in rows:
            check(set(row) == {"span", "source", "metres", "scope", "type"}, key)
            span, src = row["span"], row["source"]
            check(isinstance(span, str) and span.count(".") == 1, key)
            start, end = span.split(".")
            check(
                start in points and end in points and points[start] < points[end], span
            )
            check(src in refs and src in cited and (span, src) not in seen, src)
            seen.add((span, src))
            check(
                pair(row["scope"])
                and row["type"] in ("published", "quotation", "approximate"),
                src,
            )
            value = row["metres"]
            check(
                isinstance(value, str)
                and re.fullmatch(r"[1-9]\d?(?:\.\d{1,3})?", value),
                src,
            )
            if src == "M":
                check(
                    row["type"] == "quotation" and mm(value) == mm(d["reported"]), src
                )
            if src == "PARK":
                check(row["type"] == "approximate", src)
        result[key] = {"levels": points, "readings": rows}

    # Importing the daylight scene pulls in rendering dependencies. Read only the radius literals.
    design = ast.parse((ROOT / "tools/daylight/hall/design.py").read_bytes())
    tables = {
        node.targets[0].id: ast.literal_eval(node.value)
        for node in design.body
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id in ("OLD", "ROOFS")
    }
    film = questions["QN-003"]["dimensions"]["radii"]
    check(
        [row[0] for row in tables["OLD"]] == film, "Check the lighting study baseline"
    )
    result["QN-003"] = {
        "radii": {
            tier: [mm(r), mm(study[0])]
            for tier, r, study in zip(
                ("lower", "middle", "upper"), film, tables["ROOFS"], strict=True
            )
        }
    }
    return result


def photo_details(questions, atlas, details, private):
    """Pin each example to one licensed atlas preview, in its own pixel grid."""
    allowed = {k for q in questions.values() for k in q["plates"][:2]}
    check(isinstance(details, dict) and not private.search(js(details)), "Unsafe plate details")
    for key, row in details.items():
        ctx = f"{key} photo detail"
        check(key in allowed and "image" in atlas[key], ctx)
        image = atlas[key]["image"]
        check(isinstance(row, dict) and set(row) == {"label", "box", "version"}, ctx)
        check(pair(row["label"]) and row["version"] == image["imagesHash"][:12], ctx)
        box = row["box"]
        check(isinstance(box, list) and len(box) == 4 and all(type(v) is int for v in box), ctx)
        x, y, w, h = box
        width, height = image["viewSize"]
        check(w >= 96 and w * 3 == h * 4 and 0 <= x <= width - w and 0 <= y <= height - h, ctx)
    return details


def validate(questions, atlas, motifs, refs, private, dims):
    def subset(keys, choices, ctx, required=False):
        check(isinstance(keys, list) and (keys or not required), ctx)
        check(all(plain(k) for k in keys) and len(set(keys)) == len(keys) and set(keys) <= choices, ctx)

    parts = hall_parts()
    all_groups, all_kinds = map(set, zip(*parts.values()))
    used, groups, kinds, issues = set(), set(), set(), set()
    images = {k for k, v in atlas.items() if "image" in v}
    shot_ids = {p.parent.name for p in (ROOT / "shots").glob("*/shot.json")}
    check(not set(refs).intersection(atlas), "Ambiguous source identifier")
    check(not private.search(js([questions, refs])), "Non-public research data")
    fields = set(read(RESEARCH / "schema.json")["required"])
    check(set(dims) <= questions.keys(), "Missing measurement question")
    for key, q in questions.items():
        check(re.fullmatch(r"QN-\d{3}", key) and key == q["id"], key)
        check(fields <= q.keys() <= fields | {"dimensions", "studio"}, key)
        check(q["$schema"] == "../schema.json" and q["status"] in STATUS, key)
        for name in ("title", "short", "period", "summary", "model"):
            check(pair(q[name]), f"{key} {name}")
        check(isinstance(q["needs"], list) and q["needs"] and all(pair(s) for s in q["needs"]), key)
        subset(q["plates"], set(atlas), key)
        subset(q["motifs"], set(motifs), key)
        if key not in dims or q["plates"]:
            check(len(q["plates"]) >= 2 and set(q["plates"][:2]) <= images, f"{key} preview rights")
        check(isinstance(q["claims"], list) and q["claims"], key)
        for claim in q["claims"]:
            check(set(claim) == {"heading", "status", "text", "refs"}, key)
            check(pair(claim["text"]) and pair(claim["heading"]) and claim["status"] in STATUS, key)
            subset(claim["refs"], refs.keys() | set(q["plates"]), f"{key} evidence", True)
        issue = q["issue"]
        if issue is not None:
            check(type(issue) is int and issue > 0 and issue not in issues, f"{key} discussion")
            issues.add(issue)
        check(isinstance(q["history"], list) and q["history"], key)
        previous = date.min
        for item in q["history"]:
            check(set(item) <= {"date", "note", "credit"} and pair(item["note"]), key)
            check("credit" not in item or plain(item["credit"]), key)
            current = date.fromisoformat(item["date"])
            check(current >= previous, f"{key} chronology")
            previous = current
        validate_dimensions(key, q.get("dimensions"), dims)
        if "studio" in q:
            s = q["studio"]
            check(set(s) == {"part", "groups", "kinds"} and s["part"] in parts, key)
            subset(s["groups"], all_groups - groups, f"{key} groups", True)
            subset(s["kinds"], all_kinds - kinds, f"{key} kinds")
            group, kind = parts[s["part"]]
            check(group in s["groups"] or kind in s["kinds"], f"{key} part")
            groups.update(s["groups"])
            kinds.update(s["kinds"])
        subset(q["shots"], shot_ids, key, True)
        used.update(q["shots"])
    return {name: read(ROOT / "shots" / name / "shot.json")["slot"] for name in sorted(used)}


def source_locators(questions, atlas, index, private):
    """Attach each reading to one existing claim. Keep URLs and evidence labels there."""
    check(isinstance(index, dict) and index.keys() <= questions.keys(), "Unknown locator topic")
    check(not private.search(js(index)), "Non-public locator data")
    result = {}
    fields = {"id", "refs", "label", "where", "finding", "ask"}
    for key, rows in index.items():
        check(isinstance(rows, list) and rows, key)
        seen = set()
        result[key] = []
        for row in rows:
            check(isinstance(row, dict) and fields <= row.keys() <= fields | {"columns", "pair", "limit"}, key)
            slug = row["id"]
            check(plain(slug) and re.fullmatch(r"[a-z][a-z0-9-]{0,39}", slug) and slug not in seen, key)
            seen.add(slug)
            for field in ("label", "where", "finding", "ask"):
                check(pair(row[field]), f"{key} {slug} {field}")
            if "limit" in row:
                check(pair(row["limit"]) and "columns" not in row, f"{key} {slug} limit")
            refs = row["refs"]
            check(isinstance(refs, list) and refs and all(map(plain, refs)) and len(set(refs)) == len(refs), slug)
            # Prefer the claim citing precisely this source set (e.g. WOOD alone).
            # Some readings, such as the two scans of one repair table, cite a subset.
            cited = [set(c["refs"]) for c in questions[key]["claims"]]
            matches = [i for i, keys in enumerate(cited) if set(refs) == keys]
            if not matches:
                matches = [i for i, keys in enumerate(cited) if set(refs) < keys]
            check(len(matches) == 1, f"{key} {slug} must identify one claim")
            if "columns" in row:
                # Only this published image uses our right-to-left nine-column key.
                cols = row["columns"]
                check("FIG18" in refs and "M05" in refs and isinstance(cols, list) and cols, slug)
                check(all(type(i) is int and 1 <= i <= 9 for i in cols), slug)
                check(cols == list(range(cols[0], cols[-1] + 1)), slug)
            if "pair" in row:
                ids = row["pair"]
                check(isinstance(ids, list) and len(ids) == 2 and ids[0] != ids[1], slug)
                for k in ids:
                    check(plain(k) and k in refs and k in questions[key]["plates"], slug)
                    image = atlas.get(k, {}).get("image")
                    check(image and image.get("licenseUrl") and image.get("author"), slug)
            result[key].append(dict(row, claim=matches[0]))
    return result


def draft(q, refs, atlas, slots, details=None, locators=()):
    """A bilingual, reviewable Markdown draft. Never make an issue on build."""

    def citation(k):
        if k in refs:
            label, url = refs[k]["label"], refs[k]["url"]
        else:
            label, url = atlas[k]["title"], atlas[k]["source"]
        return f"[{k} · {label[lang]}](<{url}>)"

    lines = [f"# {q['id']} · {q['title'][1]} · {q['title'][0]}"]
    if q["issue"]:
        lines.append(f"[Discussion / 讨论]({REPO}/issues/{q['issue']})")
        lines.extend(reader_links(q, details or {}, locators))
        lines.append("Please add sources in a comment below. / 欢迎在本议题下留言补充证据。")
    else:
        lines.append("**Draft · Discussion pending review / 议题草稿 · 审核后再公开讨论**")
    for lang in (1, 0):
        code = "en" if lang else "zh"
        shots = " · ".join(f"[{slots[s]:02d} {s}]({REPO}/tree/main/shots/{s})" for s in q["shots"])
        lines.extend(
            [
                f"## {q['period'][lang]} · {STATUS[q['status']][lang]}",
                q["summary"][lang],
                shots,
                "### Evidence" if lang else "### 证据",
            ]
        )
        for c in q["claims"]:
            lines.append(
                f"**{c['heading'][lang]}** ({STATUS[c['status']][lang]})\n\n"
                + c["text"][lang]
                + " "
                + " · ".join(citation(k) for k in c["refs"])
            )
        lines.extend(["### Model choice" if lang else "### 模型取舍", q["model"][lang]])
        if q["plates"]:
            pair = "+".join(q["plates"][:2])
            label = "Compare plates" if lang else "图版对照"
            lines.append(f"[{label} · {pair}]({WEB}?lang={code}#{pair})")
        if q["motifs"]:
            label = "Motifs" if lang else "纹样"
            lines.append(" · ".join(f"[{label} · {k}]({WEB}motifs/?lang={code}#{k})" for k in q["motifs"]))
        if "studio" in q:
            part = q["studio"]["part"]
            lines.append(f"[{part}]({WEB}explore/?lang={code}&model=hall&part={part}&focus=1)")
        lines += [
            "### What would help" if lang else "### 征集资料",
            "\n".join("- " + x[lang] for x in q["needs"]),
            (
                "Include an original source, page or drawing number, date, location and what it changes. "
                "For dimensions, give units and both endpoints. Credit is opt-in. Your GitHub account is visible. "
                "Cite restricted material without uploading it."
                if lang
                else "请附原始出处、页码或图号、年代、部位及它能改变的判断。尺寸请附单位和量取起止点。署名自愿，发帖账号公开。受限资料请只给出处。"
            ),
        ]
    return "\n\n".join(lines) + "\n"


def reader_links(q, details, locators=()):
    key = q["id"]

    def links(en, zh, query=""):
        base = WEB + "research/?lang="
        return f"[{en}]({base}en{query}#{key}) · [{zh}]({base}zh{query}#{key})"

    yield links("Read in English", "中文读图")
    pair = {"QN-001": "upper.floor", "QN-002": "ground.upper", "QN-003": "lower"}.get(key)
    if pair:
        yield links("Compare model values", "对读模型取值", "&compare=" + pair)
    elif q["plates"] and q["plates"][0] in details:
        plate = q["plates"][0]
        example = details[plate]
        region = ".".join([plate, example["version"], *map(str, example["box"])])
        zh, en = example["label"]
        yield links(f"Inspect {plate} · {en}", f"放大 {plate} · {zh}", "&region=" + region)
    if locators:
        zh, en = locators[0]["label"]
        yield links(f"Find the source · {en}", f"查原文 · {zh}", "&entry=" + locators[0]["id"])


def emit(path, text, check_only):
    check(not path.is_symlink(), path)
    if check_only:
        check(path.is_file() and path.read_text(encoding="utf-8") == text, f"Regenerate {path.name}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def build(catalogue, check_only, private):
    for name in STATIC:
        asset = ATLAS / "research" / name
        check(asset.is_file() and not asset.is_symlink() and asset.stat().st_size > 0, asset)
    atlas = {r["id"]: r for r in catalogue["items"]}
    motifs = {m["id"]: m["title"] for m in read(ATLAS / "motifs/notes.json")["items"]}
    questions = {path.stem: read(path) for path in sorted((RESEARCH / "questions").glob("*.json"))}
    refs = references(private)
    profile, dims = model_tables()
    slots = validate(questions, atlas, motifs, refs, private, dims)
    topics = [q for q in questions.values() if "studio" in q]
    studio = [
        {
            "id": q["id"],
            "label": q["short"],
            "status": STATUS[q["status"]],
            "groups": q["studio"]["groups"],
            "kinds": q["studio"]["kinds"],
        }
        for q in topics
    ]
    # Embed the small index so that exported single-file pavilions need no extra scripts.
    page = STUDIO / "index.html"
    src = page.read_text(encoding="utf-8")
    tag = '<script id="research-links" type="application/json">'
    html, count = re.subn(tag + r".*?</script>", lambda _: tag + js(studio) + "</script>", src)
    check(count == 1, "Missing studio research index")
    if html != src:
        emit(page, html, check_only)
    docs = RESEARCH / "issues"
    details = photo_details(questions, atlas, read(RESEARCH / "details.json"), private)
    locators = source_locators(questions, atlas, read(RESEARCH / "locators.json"), private)
    for key, q in questions.items():
        body = draft(q, refs, atlas, slots, details, locators.get(key))
        emit(docs / (key + ".md"), body, check_only)
    check({p.stem for p in docs.glob("QN-*.md")} == questions.keys(), "Stale discussion draft")
    selected = sorted({m for q in questions.values() for m in q["motifs"]})
    readings = read(RESEARCH / "readings.json")
    check(not private.search(js(readings)), "Non-public measurement data")
    records = {
        "questions": list(questions.values()),
        "status": STATUS,
        "refs": refs,
        "shots": slots,
        "profile": profile,
        "comparisons": comparisons(questions, refs, readings),
        "details": details,
        "locators": locators,
        "motifs": {k: motifs[k] for k in selected},
    }
    emit(ATLAS / "research/records.js", "window.OPEN_RESEARCH = " + js(records) + ";\n", check_only)
    return ["research/" + f for f in (*STATIC, "records.js")]
