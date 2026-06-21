from app.utils.errors import PolicyViolation


def forbidden_action(*_: object, **__: object) -> None:
    """Explicit sink for capabilities that are intentionally unavailable."""
    raise PolicyViolation("This capability is forbidden by MehmetOS security policy")

