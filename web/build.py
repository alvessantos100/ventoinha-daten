"""Gera uma janela local com fonte, estilo e JavaScript incorporados."""

import base64
from pathlib import Path
from subprocess import run

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "dist"
MODULES = HERE / "node_modules"


def build():
    OUT.mkdir(exist_ok=True)
    js = run(
        [
            MODULES / ".bin/esbuild",
            "src/app.tsx",
            "--bundle",
            "--minify",
            "--jsx=automatic",
            "--format=iife",
            "--target=safari16",
            '--define:process.env.NODE_ENV="production"',
            "--legal-comments=inline",
        ],
        cwd=HERE,
        check=True,
        stdout=-1,
    ).stdout.decode()
    font = MODULES / "@fontsource-variable/geist/files/geist-latin-wght-normal.woff2"
    style = (
        (HERE / "src/app.css")
        .read_text()
        .replace("FONTDATA", base64.b64encode(font.read_bytes()).decode())
    )
    html = (HERE / "template.html").read_text()
    html = html.replace("/*STYLES*/", style).replace(
        "/*BUNDLE*/", js.replace("</script", r"<\/script")
    )
    (OUT / "painel.html").write_text(html)
    notices = ["shadcn/ui\n" + (HERE / "shadcn.LICENSE").read_text()]
    for file in sorted(MODULES.glob("**/[Ll][Ii][Cc][Ee][Nn][Ss][Ee]*")):
        package = str(file.parent.relative_to(MODULES))
        if file.is_file() and not package.startswith(
            ("@types/", "typescript", "esbuild", "@esbuild/", "csstype")
        ):
            notices.append(package + "\n" + file.read_text())
    (OUT / "LICENCAS.txt").write_text("\n\n".join(notices))


if __name__ == "__main__":
    build()
