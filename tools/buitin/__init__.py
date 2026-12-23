from tools.buitin.edit_file import EditTool
from tools.buitin.read_file import ReadFileTool
from tools.buitin.shell import ShellTool
from tools.buitin.write_file import WriteFileTool

__all__ = ["ReadFileTool", "WriteFileTool", "EditTool", "ShellTool"]


def get_all_builtin_tools() -> list[type]:
    return [ReadFileTool, WriteFileTool, EditTool, ShellTool]
