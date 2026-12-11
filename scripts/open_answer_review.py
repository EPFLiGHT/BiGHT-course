#!/usr/bin/env python3
"""Grade open questions on screen from AMC scans, with AI-suggested grades.

Workflow, after a first ``amc_grade_scan.py`` pass has registered the scans:

1. ``extract``: save the full scan page of one open question for every copy
   as an anonymous image (random token, AMC header blanked) plus a private
   manifest mapping tokens to copies. Only the images go to the assessors.
2. Assessors write ``assessments/<question>/<token>.json`` with keys
   ``transcription``, ``assessment``, ``recommended`` (0/1/2), ``borderline``.
3. ``serve``: local page showing each scan with its assessment; the grader
   enters the final grade, saved at once to ``grades.csv``.
4. ``apply``: write the grades as AMC tick overrides and draw a cross in the
   chosen box on a copy of the scan PDF, then re-run the grading pass on it.
5. ``stamp-comments``: after that final pass, print each grader comment in the
   margin of the student's feedback PDF (results/pdfs) and in the Moodle ZIP,
   and compress all feedback PDFs (page images re-encoded as JPEG).

Run: .venv/bin/python scripts/open_answer_review.py <command> --help
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import secrets
import sqlite3
import struct
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

GRADE_FIELDS = ["token", "copy", "question", "grade", "recommended", "comment"]
OVERRIDE_FIELDS = ["Copie", "Question", "Answer", "Ticked"]
PAGE_NUMBER_RE = re.compile(r"page-(\d+)")


def connect(project: Path) -> sqlite3.Connection:
    db = sqlite3.connect(project / "data/capture.sqlite")
    db.execute(f"ATTACH '{project / 'data/layout.sqlite'}' AS layout")
    return db


def question_number(db: sqlite3.Connection, name: str) -> int:
    row = db.execute(
        "SELECT question FROM layout.layout_question WHERE name = ?", (name,)
    ).fetchone()
    if row is None:
        raise SystemExit(f"Unknown AMC question id: {name}")
    return row[0]


def scan_image(project: Path, src: str) -> Path:
    return project / src.replace("%PROJET/", "")


def png_size(path: Path) -> tuple[int, int]:
    width, height = struct.unpack(">II", path.read_bytes()[16:24])
    return width, height


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


# --- extract ---------------------------------------------------------------


def extract(args: argparse.Namespace) -> None:
    from PIL import Image, ImageDraw

    db = connect(args.project)
    qid = question_number(db, args.question)
    items = args.review / "items"
    items.mkdir(parents=True, exist_ok=True)
    manifest_path = args.review / "manifest.csv"
    manifest = read_csv(manifest_path)
    known = {(r["copy"], r["question"]): r for r in manifest}

    pages = db.execute(
        "SELECT DISTINCT z.student, z.page, p.src FROM capture_zone z "
        "JOIN capture_page p ON p.student = z.student AND p.page = z.page "
        "AND p.copy = z.copy WHERE z.type = 4 AND z.id_a = ? ORDER BY z.student",
        (qid,),
    ).fetchall()
    for student, page, src in pages:
        key = (str(student), args.question)
        token = known[key]["token"] if key in known else secrets.token_hex(4)
        image = Image.open(scan_image(args.project, src)).convert("L")
        # Blank the AMC header (barcode and "+copy/page+" marks) above the top
        # corner marks, so the image alone does not reveal the copy number.
        top = db.execute(
            "SELECT MAX(y) FROM capture_position WHERE zoneid IN (SELECT zoneid "
            "FROM capture_zone WHERE student = ? AND page = ? AND type = 1) "
            "AND corner IN (1, 2)",
            (student, page),
        ).fetchone()[0]
        header = int((top or image.height * 0.11) + image.height * 0.012)
        draw = ImageDraw.Draw(image)
        draw.rectangle([0, 0, image.width, header], fill=255)
        # Also blank this question's 0/1/2 score boxes, so a tick already made
        # by a grader does not reveal a grade to the assessor.
        boxes = db.execute(
            "SELECT x, y FROM capture_position WHERE type = 2 AND zoneid IN "
            "(SELECT zoneid FROM capture_zone WHERE type = 4 AND student = ? "
            "AND page = ? AND id_a = ?)",
            (student, page, qid),
        ).fetchall()
        if boxes:
            xs, ys = [x for x, _ in boxes], [y for _, y in boxes]
            pad = image.width * 0.012
            draw.rectangle(
                [min(xs) - pad, min(ys) - pad, max(xs) + pad * 2.5, max(ys) + pad],
                fill=255,
            )
        image.save(items / f"{token}.png", optimize=True)
        if key not in known:
            known[key] = {
                "token": token,
                "copy": str(student),
                "page": str(page),
                "question": args.question,
            }
    write_csv(
        manifest_path, ["token", "copy", "page", "question"], list(known.values())
    )
    print(f"{len(pages)} pages of {args.question} in {items}")


# --- serve -----------------------------------------------------------------

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Open-answer review</title><style>
body{margin:0;font:15px system-ui,sans-serif;display:flex;height:100vh;color:#1d1d1f}
#scan{flex:1;overflow:auto;background:#eee;text-align:center}
#scan img{max-width:100%;background:#fff}
#side{width:430px;padding:14px 18px;overflow:auto;border-left:1px solid #ccc;background:#fafafa}
h2{margin:.2em 0;font-size:18px} .muted{color:#666;font-size:13px}
.box{background:#fff;border:1px solid #ddd;border-radius:6px;padding:8px 10px;margin:8px 0;white-space:pre-wrap}
.rec{font-size:22px;font-weight:700} .flag{color:#b54708;font-weight:600}
.grades button{font-size:22px;width:64px;height:48px;margin-right:6px;border-radius:6px;border:1px solid #999;background:#fff;cursor:pointer}
.grades button.on{background:#1f6feb;color:#fff;border-color:#1f6feb}
textarea{width:100%;height:60px} select{font-size:14px}
</style></head><body><div id="scan"><img id="img"></div><div id="side">
<div class="muted"><select id="filter"><option value="all">All</option>
<option value="todo">Not graded</option><option value="diff">Grade differs from suggestion</option>
<option value="border">Borderline</option></select> &nbsp;<span id="pos"></span></div>
<h2 id="title"></h2>
<div>Suggested: <span class="rec" id="rec"></span> <span class="flag" id="flag"></span></div>
<div class="muted">Assessment</div><div class="box" id="assess"></div>
<div class="muted">Transcription</div><div class="box" id="trans"></div>
<div class="muted">Your grade (keys 0/1/2, arrows to move)</div>
<div class="grades"><button data-g="0">0</button><button data-g="1">1</button><button data-g="2">2</button></div>
<div class="muted">Comment (optional, printed on the student's feedback PDF)</div><textarea id="comment"></textarea>
<div class="muted" id="saved"></div></div><script>
let items=[],view=[],i=0;
const $=id=>document.getElementById(id);
async function load(){items=await (await fetch('api/items'+location.search)).json();refilter();}
function refilter(){const f=$('filter').value;view=items.filter(t=>f=='all'||(f=='todo'&&t.grade==='')||
 (f=='diff'&&t.grade!==''&&String(t.grade)!==String(t.recommended))||(f=='border'&&t.borderline));i=0;show();}
function show(){const t=view[i];if(!t){$('title').textContent='Nothing to show';$('img').src='';return;}
 $('img').src='img/'+t.token+'.png';$('title').textContent=t.question+' \\u00b7 copy '+t.copy;
 $('pos').textContent=(i+1)+' / '+view.length+' \\u00b7 graded '+items.filter(x=>x.grade!=='').length+'/'+items.length;
 $('rec').textContent=t.recommended===''?'\\u2013':t.recommended;$('flag').textContent=t.borderline?'borderline':'';
 $('assess').textContent=t.assessment||'(no assessment)';$('trans').textContent=t.transcription||'';
 $('comment').value=t.comment||'';document.querySelectorAll('.grades button').forEach(b=>b.classList.toggle('on',String(t.grade)===b.dataset.g));
 $('saved').textContent='';}
async function grade(g){const t=view[i];if(!t)return;t.grade=g;t.comment=$('comment').value;
 const r=await fetch('api/grade',{method:'POST',body:JSON.stringify({token:t.token,grade:g,comment:t.comment})});
 $('saved').textContent=r.ok?'Saved':'Save failed';show();if(r.ok&&i<view.length-1)setTimeout(()=>{i++;show();},250);}
document.querySelectorAll('.grades button').forEach(b=>b.onclick=()=>grade(Number(b.dataset.g)));
$('filter').onchange=refilter;
document.onkeydown=e=>{if(e.target.id==='comment')return;if('012'.includes(e.key))grade(Number(e.key));
 if(e.key==='ArrowRight'&&i<view.length-1){i++;show();}if(e.key==='ArrowLeft'&&i>0){i--;show();}};
load();</script></body></html>"""


