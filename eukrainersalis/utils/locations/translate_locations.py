import json
import os

from eukrainersalis.translators.gemini_translator import GeminiTranslator, YAMLTranslatorEncoder
from eukrainersalis.utils.locations.location_utils import LocationMgr, LOC_KEY_PATTERN
from eukrainersalis.utils.log_utils import logger
from eukrainersalis.utils.translation_utils import Language, LocFile, split_into_batches
from eukrainersalis.utils.translators.translator_utils import translate_to_file


async def translate_location_names():
    en_file, ua_names_file, ua_cases_file = LocationMgr.get_en_ua_case_files()
    en_loc = en_file.load().get_localization()
    ua_names_file.load()
    ua_cases_file.load()
    untranslated_keys = validate_translations()

    # values_to_translate = [(k, v) for k, v in input_loc.items()]
    values_to_translate = [(k, en_loc.get(k)) for k in untranslated_keys]
    logger.info(f"Prepared {len(values_to_translate)} keys for translation")

    batches = split_into_batches(values_to_translate, 100)
    system_instruction_text = LocationMgr.get_geography_translation_instructions()
    translator = GeminiTranslator(system_instruction_text=system_instruction_text)
    encoder = YAMLTranslatorEncoder()
    batch_idx = 0
    all_translations = 0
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
                if loc_key.endswith("_ADJ") or loc_key.endswith("_LOC"):
                    ua_cases_file.set_loc_value(loc_key, value)
                else:
                    ua_names_file.set_loc_value(loc_key, value)
            ua_names_file.save()
            ua_cases_file.save()
            all_translations += len(translated_values)
            logger.info(f"Translated {batch_idx}/{len(batches)} batches, {all_translations} loc keys")
        except Exception as e:
            logger.exception(f"Batch {batch_idx}/{len(batches)} failed: {e}")

    logger.info(f"Translated {len(en_loc)} values")


def validate_translations():
    loc_mgr = LocationMgr()
    input_file, output_file, output_cases_file = loc_mgr.get_en_ua_case_files()
    input_loc = input_file.load().get_localization()
    output_loc = output_file.load().get_localization()
    output_cases_loc = output_cases_file.load().get_localization()

    expected_suffixes = loc_mgr.generated_suffixes
    untranslated_keys = set()
    ungenerated_cases = set()
    for loc_key in input_loc.keys():
        if loc_key.endswith("_ADJ"):
            continue

        if not loc_key in output_loc:
            untranslated_keys.add(loc_key)
        if not all((loc_key + suffix in output_cases_loc.keys()) for suffix in expected_suffixes):
            ungenerated_cases.add(loc_key)

    if untranslated_keys:
        logger.warning(f"Missing translations for {len(untranslated_keys)} keys: {untranslated_keys}")
    if ungenerated_cases:
        logger.warning(f"Missing case translations for {len(ungenerated_cases)} keys: {ungenerated_cases}")

    return list(untranslated_keys | ungenerated_cases)


def reorder_translated_files():
    loc_mgr = LocationMgr()
    input_file, output_file, output_cases_file = loc_mgr.get_en_ua_case_files()
    input_loc = input_file.load().get_localization()
    output_file.load()
    output_cases_file.load()

    reordered_names: dict[str, str] = {}
    reordered_cases: dict[str, str] = {}
    expected_suffixes = loc_mgr.generated_suffixes
    for k, v in input_loc.items():
        if k.endswith("_ADJ"):
            continue

        name_val = output_file.get_loc_value(k)
        if name_val is None:
            logger.warning(f"Missing name translation for {k}")
        reordered_names[k] = name_val or v

        if output_cases_file is not None:
            for suffix in expected_suffixes:
                case_key = k + suffix
                existing_case_value = output_cases_file.get_loc_value(case_key)
                if existing_case_value is not None:
                    reordered_cases[case_key] = existing_case_value
                else:
                    logger.warning(f"Missing case translation for {case_key}")

    output_file.set_localization(reordered_names)
    output_file.save()
    output_cases_file.set_localization(reordered_cases)
    output_cases_file.save()


async def translate_native_speaker_names():
    loc_mgr = LocationMgr()
    ua_lang = Language.UK_UA_MACHINE_TRANSLATION
    generated_suffixes = loc_mgr.generated_suffixes
    for native_loc_file in loc_mgr.get_en_location_name_files():
        native_loc_file.load()
        basename = os.path.basename(str(native_loc_file.file_path)).split("_l_")[0]
        ua_names_fpath = loc_mgr.translation_dir / f"{basename}_{ua_lang.file_suffix}.yml"
        ua_names_loc = LocFile(ua_names_fpath, language=ua_lang).load()
        # ua_cases_fpath = loc_mgr.translation_dir / f"{basename}_cases_{ua_lang.file_suffix}.yml"
        # ua_cases_loc = LocFile(ua_cases_fpath, language=ua_lang).load()

        untranslated = []
        for loc_key, en_value in native_loc_file.get_localization().items():
            if loc_key.endswith(".genitive"):
                # TODO: replace source genitives with _ADJ form
                continue
            if not all([ua_names_loc.contains_loc_key(f"{loc_key}{suffix}") for suffix in [""] + generated_suffixes]):
                untranslated.append((loc_key, en_value))

        if len(untranslated) > 0:
            logger.info(f"Identified {len(untranslated)} untranslated localizations in {basename}")
        else:
            logger.info(f"File {basename} is already translated, skipping")
            continue

        system_instruction_text = LocationMgr.get_native_geography_translation_instructions()
        await translate_to_file(ua_names_loc, untranslated, system_instruction_text, batch_size=50)
        logger.info(f"File {basename} translation: COMPLETE")


