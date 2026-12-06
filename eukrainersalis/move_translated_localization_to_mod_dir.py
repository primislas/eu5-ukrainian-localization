import os
import shutil
from pathlib import Path, PurePosixPath

from eukrainersalis.utils.file_utils import list_localization_files, translation_dir, mod_dir, \
    project_mod_dir
from eukrainersalis.utils.locations.location_utils import LocationMgr
from eukrainersalis.utils.log_utils import simple_logger as logger
from eukrainersalis.utils.provinces.province_utils import get_ua_province_names_asset_file
from eukrainersalis.utils.yaml_utils import load_eu5_yaml, write_eu5_localization_yaml


def is_replacement_file(file_name: str) -> bool:
    # Original idea was to overwrite ru custom loc to reduce
    # localization engine overload. However, since we know
    # use English as source, l_russian isn't expected to be loaded
    # anyways. Therefore, editing it out.
    # if file_name.startswith("customizable_localization_ru_"):
    #    return False

    # Strangely replace doesn't work for this one
    # if file_name == "dlc_localizations_l_russian_uk_ua_machine_translation.yml":
    #     return False

    # Filenames prefixed with "ua_" are expected to be ukrainersalis
    # modded file, already located where they are supposed to be.
    return not file_name.startswith("ua_")


def _move_localization_file(modded_file: str, output_path: str, relative_input_dir_path: str):
    input_fname = os.path.basename(modded_file)
    output_dir, output_fname = os.path.split(output_path)
    output_dir = output_dir.replace("/russian", "/english")
    output_dir = output_dir.replace("/game/", "/")
    output_fname = output_fname.replace("_uk_ua_machine_translation", "")
    output_fname = output_fname.replace("_l_russian", "_l_english")
    output_path = os.path.join(output_dir, output_fname)
    os.makedirs(output_dir, exist_ok=True)

    content = load_eu5_yaml(modded_file)
    content["l_english"] = content.pop("l_russian")
    write_eu5_localization_yaml(content, output_path)
    relative_output_path = os.path.relpath(output_path, mod_dir)
    logger.info(f"Moved {relative_input_dir_path}/{input_fname}\n   -> {relative_output_path}")


def move_translated_localization_to_mod_dir() -> int:
    tr_root_dirs = os.listdir(translation_dir)
    moved_file_count = 0
    # moving files which are 1-to-1 original equivalents
    for tr_dir in tr_root_dirs:
        source_dir_path = Path(os.path.join(str(translation_dir), tr_dir)).resolve()
        machine_translations = list_localization_files("russian_uk_ua_machine_translation", source_dir=source_dir_path)
        post_edited_translations = list_localization_files("russian_uk_ua_post_edited", source_dir=source_dir_path)
        for mt_file in post_edited_translations + machine_translations:
            moved_file = mt_file
            if "jomini/in_game/localization/jomini/script_system/trigger_system" in moved_file:
                continue

            # now generated in modded files
            if "location_names_" in moved_file:
                continue
            if "province_names_l_" in moved_file:
                continue
            if "wasteland_names_l_" in moved_file:
                continue

            relative_path = os.path.relpath(mt_file, source_dir_path)
            if relative_path.startswith("dlc/"):
                # It appears the game has special handling for dlc folder.
                # Its layout usually is dlc/DNNN/main_menu, where
                # DNNN is the dlc id, and main_menu corresponds to
                # standard game/main_menu folder.
                relative_path = PurePosixPath(*PurePosixPath(relative_path).parts[2:]).as_posix()
            output_path = os.path.join(mod_dir, relative_path)
            output_file_dir, output_file_name = os.path.split(output_path)
            if is_replacement_file(output_file_name) and not output_file_dir.endswith("replace"):
                output_path = os.path.join(output_file_dir, "replace", output_file_name)
                # output_path = os.path.join(output_file_dir, output_file_name)
            _move_localization_file(moved_file, output_path, relative_path)
            moved_file_count += 1
    return moved_file_count


