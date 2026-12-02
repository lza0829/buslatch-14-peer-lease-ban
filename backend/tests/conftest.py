import os
import pathlib
import tempfile

# 必须在 import app 之前钉死：测试库与运行库分目录，互不污染。
_临时 = tempfile.mkdtemp(prefix="buslatch-test-")
os.environ["数据目录"] = _临时
os.environ.setdefault(
    "预置目录",
    str(pathlib.Path(__file__).resolve().parent.parent.parent / "fixtures"),
)
