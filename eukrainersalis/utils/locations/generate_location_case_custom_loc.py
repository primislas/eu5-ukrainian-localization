from eukrainersalis.utils.file_utils import custom_localization_mod_dir_path
from eukrainersalis.utils.locations.location_utils import LocationMgr, LOC_KEY_PATTERN, DEFAULT_LOC_TRANS, NOM_CASE_KEY
from eukrainersalis.utils.log_utils import logger
from eukrainersalis.utils.translation_utils import UA_LANG, LocFile


def identify_location_with_most_languages(location_names):
    most_variations_loc_key = ""
    most_variations = {}
    for k, v in location_names.items():
        if len(v) > len(most_variations):
            most_variations_loc_key = k
            most_variations = v
    logger.info(f"Location {most_variations_loc_key} has the most language-based translations ({len(most_variations)}):\n{json.dumps(most_variations, indent=2, ensure_ascii=False)}")


def generate_location_case_custom_loc():
    loc_mgr = LocationMgr()
    location_names = loc_mgr.group_location_name_languages_and_cases()

    def case_loc_file_start(case: str) -> str:
        return (
            f"LOC_{case} = {{\n"
            f"  type = location\n"
            f"  log_loc_errors = no\n"
        )
    case_custom_loc = {case: [case_loc_file_start(case)] for case in loc_mgr.cases}

    for regional_loc_file in loc_mgr.get_ua_region_asset_files():
        if "_cases_l_" in str(regional_loc_file.file_path):
            continue

        for loc_key, default_value in regional_loc_file.load().get_localization().items():
            if loc_key.endswith("_ADJ"):
                continue

            loc_languages: dict[str, dict[str, str]] = location_names.get(loc_key)
            if not loc_languages:
                logger.warning(f"Missing language keys for {loc_key}")
                # TODO: set default values
                continue
            if not DEFAULT_LOC_TRANS in loc_languages:
                if not loc_key.endswith("_province"):
                    logger.warning(f"Location {loc_key} has no default translation, probably a dangling error")
                continue

            for case in loc_mgr.cases:
                default_case_loc = None
                for lang, cases in loc_languages.items():
                    lang_dialect = "language" if lang.endswith("_language") else "dialect"
                    if lang == DEFAULT_LOC_TRANS:
                        default_case_loc = (
                            "  text = {\n"
                            f"    localization_key = {loc_key}_UA_{case}_LOC\n"
                            f"    trigger = {{ this = location:{loc_key} }}\n"
                            "  }\n"
                        )
                        continue
                    else:
                        custom_loc = (
                            "  text = {\n"
                            f"    localization_key = {loc_key}.{lang}_UA_{case}_LOC\n"
                            f"    trigger = {{\n"
                            f"      this = location:{loc_key}\n"
                            f"      has_owner = yes\n"
                            f"      owner.culture.{lang_dialect} = {lang_dialect}:{lang}\n"
                            "    }\n"
                            "  }\n"
                        )
                        case_custom_loc.get(case, []).append(custom_loc)

                # Appending default translation at the end
                if default_case_loc:
                    case_custom_loc.get(case, []).append(default_case_loc)
                else:
                    logger.warning(f"Found no default translation for {loc_key}_{case}")

    # Writing out generated files
    for case in loc_mgr.cases:
        lines = case_custom_loc.get(case, [])
        lines.append("}")
        fname = f"380_ua_custom_loc_LOC_{case}.txt"
        fpath = custom_localization_mod_dir_path / fname
        txt = "".join(lines)
        fpath.write_text(txt, encoding="utf-8-sig")
        logger.info(f"Generated '{fname}' location case custom loc")


if __name__ == "__main__":
    generate_location_case_custom_loc()
