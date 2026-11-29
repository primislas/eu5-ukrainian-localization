import os.path
from typing import Tuple

from eukrainersalis.translators.gemini_translator import YAMLTranslatorEncoder, GeminiTranslator
from eukrainersalis.utils.log_utils import logger
from eukrainersalis.utils.translation_utils import LocFile, split_into_batches


async def translate_to_file(
        loc_file: LocFile,
        untranslated_values: list[Tuple[str, str]],
        system_instructions: str,
        batch_size: int = 100,
        encoder = YAMLTranslatorEncoder(),
) -> dict[str, str]:
    batches = split_into_batches(untranslated_values, batch_size)
    translator = GeminiTranslator(system_instruction_text=system_instructions)
    batch_idx = 0
    all_translations = {}
    for batch in batches:
        try:
            batch_idx += 1
            logger.info(f"Translating batch {batch_idx}/{len(batches)}...")
            text = encoder.encode(batch)
            translated_text = await translator.translate_batch_async(text)
            translated_values, errors = encoder.decode(translated_text)
            if errors:
                logger.warning(f"Batch {batch_idx}/{len(batches)} encountered {len(errors)} errors")
            for loc_key, value in translated_values.items():
                loc_file.set_loc_value(loc_key, value)
                all_translations[loc_key] = value
            loc_file.save()
            logger.info(f"Translated {batch_idx}/{len(batches)} batches, {len(all_translations)} loc keys")
        except Exception as e:
            logger.exception(f"Batch {batch_idx}/{len(batches)} failed: {e}")

    file_base_name = os.path.basename(str(loc_file.file_path)).split("_l_")[0]
    logger.info(f"Translated {len(all_translations)}/{len(untranslated_values)} values in {file_base_name}")

    return all_translations
