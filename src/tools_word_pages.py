# -*- coding: utf-8 -*-
"""用本机 Word 打开 docx：统计页数并导出 PDF（需要 Word 可用）。

用法：python src/tools_word_pages.py <docx> [pdf]
"""
import os
import sys


def main():
    doc = os.path.abspath(sys.argv[1])
    pdf = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
    import win32com.client as win32  # noqa

    app = win32.DispatchEx("Word.Application")
    app.Visible = False
    app.DisplayAlerts = 0
    try:
        d = app.Documents.Open(doc, False, True)
        d.Repaginate()
        print("PAGES=%d" % d.ComputeStatistics(2))
        print("CHARS=%d" % d.ComputeStatistics(3))
        if pdf:
            d.ExportAsFixedFormat(pdf, 17, False, 0, 0, 0, 0, 0, True, True, 0,
                                  True, True, False)
            print("PDF=" + pdf)
        d.Close(False)
    finally:
        app.Quit()


if __name__ == "__main__":
    main()
