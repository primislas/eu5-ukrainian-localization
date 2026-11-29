import os
import shutil
from pathlib import Path

from dotenv import load_dotenv

from eukrainersalis.utils.log_utils import logger
from eukrainersalis.utils.translation_utils import Language, LocFile
from eukrainersalis.utils.yaml_utils import write_eu5_localization_yaml, load_eu5_yaml

load_dotenv()

project_dir = Path(__file__).resolve().parent.parent.parent
project_script_dir = project_dir / "eukrainersalis"
project_script_resources_dir = project_script_dir / "resources"
project_mod_dir = project_dir / "mod"
translation_dir = project_dir / "Ukrainian Localization"
mod_compatibility_dir = project_dir / "mod_compatibility"
custom_localization_translation_dir_path = translation_dir / "game" / "in_game" / "common" / "customizable_localization"
custom_localization_mod_dir_path = project_mod_dir / "in_game" / "common" / "customizable_localization"

estate_localization_file_path = translation_dir / "game" / "main_menu" / "localization" / "russian" / "estate_l_russian_uk_ua_machine_translation.yml"
estate_grammatical_case_config_file_path = project_script_resources_dir / "estate_grammatical_cases.json"
estate_grammatical_case_output_file_path = translation_dir / "game" / "main_menu" / "localization" / "russian" / "EU5_customizable_localization_ru_estate_l_russian_uk_ua_machine_translation.yml"
goods_grammatical_case_config_file_path = project_script_resources_dir / "goods_grammatical_cases.json"
goods_grammatical_case_output_file_path = project_mod_dir / "main_menu" / "localization" / "russian" / "ua_goods_grammatical_cases_l_russian_uk_ua_machine_translation.yml"
modded_estate_localization_file_path = project_mod_dir / "main_menu" / "localization" / "russian" / "ua_estate_l_russian_uk_ua_machine_translation.yml"
customized_estate_ending_file_path = project_mod_dir / "main_menu" / "localization" / "russian" / "assets" / "ua_estates_ending_l_russian_uk_ua_machine_translation.yml"
generated_estate_ending_file_path = project_mod_dir / "main_menu" / "localization" / "russian" / "ua_estates_ending_l_russian_uk_ua_machine_translation.yml"
generated_country_names_file_path = project_mod_dir / "main_menu" / "localization" / "russian" / "replace" / "ua_country_names_l_russian_uk_ua_machine_translation.yml"
estate_ending_custom_loc_file_path = custom_localization_mod_dir_path / "380_ua_custom_loc_estates_end.txt"

tag_grammatical_cases_file_path = project_mod_dir / "main_menu" / "localization" / "russian" / "replace" / "ua_countries_grammatical_cases_l_russian_uk_ua_machine_translation.yml"

instructions_dir = project_script_resources_dir / "instructions"
system_instructions_ru_ua_file_path = instructions_dir / "ru_ua.txt"
skill_instructions_dir = instructions_dir / "skills"
refinement_instructions_dir = skill_instructions_dir / "refinement"

migrations_dir = project_dir / "migrations"
key_lookup_file_path = migrations_dir / f"key_lookup-{os.getenv('MIGRATION_TO', 'default')}.yml"
game_dir = translation_dir / "game"
in_game_dir = game_dir / "in_game"
main_menu_dir = game_dir / "main_menu"
localization_dir = main_menu_dir / "localization"
en_localization_dir = localization_dir / "english"
ru_localization_dir = localization_dir / "russian"

definition_file_path = in_game_dir / "map_data" / "definitions.txt"


def get_localization_dir(language: Language = Language.ENGLISH) -> Path:
    if language == Language.UK_UA_MACHINE_TRANSLATION:
        language = Language.RUSSIAN
    return localization_dir / language.value

def get_main_menu_localization_file(file_name_prefix: str, language: Language = Language.ENGLISH) -> Path:
    return get_localization_dir(language) / f"{file_name_prefix}_{language.file_suffix}.yml"


