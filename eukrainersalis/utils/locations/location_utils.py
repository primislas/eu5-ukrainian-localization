import dataclasses
import os
import re
from pathlib import Path
from typing import Tuple, Literal

from eukrainersalis.clausewitz.parser import parse_clausewitz_to_dict
from eukrainersalis.utils.file_utils import project_mod_dir, en_localization_dir, definition_file_path
from eukrainersalis.utils.log_utils import logger
from eukrainersalis.utils.refinement_utils import get_skill_file
from eukrainersalis.utils.translation_utils import LocFile, Language, UA_LANG


LOC_KEY_REGEX = r"(?P<loc_key>[a-zA-Z0-9_]+)\.(?P<language>[a-zA-Z_]+_(?:language|dialect))?(?P<suffix>_(ADJ|(?:UA_(?:GEN|ACC|DAT|INST|PREP)_LOC)))?"
LOC_KEY_PATTERN = re.compile(LOC_KEY_REGEX)

DEFAULT_LOC_TRANS = "default"
NOM_CASE_KEY = ""


@dataclasses.dataclass
class LocationMgr:
    def __init__(self, translation_dir: Path | None = None):
        self._translation_dir: Path = translation_dir or project_mod_dir / "main_menu" / "localization" / "russian" / "assets" / "location_names"
        self._translated_name_file_path: Path = self._translation_dir / f"ua_location_names_{UA_LANG.file_suffix}.yml"
        self._translated_case_file_path: Path = self._translation_dir / f"ua_location_name_cases_{UA_LANG.file_suffix}.yml"
        self._translated_wasteland_file_path: Path = self._translation_dir / f"ua_wasteland_names_{UA_LANG.file_suffix}.yml"
        self._translated_custom_file_path: Path = self._translation_dir / f"ua_custom_location_names_{UA_LANG.file_suffix}.yml"
        self._en_location_names_dir: Path = en_localization_dir / "location_names"
        self._ua_location_name_asset_regions_dir = self._translation_dir / "regions"
        self._ua_location_name_asset_languages_dir = self._translation_dir / "languages"

        self._cases = ["GEN", "DAT", "ACC", "INST", "PREP"]
        self._case_suffixes = [f"_UA_{suffix}_LOC" for suffix in self._cases]
        generated_suffixes = list(self._case_suffixes)
        generated_suffixes.insert(0, "_ADJ")
        self._generated_suffixes = generated_suffixes
        all_suffixes = list(self._generated_suffixes)
        all_suffixes.insert(0, "")
        self._all_suffixes = all_suffixes

        self._definitions = {}

    @property
    def translation_dir(self):
        return self._translation_dir

    @property
    def generated_suffixes(self) -> list[str]:
        return self._generated_suffixes

    @property
    def cases(self) -> list[str]:
        return self._cases

    @property
    def case_suffixes(self) -> list[str]:
        return self._case_suffixes

    def get_location_definitions(self) -> dict[str, dict]:
        if not self._definitions:
            definitions_txt = definition_file_path.read_text(encoding="utf-8-sig")
            self._definitions = parse_clausewitz_to_dict(definitions_txt)
        return self._definitions

    @staticmethod
    def get_geography_translation_instructions():
        return get_skill_file("location_names").read_text()

    @staticmethod
    def get_native_geography_translation_instructions():
        return get_skill_file("location_names_native").read_text()

    @staticmethod
    def get_en_location_names_file_path() -> Path:
        return en_localization_dir / "location_names" / "location_names_l_english.yml"

    @staticmethod
    def get_en_location_names_loc_file() -> LocFile:
        return LocFile(LocationMgr.get_en_location_names_file_path())

    def get_full_ua_location_names_file_path(self) -> Path:
        return self._translated_name_file_path

    def get_full_ua_location_names_loc_file(self) -> LocFile:
        return LocFile(self.get_full_ua_location_names_file_path())

    def get_ua_wasteland_location_names_file_path(self) -> Path:
        return self._translated_wasteland_file_path

    def get_ua_custom_location_names_file_path(self) -> Path:
        return self._translated_custom_file_path

    def get_full_ua_location_name_cases_file_path(self) -> Path:
        return self._translated_case_file_path

    def get_full_ua_location_name_cases_loc_file(self) -> LocFile:
        return LocFile(self.get_full_ua_location_name_cases_file_path())

    def get_ua_wasteland_location_names_loc_file(self) -> LocFile:
        return LocFile(self.get_ua_wasteland_location_names_file_path())

    def get_ua_custom_location_names_loc_file(self) -> LocFile:
        return LocFile(self.get_ua_custom_location_names_file_path())

    def get_ua_native_location_name_loc_files(self) -> list[LocFile]:
        native_name_files = []
        for root, dirs, files in os.walk(self._translation_dir / "languages"):
            for loc_file in files:
                if loc_file.startswith("location_names") and not loc_file.startswith("location_names_l_"):
                    native_name_files.append(LocFile(os.path.join(root, loc_file)))
        return native_name_files

    @staticmethod
    def get_en_ua_case_files() -> Tuple[LocFile, LocFile, LocFile]:
        return LocationMgr.get_en_location_names_loc_file(), LocationMgr.get_full_ua_location_names_loc_file(), LocationMgr.get_full_ua_location_name_cases_loc_file()

    def get_region_loc_file(self, region: str, file_type: Literal["names", "cases"], language: Language = Language.UK_UA_MACHINE_TRANSLATION) -> LocFile:
        fname = f"ua_location_names_{region}"
        if file_type == "cases":
            fname += "_cases"
        fname = f"{fname}_{language.file_suffix}.yml"
        region_fpath = self._translation_dir / "regions" / fname
        return LocFile(region_fpath, language=language)

    def get_ua_region_asset_files(self) -> list[LocFile]:
        region_name_files = []
        for root, dirs, files in os.walk(self._ua_location_name_asset_regions_dir):
            for loc_file in files:
                region_name_files.append(LocFile(os.path.join(root, loc_file)))
        return region_name_files

    def get_en_location_name_files(self) -> list[LocFile]:
        native_name_files = []
        for root, dirs, files in os.walk(en_localization_dir):
            for loc_file in files:
                native_name_files.append(LocFile(os.path.join(root, loc_file)))
        return native_name_files

    def group_location_name_languages_and_cases(self):
        """Returns a map of { location_key: { language: { NOM, ADJ, CASES } } },
        where a default translation (no language) is set with DEFAULT_LOC_TRANS key."""

        ua_names = self.get_full_ua_location_names_loc_file().load()
        ua_cases = self.get_full_ua_location_name_cases_loc_file().load()
        ua_wastelands_loc = self.get_ua_wasteland_location_names_loc_file().load()

        # Custom names are names missing in original location_names_l_english for various reasons.
        # They are collected in this file.
        ua_custom_loc = self.get_ua_custom_location_names_loc_file().load()
        for loc_key, loc_val in ua_custom_loc.get_localization().items():
            ua_names.set_loc_value(loc_key, loc_val)
            ua_cases.set_loc_value(loc_key, loc_val)
        for loc_key, loc_val in ua_wastelands_loc.get_localization().items():
            ua_names.set_loc_value(loc_key, loc_val)

        # create init map with default translations
        # language_based_names = loc_mgr.get_native_based_localizations()
        # iterate language based translations and add stuff to the map
        # iterate over region-based files and create merges based on the map

        location_names = {}
        for loc_key, loc_v in ua_names.get_localization().items():
            loc_default = {NOM_CASE_KEY: loc_v}
            for suffix in self.generated_suffixes:
                gen_loc_key = loc_key + suffix
                if ua_cases.contains_loc_key(gen_loc_key):
                    loc_default[suffix] = ua_cases.get_loc_value(gen_loc_key)
            location_names[loc_key] = {DEFAULT_LOC_TRANS: loc_default}

        for loc_file in self.get_ua_native_location_name_loc_files():
            for combined_key, loc_v in loc_file.load().get_localization().items():
                if match := LOC_KEY_PATTERN.match(combined_key):
                    loc_key = match.group("loc_key")
                    language = match.group("language")
                    suffix = match.group("suffix")

                    if loc_key in location_names:
                        language_key = suffix if suffix else NOM_CASE_KEY
                        ua_translations = location_names[loc_key].get(language, {})
                        ua_translations[language_key] = loc_v
                        location_names[loc_key][language] = ua_translations
                    else:
                        logger.warning(f"Language-specific location '{combined_key}' ({loc_v}) has no corresponding default value")
                else:
                    logger.warning(f"Couldn't parse language-specific location key: {combined_key}")

        return location_names

