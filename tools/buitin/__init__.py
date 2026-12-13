from tools.buitin.read_file import ReadFileTool
from tools.buitin.write_file import WriteFileTool

__all__ = ["ReadFileTool"]


def get_all_builtin_tools() -> list[type]:
    return [ReadFileTool, WriteFileTool]
