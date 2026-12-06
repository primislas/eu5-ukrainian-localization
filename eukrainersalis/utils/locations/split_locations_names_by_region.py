from eukrainersalis.utils.locations.location_utils import LocationMgr
from eukrainersalis.utils.log_utils import logger
from eukrainersalis.utils.translation_utils import UA_LANG


def split_locations_by_region():
    """Splits translated locations names by regions according to base game
    location definition file."""

    loc_mgr = LocationMgr()
    ua_names_loc = loc_mgr.get_full_ua_location_names_loc_file().load()
    ua_cases_loc = loc_mgr.get_full_ua_location_name_cases_loc_file().load()
    ua_wastelands_loc = loc_mgr.get_ua_wasteland_location_names_loc_file().load()

    # Custom names are names missing in original location_names_l_english for various reasons.
    # They are collected in this file.
    ua_custom_loc = loc_mgr.get_ua_custom_location_names_loc_file().load()
    for loc_key, loc_val in ua_custom_loc.get_localization().items():
        ua_names_loc.set_loc_value(loc_key, loc_val)
        ua_cases_loc.set_loc_value(loc_key, loc_val)

    definitions = loc_mgr.get_location_definitions()

    for continent, subcontinents in definitions.items():
        for subcontinent, regions in subcontinents.items():
            for region, areas in regions.items():
                if not isinstance(areas, dict):
                    logger.debug(f"Skipping non-dict areas for {subcontinent}.{region}={areas}")
                    continue

                region_names_loc = loc_mgr.get_region_loc_file(region, "names", UA_LANG)
                region_cases_loc = loc_mgr.get_region_loc_file(region, "cases", UA_LANG)

                total_locations = 0
                for area, provinces in areas.items():
                    if area == "not_eligible_for_dynamic_country_name":
                        continue
                    if not isinstance(provinces, dict):
                        logger.debug(f"Skipping non-dict provinces for {region}.{area}={provinces}")
                        continue

                    for province, locations in provinces.items():
                        if province == "not_eligible_for_dynamic_country_name":
                            continue
                        if not isinstance(locations, list):
                            if isinstance(locations, dict) and "_values" in locations:
                                loc_values = locations.get("_values", [])
                                if loc_values:
                                    locations = loc_values
                                else:
                                    logger.debug(f"Skipping empty locations for {area}.{province}={locations}")
                            else:
                                logger.debug(f"Skipping non-list locations for {area}.{province}={locations}")
                                continue

                        for location in locations:
                            ua_location_name = ua_names_loc.get_loc_value(location)
                            if ua_location_name is None:
                                ua_location_name = ua_wastelands_loc.get_loc_value(location)
                                if ua_location_name:
                                    region_names_loc.set_loc_value(location, ua_location_name)
                                    # continuing anyway, because not expecting cases and adjectives for wastelands
                                else:
                                    logger.warning(f"Missing location name translation for {location}")
                                continue

                            region_names_loc.set_loc_value(location, ua_location_name)
                            total_locations += 1
                            adj_key = location + "_ADJ"
                            if ua_cases_loc.contains_loc_key(adj_key):
                                region_names_loc.set_loc_value(adj_key, ua_cases_loc.get_loc_value(adj_key))
                            else:
                                logger.warning(f"Missing location adjective translation for {location}")

                            for suffix in loc_mgr.case_suffixes:
                                case_key = location + suffix
                                if ua_cases_loc.contains_loc_key(case_key):
                                    region_cases_loc.set_loc_value(case_key, ua_cases_loc.get_loc_value(case_key))
                                else:
                                    logger.warning(f"Missing location case translation for {case_key}")

                region_names_loc.save()
                region_cases_loc.save()
                logger.info(f"Identified {total_locations} locations in region {region}")


if __name__ == "__main__":
    split_locations_by_region()
