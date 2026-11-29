import asyncio
import os
import re
from pathlib import Path

import aiofiles
import yaml


class DoubleQuotedDumper(yaml.SafeDumper):
    def __init__(self, *args, **kwargs):
        indent = kwargs.get('indent')
        super().__init__(*args, **kwargs)
        if indent is not None and indent >= 1:
            self.best_indent = indent

    def represent_mapping(self, tag, mapping, flow_style=None):
        value = []
        node = yaml.nodes.MappingNode(tag, value, flow_style=flow_style)
        if self.alias_key is not None:
            self.represented_objects[self.alias_key] = node
        best_style = True
        if hasattr(mapping, 'items'):
            mapping = list(mapping.items())
            if self.sort_keys:
                mapping.sort(key=lambda x: x[0])
        for item_key, item_value in mapping:
            node_key = self.represent_data(item_key)
            # Remove forcing style on keys
            if isinstance(node_key, yaml.nodes.ScalarNode) and node_key.tag == 'tag:yaml.org,2002:str':
                node_key.style = None
            node_value = self.represent_data(item_value)
            if not (isinstance(node_key, yaml.nodes.ScalarNode) and node_key.style is None):
                best_style = False
            if not (isinstance(node_value, yaml.nodes.ScalarNode) and node_value.style is None):
                best_style = False
            value.append((node_key, node_value))
        if flow_style is None:
            if self.default_flow_style is not None:
                node.flow_style = self.default_flow_style
            else:
                node.flow_style = best_style
        return node


def quoted_str_representer(dumper, data):
    return dumper.represent_scalar('tag:yaml.org,2002:str', data, style='"')


DoubleQuotedDumper.add_representer(str, quoted_str_representer)


# Remove boolean implicit resolvers from DoubleQuotedDumper too
DoubleQuotedDumper.yaml_implicit_resolvers = {
    k: [r for r in v if r[0] != 'tag:yaml.org,2002:bool']
    for k, v in DoubleQuotedDumper.yaml_implicit_resolvers.items()
}


class NoBoolSafeLoader(yaml.SafeLoader):
    pass


# Remove implicit resolvers for booleans
NoBoolSafeLoader.yaml_implicit_resolvers = {
    k: [r for r in v if r[0] != 'tag:yaml.org,2002:bool']
    for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def localization_from_yaml(data: str) -> dict:
    return yaml.load(data, Loader=NoBoolSafeLoader)


def load_eu5_yaml(file_path: str | Path) -> dict:
    with open(file_path, "r") as file_handle:
        content_string = file_handle.read()
        return localization_from_yaml(content_string)


async def load_eu5_yaml_async(file_path: str) -> dict:
    async with aiofiles.open(file_path, "r") as file_handle:
        content_str = await file_handle.read()
        return localization_from_yaml(content_str)


def localization_to_yaml(data: dict, indent: int = 1) -> str:
    return yaml.dump(
        data,
        Dumper=DoubleQuotedDumper,
        allow_unicode=True,
        sort_keys=False,
        width=float('inf'),
        indent=indent,
    )


def write_eu5_localization_yaml(data: dict, output_file_path: str | Path, indent: int = 1) -> int:
    dumped = localization_to_yaml(data, indent)
    output_dir = Path(output_file_path).parent
    if not os.path.exists(output_dir):
        output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_file_path, "w", encoding="utf-8-sig") as output_file_handle:
        return output_file_handle.write(dumped.strip())


async def write_eu5_localization_yaml_async(data: dict, output_file_path: str, indent: int = 1) -> int:
    dumped = localization_to_yaml(data, indent)
    await asyncio.to_thread(os.makedirs, os.path.dirname(output_file_path), exist_ok=True)
    async with aiofiles.open(output_file_path, "w", encoding="utf-8-sig") as output_file_handle:
        return await output_file_handle.write(dumped.strip())


def fix_concept_declarations(text: str) -> str:
    """
    Detect invalid concept placement and dangling declarations, and move Concept(' back to its location.

    Example input:
    `Дипломатичний статус [Concept('COUNTRY.GetName] НЕ дозволяє створення [alliance', 'CONCEPT_PLACEHOLDER')|e] з [TARGET_COUNTRY.GetName]`
    Example output:
    `Дипломатичний статус [COUNTRY.GetName] НЕ дозволяє створення [Concept('alliance', 'CONCEPT_PLACEHOLDER')|e] з [TARGET_COUNTRY.GetName]`
    """

    # 1. Match [Concept('ANY_TEXT] and group ANY_TEXT
    # 2. Match anything in between (non-greedy, but not crossing another [Concept(')
    # 3. Match [lowercasetext', 'CONCEPT_PLACEHOLDER')|e]
    pattern = r"\[Concept\('([^'\]]+)\]((?:(?!\[Concept\(').)*?)\[([a-z_]+)', 'CONCEPT_PLACEHOLDER'\)\|e\]"

    def replacement(match):
        inner_text = match.group(1)
        between = match.group(2)
        dangling_text = match.group(3)
        return f"[{inner_text}]{between}[Concept('{dangling_text}', 'CONCEPT_PLACEHOLDER')|e]"

    return re.sub(pattern, replacement, text, flags=re.DOTALL)
