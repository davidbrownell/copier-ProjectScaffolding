"""YAML files that are part of Shared Content or an Option."""

from typing import override
lazy from pathlib import Path

import yaml

from pydantic import TypeAdapter, ValidationError
from yaml.composer import ComposerError
from yaml.constructor import ConstructorError

from copier_projectscaffolding.content_error import ContentError


# ----------------------------------------------------------------------
def LoadYaml[T](path: Path, schema: TypeAdapter[T]) -> T:
    """Load a file and check it against a schema."""

    try:
        return schema.validate_python(_Loader(path.read_bytes()).get_single_data())
    except ValidationError as ex:
        msg = "\n".join(
            ": ".join([str(path), *filter(None, [".".join(map(str, error["loc"]))]), error["msg"]])
            for error in ex.errors()
        )
        raise ContentError(msg) from ex
    except RecursionError as ex:
        msg = f"{path}: values are nested too deeply"
        raise ContentError(msg) from ex
    except (OSError, ValueError, yaml.YAMLError) as ex:
        # PyYAML raises ValueError for an escape that is not a character, such as `"\U00110000"`.
        msg = f"{path}: {ex}"
        raise ContentError(msg) from ex


# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
class _Loader(yaml.SafeLoader):
    """Safe loader that rejects repeated keys, and reports the location of a value it cannot construct."""

    # ----------------------------------------------------------------------
    @override
    def compose_mapping_node(self, anchor: str | None) -> yaml.MappingNode:
        # PyYAML keeps only the last value of a repeated key, which would silently discard the others.
        node = super().compose_mapping_node(anchor)
        keys = []

        for key, _ in node.value:
            if (key.tag, key.value) in keys:
                raise ComposerError(None, None, f"repeated key: {key.value}", key.start_mark)

            keys.append((key.tag, key.value))

        return node

    # ----------------------------------------------------------------------
    @override
    def construct_object(self, node: yaml.Node, deep: bool = False) -> object:
        # PyYAML lets built-in exceptions escape for values such as the date `2026-13-01`.
        try:
            return super().construct_object(node, deep)
        except (ArithmeticError, AttributeError, LookupError, ValueError) as ex:
            raise ConstructorError(None, None, f"invalid value: {ex}", node.start_mark) from ex
