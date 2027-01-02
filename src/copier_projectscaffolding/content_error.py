"""Error for content that Maintainers and Customization Authors supply."""

from contextlib import contextmanager
lazy from collections.abc import Generator

from pydantic import ValidationError


# ----------------------------------------------------------------------
class ContentError(Exception):
    """A mistake in Shared Content or an Option."""


# ----------------------------------------------------------------------
@contextmanager
def NameInErrors(source: object) -> Generator[None]:
    """Convert any exception to an error that begins with its source."""

    try:
        yield
    except ValidationError as ex:
        msg = "\n".join(
            ": ".join([str(source), *filter(None, [".".join(map(str, error["loc"]))]), error["msg"]])
            for error in ex.errors()
        )
        raise ContentError(msg) from ex
    except Exception as ex:  # Templates and Option classes can raise any exception
        msg = f"{source}: {ex}"
        raise ContentError(msg) from ex
