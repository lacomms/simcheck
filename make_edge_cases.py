from pathlib import Path

out = Path("edge_cases")
out.mkdir(exist_ok=True)

code = b"def add(a, b):\n    total = a + b\n    return total\n"

files = {
    "plain.py": code,
    "crlf.py": code.replace(b"\n", b"\r\n"),
    "bom.py": b"\xef\xbb\xbf" + code,
    "tabs.py": b"if True:\n\tx = 1\n        y = 2\n",
    "comment.py": b"# only a comment\n",
}
for name, data in files.items():
    (out / name).write_bytes(data)