game_dir = Path(os.getenv("GAME_DIR", "./"))
mod_dir = Path(os.getenv("MOD_DIR", "./"))
steam_workshop_dir = Path(os.getenv("STEAM_WORKSHOP_DIR", "./"))

custom_localization_game_dir_path = game_dir / "game" / "in_game" / "common" / "customizable_localization"

rasf_steam_mod_id = "3608237308"
rasf_workshop_dir = steam_workshop_dir / rasf_steam_mod_id
rasf_project_dir = mod_compatibility_dir / "ruthenia_and_steppe_fix" / rasf_steam_mod_id
rasf_local_game_mod_dir = mod_dir.parent / "RaSF-Ukrainersalis-Compatibility"


_EMPTY_LIST = []


def create_key_file_lookup() -> dict[str, str]:
    lookup = {}
    for file_path in list_localization_files(Language.UK_UA_MACHINE_TRANSLATION):
        file_path = Path(file_path)
        rel_path = file_path.relative_to(translation_dir)
        rel_path_lookup_value = str(rel_path).replace(Language.UK_UA_MACHINE_TRANSLATION.file_suffix, "").replace(".yml", "")
        for loc_key in LocFile(file_path).load().get_localization().keys():
            if loc_key in lookup:
                logger.warning(f"Duplicate key {loc_key} found in: {lookup[loc_key]}, {rel_path_lookup_value}")
            lookup[loc_key] = rel_path_lookup_value

    write_eu5_localization_yaml(lookup, key_lookup_file_path)
    return lookup


def get_key_file_lookup() -> dict[str, str]:
    if not key_lookup_file_path.exists():
        return create_key_file_lookup()
    else:
        return load_eu5_yaml(key_lookup_file_path)


def list_localization_files(languages: Language | str | list[Language | str] | None = None, source_dir: Path = translation_dir) -> list[str]:
    if isinstance(languages, (str, Language)):
        languages = [languages]
    localization_files = []
    def is_matching_file(filename: str) -> bool:
        return (not languages and filename.endswith(".yml")) or any(f"_l_{l}.yml" in filename for l in languages)

    # Walking depth-first
    for root, dirs, files in os.walk(source_dir):
        for file in files:
            if is_matching_file(file):
                localization_files.append(os.path.join(root, file))

    return localization_files


def list_loc_files_with_file_name_prefix(file_name_prefix: str, languages: Language | list[Language] | None = None, source_dir: Path = translation_dir):
    if isinstance(languages, (str, Language)):
        languages = [languages]
    matching_files = []
    for file_path in list_localization_files(languages, source_dir):
        file_dir_path, file_name = os.path.split(file_path)
        if not file_name.startswith(file_name_prefix):
            continue
        if languages and not any(f"_{l.file_suffix}.yml" in file_name for l in languages):
            continue
        matching_files.append(file_path)

    return matching_files


def list_gui_files(source_dir: Path = project_dir) -> list[str]:
    gui_files = []
    # Walking depth-first
    for root, dirs, files in os.walk(source_dir):
        for file in files:
            if file.endswith(".gui"):
                gui_files.append(os.path.join(root, file))

    return gui_files


def list_translation_files(languages: Language | str | list[Language | str] | None = None, source_dir: Path = translation_dir) -> list[str]:
    
    return list_localization_files(languages, source_dir)


def remove_and_recreate_dir(dir_path: Path):
    if dir_path.exists():
        shutil.rmtree(dir_path)
    dir_path.mkdir(parents=True)


if __name__ == "__main__":
    # _languages = ["ukrainian_machine_translation"]
    _languages = [Language.ENGLISH]
    _files = list_localization_files(_languages, translation_dir)
    logger.info(f"Found {len(_files)} {_languages} localization files")
    for file in _files:
        fdir, fname = os.path.split(file)
        print(f"{fdir.replace(str(game_dir), '')}\t{fname}")
