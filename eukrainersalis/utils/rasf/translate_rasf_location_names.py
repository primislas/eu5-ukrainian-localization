import asyncio
import os
from pathlib import Path
from typing import Tuple

from eukrainersalis.utils.file_utils import rasf_project_dir
from eukrainersalis.utils.locations.location_utils import LocationMgr
from eukrainersalis.utils.log_utils import logger
from eukrainersalis.utils.refinement_utils import get_skill_file
from eukrainersalis.utils.translation_utils import LocFile, EN_LANG, UA_LANG, Language
from eukrainersalis.utils.translators.translator_utils import translate_to_file


def get_rasf_location_files(lang: Language) -> list[LocFile]:
    loc_names_dir = rasf_project_dir / "main_menu" / "localization" / "english" / "location_names"
    en_location_name_files = []
    for root, dirs, files in os.walk(loc_names_dir):
        for location_file in files:
            if lang.file_suffix in location_file:
                loc_file_path = os.path.join(root, location_file)
                loc_file = LocFile(loc_file_path, language=EN_LANG)
                en_location_name_files.append(loc_file)
    return en_location_name_files


def translate_rasf_location_names():
    en_location_files = get_rasf_location_files(EN_LANG)
    for en_loc_file in en_location_files:
        en_loc_file.load()
        ua_file_path = str(en_loc_file.file_path).replace(EN_LANG.file_suffix, UA_LANG.file_suffix)
        ua_loc_file = LocFile(Path(ua_file_path), language=EN_LANG).load()

    return


async def regenerate_grammatical_cases():
    case_suffixes = LocationMgr().generated_suffixes
    ua_location_files = get_rasf_location_files(UA_LANG)
    for loc_file in ua_location_files:
        loc_file.load()
        ua_loc = loc_file.get_localization()
        rebuilt_localization = {}
        location_keys: list[Tuple[str, str]] = []
        for k, v in ua_loc.items():
            if k.endswith(".genitive"):
                rebuilt_localization[k] = v
                continue

            if any(k.endswith(suffix) for suffix in case_suffixes):
                continue

            # Assuming it's a nominative case
            rebuilt_localization[k] = v
            generated = True
            for suffix in case_suffixes:
                case_loc_key = k + suffix
                existing = ua_loc.get(case_loc_key)
                generated = generated and existing
                rebuilt_localization[case_loc_key] = generated or v

            if not generated:
                location_keys.append((k, v))

        fname = os.path.basename(str(loc_file.file_path))
        if not location_keys:
            logger.info(f"File '{fname}' already has all the cases generated, skipping")
            continue

        loc_file.set_localization(rebuilt_localization)
        loc_file.save()

        case_instructions = get_skill_file("generate_adjective_and_cases").read_text()
        await translate_to_file(loc_file, location_keys, system_instructions=case_instructions, batch_size=50)

        logger.info(f"Generated cases for {len(location_keys)} locations in {fname}")


if __name__ == "__main__":
    asyncio.run(regenerate_grammatical_cases())
