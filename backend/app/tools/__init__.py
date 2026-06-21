"""Policy-controlled tools."""

from app.tools.registry import ToolRegistry, registry


def register_default_tools(tool_registry: ToolRegistry = registry) -> None:
    if tool_registry.public_metadata():
        return
    from app.tools import (
        application_tools,
        browser_tools,
        file_tools,
        media_tools,
        project_tools,
        screenshot_tools,
        system_tools,
        terminal_tools,
    )

    for module in (
        system_tools,
        file_tools,
        project_tools,
        terminal_tools,
        screenshot_tools,
        application_tools,
        media_tools,
        browser_tools,
    ):
        module.register(tool_registry)
