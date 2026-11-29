import json
import re

from eukrainersalis.utils.file_utils import definition_file_path


def parse_clausewitz_to_dict(text):
    # Remove comments and tokenize
    text = re.sub(r'#.*', '', text)
    tokens = re.findall(r'\{|\}|=|"[^"]*"|[^\s\{\}=]+', text)

    def cast_value(val):
        val = val.strip('"')
        if val == 'yes':
            return True
        if val == 'no':
            return False
        return val

    def parse_block(index):
        pairs = []
        standalone = []

        while index < len(tokens):
            token = tokens[index]

            if token == '}':
                return finalize(pairs, standalone), index + 1

            # Key-value pair
            if index + 1 < len(tokens) and tokens[index + 1] == '=':
                key = token.strip('"')
                val_token = tokens[index + 2]

                if val_token == '{':
                    val, index = parse_block(index + 3)
                else:
                    val = cast_value(val_token)
                    index += 3
                pairs.append((key, val))
            else:
                # Standalone list item
                standalone.append(cast_value(token))
                index += 1

        return finalize(pairs, standalone), index

    def finalize(pairs, standalone):
        # Pure list block (e.g., sodra_osterbotten_province)
        if not pairs:
            return standalone

        # Build dictionary for key-value pairs
        result = {}
        for k, v in pairs:
            if k in result:
                if not isinstance(result[k], list):
                    result[k] = [result[k]]
                result[k].append(v)
            else:
                result[k] = v

        # If the block also had standalone items, store them under "_values"
        if standalone:
            result['_values'] = standalone

        return result

    parsed, _ = parse_block(0)
    return parsed


def parse_definition():
    definitions_txt = definition_file_path.read_text(encoding="utf-8-sig")
    definitions = parse_clausewitz_to_dict(definitions_txt)
    print(f"Loaded {len(definitions)} definitions")


