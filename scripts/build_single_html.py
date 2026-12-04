"""把 Vite 单文件构建产物内联成一个可双击打开的 HTML。"""
import base64
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist-single"
PUBLIC = ROOT / "public"
OUT = ROOT / "prototype" / "设备技能AI挑战赛系统交互原型.html"
MIME = {".png": "image/png", ".svg": "image/svg+xml", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}


def data_uri(path: Path) -> str:
    mime = MIME.get(path.suffix.lower(), "application/octet-stream")
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def main():
    html = (DIST / "index.html").read_text()
    for m in re.finditer(r'<link[^>]+rel="stylesheet"[^>]+href="([^"]+)"[^>]*>', html):
        href = m.group(1)
        css = (DIST / href.lstrip("./")).read_text()
        html = html.replace(m.group(0), f"<style>\n{css}\n</style>")
    for m in re.finditer(r'<script[^>]+src="([^"]+)"[^>]*></script>', html):
        src = m.group(1)
        js = (DIST / src.lstrip("./")).read_text()
        js = js.replace("</script", "<\\/script")
        html = html.replace(m.group(0), f'<script type="module">\n{js}\n</script>')
    html = re.sub(r'<link[^>]+rel="modulepreload"[^>]*>', '', html)
    for path in sorted(PUBLIC.iterdir()):
        if not path.is_file() or path.suffix.lower() not in MIME:
            continue
        uri = data_uri(path)
        # 先替换带 ./ 和 / 的完整路径，避免先替换裸文件名后留下 ./data: 前缀
        for name in (f"./{path.name}", f"/{path.name}", path.name):
            html = html.replace(name, uri)
    # Vite 的 new URL("./logo...", import.meta.url) 辅助函数会留下 ".data:image" 前缀
    html = html.replace(".data:image", "data:image")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html)
    print("single html:", OUT, len(html), "bytes")
    for bad in ('src="./assets', 'href="./assets', 'src="/assets', 'href="/assets'):
        if bad in html:
            raise SystemExit(f"still has external asset: {bad}")
    print("contains screenshot data:", "current-" in html or "/screenshots/" in html)


if __name__ == "__main__":
    main()
