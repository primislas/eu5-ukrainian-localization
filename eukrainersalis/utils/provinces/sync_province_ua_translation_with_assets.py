from eukrainersalis.utils.log_utils import logger
from eukrainersalis.utils.provinces.province_utils import get_ua_province_names_file, get_ua_province_names_asset_file


def sync_ua_translation_with_assets():
    """Asset translations are loaded into base vanilla UA province translations."""

    ua_provs = get_ua_province_names_file().load()
    ua_asset_provs = get_ua_province_names_asset_file().load()

    for loc_key in ua_provs.get_localization().keys():
        translation_from_en = ua_asset_provs.get_loc_value(loc_key)
        if not translation_from_en:
            logger.warning(f"Untranslated province key: {loc_key}")
        else:
            ua_provs.set_loc_value(loc_key, translation_from_en)
    ua_provs.save()


if __name__ == "__main__":
    sync_ua_translation_with_assets()