class Review:
    def __init__(self, review: Path, question: str | None) -> None:
        self.review = review
        self.question = question
        self.grades_path = review / "grades.csv"

    def items(self) -> list[dict]:
        grades = {r["token"]: r for r in read_csv(self.grades_path)}
        out = []
        for row in read_csv(self.review / "manifest.csv"):
            if self.question and row["question"] != self.question:
                continue
            path = (
                self.review / "assessments" / row["question"] / f"{row['token']}.json"
            )
            data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            graded = grades.get(row["token"], {})
            out.append(
                {
                    "token": row["token"],
                    "copy": row["copy"],
                    "question": row["question"],
                    "recommended": data.get("recommended", ""),
                    "borderline": bool(data.get("borderline")),
                    "assessment": data.get("assessment", ""),
                    "transcription": data.get("transcription", ""),
                    "grade": graded.get("grade", ""),
                    "comment": graded.get("comment", ""),
                }
            )
        return sorted(out, key=lambda t: (t["question"], int(t["copy"])))

    def save(self, token: str, grade: int, comment: str) -> None:
        item = next(t for t in self.items() if t["token"] == token)
        rows = [r for r in read_csv(self.grades_path) if r["token"] != token]
        rows.append(
            {
                "token": token,
                "copy": item["copy"],
                "question": item["question"],
                "grade": str(grade),
                "recommended": str(item["recommended"]),
                "comment": comment,
            }
        )
        write_csv(self.grades_path, GRADE_FIELDS, rows)


