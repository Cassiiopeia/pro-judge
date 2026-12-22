"""채점 대상 파일 → <런>/target/*.txt 추출. PDF 백엔드·OCR 엔진은 가짜로 바꿔 끼워 OS와 무관하게 검사한다."""
import subprocess
import zipfile


import extract_target as et


class FakePdf:
    """쪽마다 정해 둔 글자를 돌려주는 PDF 백엔드. render는 빈 PNG를 쓴다."""
    name = "fake"

    def __init__(self, pages, can_render=True):
        self.pages = pages
        self.can_render = can_render

    def page_count(self, path):
        return len(self.pages)

    def page_text(self, path, n):
        return self.pages[n - 1]

    def render(self, path, n, out):
        if not self.can_render:
            return False
        out.write_bytes(b"png")
        return True


def fake_ocr(text_by_page):
    def run(images):
        return {img: text_by_page.get(img.stem.rsplit("-p", 1)[1].lstrip("0"), "") for img in images}
    run.name = "fake-ocr"
    return run


def _zip(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for name, body in files.items():
            z.writestr(name, body)


A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'


def test_same_stem_does_not_overwrite(tmp_path):
    run = tmp_path / "run"
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    (tmp_path / "a" / "slides.md").write_text("A", encoding="utf-8")
    (tmp_path / "b" / "slides.md").write_text("B", encoding="utf-8")
    et.main([str(run), str(tmp_path / "a" / "slides.md"), str(tmp_path / "b" / "slides.md")])
    assert sorted(p.name for p in (run / "target").iterdir()) == ["slides-2.txt", "slides.txt"]


class FakeRun:
    """subprocess.run 대역. pdfinfo·pdftotext 호출을 기록하고 정해 둔 출력을 돌려준다."""

    def __init__(self, pages, whole_ok=True):
        self.pages, self.whole_ok, self.calls = pages, whole_ok, []

    def __call__(self, cmd, **kw):
        self.calls.append(cmd)
        if cmd[0] == "pdfinfo":
            out, code = f"Pages:          {len(self.pages)}\n", 0
        elif "-f" in cmd:
            out, code = self.pages[int(cmd[cmd.index("-f") + 1]) - 1] + "\f", 0
        else:
            out = "".join(p + "\f" for p in self.pages) if self.whole_ok else "깨진 출력"
            code = 0 if self.whole_ok else 1
        return subprocess.CompletedProcess(cmd, code, stdout=out, stderr="")


class BrokenPage(FakePdf):
    """특정 쪽에서 백엔드가 예외를 던진다 (실측: 색 공간이 깨진 PDF 쪽에서 PyMuPDF SystemError)."""
    def page_text(self, path, n):
        if n == 2:
            raise SystemError("unknown colorspace")
        return super().page_text(path, n)

    def render(self, path, n, out):
        if n == 2:
            raise SystemError("unknown colorspace")
        return super().render(path, n, out)


def test_broken_page_does_not_stop_extraction(tmp_path):
    long = "본문이 충분히 길게 들어 있는 쪽이다 스무 글자를 넘긴다"
    pdf = BrokenPage([long, "", long])
    text, stats = et.extract_pdf(tmp_path / "d.pdf", None, pdf, None, tmp_path / "img")
    assert "--- d p2 [unreadable] ---" in text and "--- d p3 [text] ---" in text
