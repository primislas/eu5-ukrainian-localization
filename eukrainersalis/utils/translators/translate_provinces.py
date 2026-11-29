import asyncio
from typing import Tuple

from eukrainersalis.utils.file_utils import en_localization_dir, project_mod_dir
from eukrainersalis.utils.log_utils import logger
from eukrainersalis.utils.refinement_utils import get_skill_file
from eukrainersalis.utils.translation_utils import LocFile, Language
from eukrainersalis.utils.translators.translator_utils import translate_to_file


def get_en_province_names_file() -> LocFile:
    province_names_file_path = en_localization_dir / "province_names_l_english.yml"
    return LocFile(province_names_file_path, language=Language.ENGLISH)

def get_ua_province_names_asset_file() -> LocFile:
    ua_prov_names_file_path = project_mod_dir / "main_menu" / "localization" / "russian" / "assets" / "province_names_l_uk_ua_machine_translation.yml"
    return LocFile(ua_prov_names_file_path, language=Language.UK_UA_MACHINE_TRANSLATION)

def get_full_en_province_names_for_translation() -> list[Tuple[str, str]]:
    en_prov_names_loc_file = get_en_province_names_file().load()
    en_vals_to_translate = [(k, v) for k, v in en_prov_names_loc_file.get_localization().items() if not k.endswith("_ADJ")]
    return en_vals_to_translate

def get_province_names_translation_instructions() -> str:
    system_instructions = get_skill_file("province_names").read_text()
    return system_instructions

async def translate_provinces_from_en_to_ua():
    ua_prov_names_loc_file = get_ua_province_names_asset_file()
    await translate_to_file(
        loc_file=ua_prov_names_loc_file,
        untranslated_values=get_full_en_province_names_for_translation(),
        system_instructions=get_province_names_translation_instructions(),
        batch_size=50
    )
    logger.info(f"Translated {ua_prov_names_loc_file.size()} province names")
    logger.info(f"Province name translation: COMPLETE")

    pass


if __name__ == "__main__":
    asyncio.run(translate_provinces_from_en_to_ua())
