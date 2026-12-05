import asyncio
from typing import Tuple

from eukrainersalis.utils.log_utils import logger
from eukrainersalis.utils.provinces.province_utils import get_en_province_names_file, get_ua_province_names_asset_file
from eukrainersalis.utils.refinement_utils import get_skill_file
from eukrainersalis.utils.translators.translator_utils import translate_to_file


def get_full_en_province_names_for_translation() -> list[Tuple[str, str]]:
    en_prov_names_loc_file = get_en_province_names_file().load()
    en_vals_to_translate = [(k, v) for k, v in en_prov_names_loc_file.get_localization().items() if
                            not k.endswith("_ADJ")]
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