def serve(args: argparse.Namespace) -> None:
    review = Review(args.review, args.question)
    items_dir = (args.review / "items").resolve()

    class Handler(BaseHTTPRequestHandler):
        def send(self, code: int, body: bytes, kind: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802 (name required by http.server)
            path = urlparse(self.path).path
            if path == "/":
                self.send(200, PAGE.encode(), "text/html; charset=utf-8")
            elif path == "/api/items":
                self.send(200, json.dumps(review.items()).encode(), "application/json")
            elif path.startswith("/img/"):
                image = (items_dir / Path(path).name).resolve()
                if image.parent != items_dir or not image.exists():
                    self.send(404, b"not found", "text/plain")
                else:
                    self.send(200, image.read_bytes(), "image/png")
            else:
                self.send(404, b"not found", "text/plain")

        def do_POST(self) -> None:  # noqa: N802 (name required by http.server)
            if urlparse(self.path).path != "/api/grade":
                self.send(404, b"not found", "text/plain")
                return
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            grade = int(data["grade"])
            if grade not in (0, 1, 2):
                self.send(400, b"grade must be 0, 1 or 2", "text/plain")
                return
            review.save(str(data["token"]), grade, str(data.get("comment", "")))
            self.send(200, b"ok", "text/plain")

        def log_message(self, *_: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(
        f"Open http://127.0.0.1:{args.port}/  (Ctrl+C to stop); grades -> {review.grades_path}"
    )
    server.serve_forever()


# --- apply -----------------------------------------------------------------


def amc_image_flipped(page, amc_png: Path) -> bool:
    """True if AMC's image of this page is the displayed page turned 180°.

    Scanners sometimes store a page upside down without a rotation flag; AMC
    detects it and works on the image turned the right way up, so its box
    positions are then mirrored relative to the page as displayed.
    """
    import fitz
    from PIL import Image, ImageChops, ImageStat

    pix = page.get_pixmap(dpi=30, colorspace=fitz.csGRAY)
    shown = Image.frombytes("L", (pix.width, pix.height), pix.samples)
    amc = Image.open(amc_png).convert("L").resize(shown.size)

    def distance(image: Image.Image) -> float:
        return ImageStat.Stat(ImageChops.difference(shown, image)).mean[0]

    return distance(amc.rotate(180)) < distance(amc)


def apply(args: argparse.Namespace) -> None:
    import fitz

    db = connect(args.project)
    grades = read_csv(args.review / "grades.csv")
    overrides = read_csv(args.overrides)
    graded = {(g["copy"], g["question"]) for g in grades}
    overrides = [r for r in overrides if (r["Copie"], r["Question"]) not in graded]

    pdf = fitz.open(args.scan)
    crossed: dict[int, int] = {}  # page index -> dpi to flatten at
    for g in grades:
        copy, question, grade = g["copy"], g["question"], int(g["grade"])
        qid = question_number(db, question)
        # Open-question boxes are, in source order, 0 (A), 1 (B) and 2 (C).
        for box in range(3):
            overrides.append(
                {
                    "Copie": copy,
                    "Question": question,
                    "Answer": "ABC"[box],
                    "Ticked": "1" if box == grade else "0",
                }
            )
        zone = db.execute(
            "SELECT zoneid, page FROM capture_zone WHERE type = 4 AND student = ? "
            "AND id_a = ? AND id_b = ?",
            (int(copy), qid, grade + 1),
        ).fetchone()
        src = db.execute(
            "SELECT src FROM capture_page WHERE student = ? AND page = ?",
            (int(copy), zone[1]),
        ).fetchone()[0]
        corners = dict(
            (corner, (x, y))
            for corner, x, y in db.execute(
                "SELECT corner, x, y FROM capture_position WHERE zoneid = ? AND type = 2",
                (zone[0],),
            )
        )
        index = int(PAGE_NUMBER_RE.search(src).group(1)) - 1
        page = pdf[index]
        width, height = png_size(scan_image(args.project, src))
        sx, sy = page.rect.width / width, page.rect.height / height
        crossed[index] = round(width / page.rect.width * 72)  # scan resolution, dpi

        flipped = amc_image_flipped(page, scan_image(args.project, src))

        def point(corner: int, toward: int, inset: float = 0.15) -> fitz.Point:
            (x1, y1), (x2, y2) = corners[corner], corners[toward]
            x, y = x1 + (x2 - x1) * inset, y1 + (y2 - y1) * inset
            if flipped:  # AMC turned an upside-down scan the right way up
                x, y = width - x, height - y
            # Positions are now on the page as displayed; pages can be stored
            # rotated (e.g. /Rotate 180), so map back to the page's own
            # coordinates before drawing.
            return fitz.Point(x * sx, y * sy) * page.derotation_matrix

        # Corners run 1 top-left, 2 top-right, 3 bottom-right, 4 bottom-left.
        for a, b in ((1, 3), (2, 4)):
            page.draw_line(point(a, b), point(b, a), color=(0.05, 0.1, 0.45), width=1.6)

    # AMC reads the image embedded in each scanned page, not drawn vectors, so
    # crossed pages are flattened back into a single image at scan resolution.
    out = fitz.open()
    for index in range(pdf.page_count):
        if index in crossed:
            pix = pdf[index].get_pixmap(dpi=crossed[index], colorspace=fitz.csRGB)
            out.new_page(width=pdf[index].rect.width, height=pdf[index].rect.height)
            # Keep the scan in colour, stored as JPEG like the scanner's pages.
            out[-1].insert_image(
                out[-1].rect, stream=pix.tobytes("jpeg", jpg_quality=90)
            )
        else:
            out.insert_pdf(pdf, from_page=index, to_page=index)
    out.save(args.out_scan, garbage=3, deflate=True)
    args.overrides.parent.mkdir(parents=True, exist_ok=True)
    write_csv(args.overrides, OVERRIDE_FIELDS, overrides)
    print(f"{len(grades)} grades -> {args.overrides} and crosses -> {args.out_scan}")


# --- stamp-comments ----------------------------------------------------------


def stamp_comments(args: argparse.Namespace) -> None:
    import fitz

    db = connect(args.project)
    sciper = {r["Copie"]: r["SCIPER"] for r in read_csv(args.results / "sciper.csv")}
    pages = {
        (r["copy"], r["question"]): int(r["page"])
        for r in read_csv(args.review / "manifest.csv")
    }
    done_path = args.review / "stamped.json"
    done = set(json.loads(done_path.read_text())) if done_path.exists() else set()
    replaced: dict[str, bytes] = {}  # sha256 of the unstamped PDF -> stamped bytes

    # A student can have comments on several questions: stamp all of them on
    # their PDF at once.
    comments: dict[str, list[dict[str, str]]] = {}
    for g in read_csv(args.review / "grades.csv"):
        if g.get("comment", "").strip():
            comments.setdefault(g["copy"], []).append(g)

    # Every student's PDF is processed: comments are stamped where there are
    # any, and AMC's lossless page images are re-encoded as JPEG (about 4x
    # smaller, visually the same) so the Moodle ZIP stays a reasonable size.
    for copy in sciper:
        rows = comments.get(copy, [])
        pdf_path = args.results / "pdfs" / f"{sciper[copy]}.pdf"
        if not pdf_path.exists():
            continue
        original = pdf_path.read_bytes()
        digest = hashlib.sha256(original).hexdigest()
        if digest in done:  # already stamped by an earlier run
            continue
        doc = fitz.open(stream=original, filetype="pdf")
        for g in rows:
            page_number = pages[(copy, g["question"])]
            points = db.execute(
                "SELECT x, y FROM capture_position WHERE type = 2 AND zoneid IN (SELECT "
                "zoneid FROM capture_zone WHERE type = 4 AND student = ? AND page = ? "
                "AND id_a = ?)",
                (int(copy), page_number, question_number(db, g["question"])),
            ).fetchall()
            src = db.execute(
                "SELECT src FROM capture_page WHERE student = ? AND page = ?",
                (int(copy), page_number),
            ).fetchone()[0]
            width, _ = png_size(scan_image(args.project, src))
            page = doc[page_number - 1]
            scale = page.rect.width / width
            # Right margin, below AMC's own score label for this question and
            # clear of the answer frame.
            left = max(x for x, _ in points) * scale + 12
            top = max(y for _, y in points) * scale + 22
            box = fitz.Rect(left, top, page.rect.width - 6, page.rect.height - 20)
            text = f"Comment: {g['comment'].strip()}"
            for size in (8, 7, 6, 5):
                shape = page.new_shape()
                if (
                    shape.insert_textbox(box, text, fontsize=size, color=(0.8, 0, 0))
                    >= 0
                ):
                    shape.commit()
                    break
            else:
                raise SystemExit(f"Comment too long for the margin: copy {copy}")
        doc.rewrite_images(
            quality=85, lossy=True, lossless=True, bitonal=False, color=True, gray=True
        )
        stamped = doc.tobytes(garbage=3, deflate=True)
        pdf_path.write_bytes(stamped)
        replaced[digest] = stamped
        done.add(hashlib.sha256(stamped).hexdigest())

    # The Moodle ZIP holds the same PDFs under Moodle folder names: replace the
    # entries whose bytes match an unstamped PDF.
    zip_path = args.results / "moodle" / f"quiz{args.quiz_number}_feedback.zip"
    if replaced and zip_path.exists():
        with zipfile.ZipFile(zip_path) as source:
            entries = [(info, source.read(info)) for info in source.infolist()]
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as target:
            for info, data in entries:
                target.writestr(
                    info, replaced.get(hashlib.sha256(data).hexdigest(), data)
                )
    done_path.write_text(json.dumps(sorted(done)))
    stamped_comments = sum(
        len(rows)
        for copy, rows in comments.items()
        if hashlib.sha256(
            (args.results / "pdfs" / f"{sciper[copy]}.pdf").read_bytes()
        ).hexdigest()
        in done
    )
    print(
        f"{len(replaced)} PDFs processed now; {stamped_comments} comments in place "
        f"in {args.results / 'pdfs'} and {zip_path.name}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    common = {"--review": dict(type=Path, required=True, help="Review folder.")}

    p = sub.add_parser("extract", help="Save anonymous page images for one question.")
    p.add_argument("--project", type=Path, required=True, help="AMC project folder.")
    p.add_argument("--question", required=True, help="AMC id, e.g. open3.")
    p.add_argument("--review", **common["--review"])
    p.set_defaults(func=extract)

    p = sub.add_parser("serve", help="Grade in the browser.")
    p.add_argument("--review", **common["--review"])
    p.add_argument("--question", help="Only this AMC question id.")
    p.add_argument("--port", type=int, default=8765)
    p.set_defaults(func=serve)

    p = sub.add_parser("apply", help="Write tick overrides and a scan with crosses.")
    p.add_argument("--project", type=Path, required=True, help="AMC project folder.")
    p.add_argument("--review", **common["--review"])
    p.add_argument("--scan", type=Path, required=True, help="Original scan PDF.")
    p.add_argument(
        "--out-scan", type=Path, required=True, help="Scan PDF with crosses."
    )
    p.add_argument(
        "--overrides", type=Path, required=True, help="tick_overrides.csv to update."
    )
    p.set_defaults(func=apply)

    p = sub.add_parser(
        "stamp-comments",
        help="Print grader comments on the feedback PDFs and Moodle ZIP.",
    )
    p.add_argument(
        "--project", type=Path, required=True, help="AMC project of the final pass."
    )
    p.add_argument("--review", **common["--review"])
    p.add_argument("--results", type=Path, required=True, help="Quiz results folder.")
    p.add_argument("--quiz-number", required=True)
    p.set_defaults(func=stamp_comments)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
