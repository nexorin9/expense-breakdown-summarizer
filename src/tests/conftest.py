"""Pytest configuration for expense-breakdown-summarizer tests"""

import sys
from pathlib import Path


def pytest_configure(config):
    """Called before test collection starts - manipulate sys.path here"""
    # Remove all 'src' entries from sys.path except our project's src
    project_src = Path(__file__).parent.parent.parent / "src"

    new_path = []
    for p in sys.path:
        p_path = Path(p)
        # Skip other projects' src directories
        if p_path.name == "src" and str(p_path.parent) != str(project_src.parent):
            continue
        if p not in new_path:
            new_path.append(p)

    # Insert our project's src at the front
    project_src_str = str(project_src)
    if project_src_str not in new_path:
        new_path.insert(0, project_src_str)

    sys.path[:] = new_path

    # Clear any cached src module
    if "src" in sys.modules:
        sys.modules.pop("src")
