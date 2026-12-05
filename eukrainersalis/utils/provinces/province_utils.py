from eukrainersalis.utils.file_utils import en_localization_dir, ru_localization_dir, project_mod_dir
from eukrainersalis.utils.translation_utils import LocFile, Language, UA_LANG


def get_en_province_names_file() -> LocFile:
    province_names_file_path = en_localization_dir / "province_names_l_english.yml"
    return LocFile(province_names_file_path, language=Language.ENGLISH)


def get_ua_province_names_file() -> LocFile:
    province_names_file_path = ru_localization_dir / "province_names_l_russian_uk_ua_machine_translation.yml"
    return LocFile(province_names_file_path, language=UA_LANG)


def get_ua_province_names_asset_file() -> LocFile:
    ua_prov_names_file_path = project_mod_dir / "main_menu" / "localization" / "russian" / "assets" / f"province_names_{UA_LANG.file_suffix}.yml"
    return LocFile(ua_prov_names_file_path, language=UA_LANG)