def generate_proper_grammatical_cases():
    loc_mgr = LocationMgr()
    ua_names = loc_mgr.get_full_ua_location_names_loc_file().load()
    ua_cases = loc_mgr.get_full_ua_location_name_cases_loc_file().load()

    # create init map with default translations
    # language_based_names = loc_mgr.get_native_based_localizations()
    # iterate language based translations and add stuff to the map
    # iterate over region-based files and create merges based on the map

    base = "default"
    nominative = ""
    location_names = {}
    for loc_key, loc_v in ua_names.get_localization().items():
        loc_default = {"": loc_v}
        for suffix in loc_mgr.generated_suffixes:
            gen_loc_key = loc_key + suffix
            if ua_cases.contains_loc_key(gen_loc_key):
                loc_default[suffix] = ua_cases.get_loc_value(gen_loc_key)
        location_names[loc_key] = {base: loc_default}

    for loc_file in loc_mgr.get_ua_native_location_name_loc_files():
        for combined_key, loc_v in loc_file.load().get_localization().items():
            if match := LOC_KEY_PATTERN.match(combined_key):
                loc_key = match.group("loc_key")
                language = match.group("language")
                suffix = match.group("suffix")

                if loc_key in location_names:
                    language_key = suffix if suffix else ""
                    ua_translations = location_names[loc_key].get(language, {})
                    ua_translations[language_key] = loc_v
                    location_names[loc_key][language] = ua_translations
                else:
                    logger.warning(f"Language-specific location '{combined_key}' ({loc_v}) has no corresponding default value")
            else:
                logger.warning(f"Couldn't parse language-specific location key: {combined_key}")

    most_variations_loc_key = ""
    most_variations = {}
    for k, v in location_names.items():
        if len(v) > len(most_variations):
            most_variations_loc_key = k
            most_variations = v
    logger.info(f"Location {most_variations_loc_key} has the most language-based translations ({len(most_variations)}):\n{json.dumps(most_variations, indent=2, ensure_ascii=False)}")

    for regional_loc_file in loc_mgr.get_ua_region_asset_files():
        if "_cases_l_" in str(regional_loc_file.file_path):
            continue

        generated_file_path = str(regional_loc_file.file_path).replace("/assets/", "/").replace("/regions", "")
        language_cases_regional_file = LocFile(generated_file_path, language=Language.UK_UA_MACHINE_TRANSLATION)
        for loc_key, default_value in regional_loc_file.load().get_localization().items():
            if loc_key.endswith("_ADJ"):
                continue

            loc_languages: dict[str, dict[str, str]] = location_names.get(loc_key)
            if not loc_languages:
                logger.warning(f"Missing location keys for {loc_key}")
                # TODO: set default values
                continue

            base_name = loc_languages.get(base, {}).get(nominative, "")
            def get_lang_case(language: str, case: str) -> str:
                lang_cases = loc_languages.get(language, {})
                lang_nom = lang_cases.get(nominative, base_name)
                return loc_languages.get(language, {}).get(case, lang_nom)

            all_names = {language_cases.get(nominative) for language_cases in loc_languages.values()}
            # other_names = all_names - {default_name, ""}
            other_names = all_names - {""}
            other_languages = []
            for other_name in other_names:
                for language, lang_names in loc_languages.items():
                    if lang_names.get("") == other_name:
                        other_languages.append(language)
                        break

            for suffix in loc_mgr._all_suffixes:
                # default_suffix_val = get_lang_case(base, suffix)
                # suffix_loc = f"[AddTextIf(EqualTo_string(ROOT.GetName, '{base_name}'), '{default_suffix_val}')]"
                case_loc_key = loc_key + suffix
                if len(other_languages) == 1:
                    for lang in other_languages:
                        language_cases_regional_file.set_loc_value(case_loc_key, get_lang_case(lang, suffix))
                    continue

                suffix_loc_options = []
                for lang in other_languages:
                    lang_default_name = get_lang_case(lang, nominative)
                    # if lang_default_name == base_name or lang_default_name == "":
                    #     continue

                    lang_case_name = get_lang_case(lang, suffix)
                    lang_suffix_loc = f"[AddTextIf(EqualTo_string(Location.GetName, '{lang_default_name}'), '{lang_case_name}')]"
                    suffix_loc_options.append(lang_suffix_loc)
                suffix_loc = "".join(suffix_loc_options)
                language_cases_regional_file.set_loc_value(case_loc_key, suffix_loc)
        language_cases_regional_file.save()
            # if len(other_languages) > 0:
            #     for suffix in loc_mgr._all_suffixes:
            #         default_suffix_val = loc_languages.get("default", {}).get(suffix, default_name)
            #         suffix_loc = f"[AddTextIf(EqualTo_string(ROOT.GetName, '{default_name}'), '{default_suffix_val}')]"
            #         for lang in other_languages:
            #             lang_default_name = get_lang_case(lang, nominative)
            #             if lang_default_name == default_name or lang_default_name == "":
            #                 continue
            #
            #             lang_case_name = get_lang_case(lang, suffix)
            #             lang_suffix_loc = f"[AddTextIf(EqualTo_string(ROOT.GetName, '{lang_default_name}'), '{lang_case_name}')]"
            #             suffix_loc += lang_suffix_loc
            #         case_loc_key = loc_key + suffix
            #         language_cases_regional_file.set_loc_value(case_loc_key, suffix_loc)
            #




if __name__ == "__main__":
    # asyncio.run(translate_location_names())
    # reorder_translated_files()
    # validate_translations()
    # asyncio.run(translate_native_speaker_names())
    generate_proper_grammatical_cases()