def move_gui_files_to_mod_dir():
    moved_file_count = 0
    for root, dirs, files in os.walk(translation_dir):
        for file in files:
            if not file.endswith("_uk_ua.gui"):
                continue

            from_file = os.path.join(root, file)

            rel_path = os.path.relpath(root, translation_dir / "game")
            to_dir = os.path.join(mod_dir, rel_path)
            to_file = os.path.join(to_dir, file.replace("_uk_ua.gui", ".gui"))

            os.makedirs(to_dir, exist_ok=True)
            shutil.copy(from_file, to_file)
            moved_file_count += 1
            logger.info(f"Moved {rel_path}/{file}\n   -> {os.path.relpath(to_file, mod_dir)}")
    return moved_file_count


def move_modded_files_to_mod_dir():
    moved_file_count = 0
    for root, dirs, files in os.walk(project_mod_dir):
        for file in files:
            from_file = os.path.join(root, file)
            # Assets are building blocks for other files, usually auto-generated.
            # But they are kept next to auto-generated files for simpler management.
            if "/assets/" in from_file:
                continue

            rel_path = os.path.relpath(root, project_mod_dir)
            to_dir = os.path.join(mod_dir, rel_path)
            to_file = os.path.join(to_dir, file)
            if file.endswith(".yml"):
                _move_localization_file(from_file, to_file, rel_path)
                moved_file_count += 1
                continue

            os.makedirs(to_dir, exist_ok=True)
            shutil.copy(from_file, to_file)
            moved_file_count += 1
            logger.info(f"Moved {rel_path}/{file}\n   -> {os.path.relpath(to_file, mod_dir)}")
    return moved_file_count


def move_geographical_names_to_mod_dir():
    moved_file_count = 0

    loc_mgr = LocationMgr()
    mod_assets_dir = project_mod_dir / "main_menu" / "localization" / "russian" / "assets"
    rel_path = os.path.relpath(mod_assets_dir, project_mod_dir)
    to_dir = mod_dir / "main_menu" / "localization" / "russian"

    wastelands_from = loc_mgr.get_ua_wasteland_location_names_file_path()
    wastelands_to = to_dir / "wasteland_names_l_english.yml"
    _move_localization_file(str(wastelands_from), wastelands_to, rel_path)
    moved_file_count += 1

    provinces_from = get_ua_province_names_asset_file().file_path
    provinces_to = to_dir / "province_names_l_english.yml"
    _move_localization_file(str(provinces_from), provinces_to, rel_path)
    moved_file_count += 1

    location_names_dir = mod_assets_dir / "location_names"
    location_languages_dir = location_names_dir / "languages"
    for root, dirs, files in os.walk(location_languages_dir):
        for file in files:
            if not file.endswith(".yml"):
                continue

            from_file = os.path.join(root, file)
            rel_path = os.path.relpath(root, project_mod_dir)
            to_dir = str(os.path.join(mod_dir, rel_path)).replace("/assets/", "/") #.replace("/languages", "")
            to_file = os.path.join(to_dir, file)
            _move_localization_file(from_file, to_file, rel_path)
            moved_file_count += 1

    location_regions_dir = location_names_dir / "regions"
    for root, dirs, files in os.walk(location_regions_dir):
        for file in files:
            if not file.endswith(".yml"):
                continue

            from_file = os.path.join(root, file)
            rel_path = os.path.relpath(root, project_mod_dir)
            to_dir = str(os.path.join(mod_dir, rel_path)).replace("/assets/", "/") #.replace("/languages", "")
            to_file = os.path.join(to_dir, file)
            _move_localization_file(from_file, to_file, rel_path)
            moved_file_count += 1

    return moved_file_count


def move_modded_localization_to_mod_dir():
    moved_file_count = 0
    moved_file_count += move_translated_localization_to_mod_dir()
    moved_file_count += move_modded_files_to_mod_dir()
    moved_file_count += move_geographical_names_to_mod_dir()
    moved_file_count += move_gui_files_to_mod_dir()

    logger.info(f"Moved {moved_file_count} files")


if __name__ == "__main__":
    move_modded_localization_to_mod_dir()
