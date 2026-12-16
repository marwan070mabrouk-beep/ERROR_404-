"""Second build step for the paper: sets function names and words inside
equations upright (IEEE style), e.g. log, ln, tanh, min, MSE.

Usage: python finish_docx.py paper.docx
"""
import re
import shutil
import sys
import zipfile

UPRIGHT = {"log", "ln", "tanh", "mod 2", "min", "subject to", "MSE", "PSNR", "dB,    MSE", "E"}


def finish(path):
    tmp = path + ".tmp"
    with zipfile.ZipFile(path) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            data = src.read(item.filename)
            if item.filename == "word/document.xml":
                xml = data.decode("utf-8")

                def fix(m):
                    if m.group(2).strip() in UPRIGHT:
                        return f'<m:r><m:rPr><m:sty m:val="p"/></m:rPr>{m.group(1)}{m.group(2)}</m:t></m:r>'
                    return m.group(0)

                xml, n = re.subn(r'<m:r>(<m:t(?: xml:space="preserve")?>)([^<]*)</m:t></m:r>', fix, xml)
                data = xml.encode("utf-8")
            dst.writestr(item, data)
    shutil.move(tmp, path)


if __name__ == "__main__":
    finish(sys.argv[1])
    print("upright math set in", sys.argv[1])
