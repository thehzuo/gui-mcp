from __future__ import annotations

import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from web_gui_mcp.design_system.store import DesignSystemStore
from web_gui_mcp.mcp_resources import register_resources
from web_gui_mcp.mcp_tools import register_tools
from web_gui_mcp.store.filesystem import FilesystemArtifactStore

STORE_ROOT = Path(os.getenv("WEB_GUI_ARTIFACT_STORE", ".web-gui/artifacts"))
DESIGN_SYSTEM_ROOT = Path(os.getenv("WEB_GUI_DESIGN_SYSTEMS", ".web-gui/design_systems"))
ARTIFACT_STORE = FilesystemArtifactStore(STORE_ROOT)
DESIGN_STORE = DesignSystemStore(DESIGN_SYSTEM_ROOT)


def create_server() -> FastMCP:
    mcp = FastMCP("web-gui-mcp")
    register_tools(mcp, ARTIFACT_STORE, DESIGN_STORE)
    register_resources(mcp, ARTIFACT_STORE, DESIGN_STORE)
    return mcp


def main() -> None:
    mcp = create_server()
    mcp.run()


if __name__ == "__main__":
    main()
