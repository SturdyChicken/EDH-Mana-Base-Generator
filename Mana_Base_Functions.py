r"""--------------------\ \IMPORT LIBRARIES/ /--------------------"""

import requests  # for Scryfall API requests to get detailed card data from a list of card names
import time  # sleep between API requets as per Scryfall API rules
from datetime import (
    date,
)  # filters out lands that have not released yet (breaks program otherwise)
import math  # for hypergeometric calulator
import random  # for random mana bases and mutations in genetic algorithim
import json  # to cache data from API requests

r"""--------------------/ /IMPORT LIBRARIES\ \--------------------"""


def parse_decklist(raw_decklist):
    """
    - Sepparates the commander(s) and the 99 by checking for the empty line
    - Establishes the quantity as a sepparate value, not just in the string of text
    - Gives the decklist keys that can be more easily accessed during the scryfall request
    """
    split_decklist = raw_decklist.split("\n\n")
    the_99 = split_decklist[0]
    not_99 = split_decklist[1:]
    not_99 = not_99[0]
    decklist = {
        "the_99": {},
        "commanders": {},
    }

    for line in the_99.splitlines():
        clean_line = line.strip()
        if not clean_line:
            continue

        parts = clean_line.split(" ", 1)
        quantity = int(parts[0])
        card_name = parts[1]

        decklist["the_99"][card_name] = quantity

    for line in not_99.splitlines():
        clean_line = line.strip()

        if not clean_line:
            continue

        parts = clean_line.split(" ", 1)
        quantity = int(parts[0])
        card_name = parts[1]

        decklist["commanders"][card_name] = quantity

    print(
        f"Succesfully parsed decklist: found {len(decklist['commanders'])} commanders and {len(decklist['the_99'])} other cards"
    )
    return decklist


def get_card_front_name(card):
    """
    Scryfall returns MDFCs with full names like 'Bala Ged Recovery // Bala Ged Sanctuary'
    This function returns just the front-face name for any card
    Since normal cards have front faces too, those work fine too
    """
    full_name = card.get("name", "")
    # If it's a double-faced card, the name will contain " // "
    if " // " in full_name:
        return full_name.split(" // ")[0].strip()
    return full_name


def get_quantity(card, decklist):
    """
    Looks up a card's quantity in the decklist, checking both the full Scryfall name and the front-face-only name.
    Returns 0 if card name is not found in the decklist
    """
    full_name = card.get("name", "")
    front_name = get_card_front_name(card)

    if full_name in decklist["commanders"]:
        return decklist["commanders"][full_name]
    if front_name in decklist["commanders"]:
        return decklist["commanders"][front_name]
    if full_name in decklist["the_99"]:
        return decklist["the_99"][full_name]
    if front_name in decklist["the_99"]:
        return decklist["the_99"][front_name]

    return 0  # card not found


def decklist_analysis(decklist, use_collection):
    r"""
    --------------------\ \DECKLIST ANALYSIS!/ /--------------------
    Inputs:
        - decklist: library with the 'commanders' and 'the_99', each with a cardname and a quantity
        - use_collection: true/false variable
    Outputs:
        - land_collection: all lands in decklist. Only return if use_collection == True
        - non_land_deck_data: all non-lands in the decklist
        - all_card_data: Just scryfall data of all cards
        - mana_curve = ([#: 0 mana spells], [#: 1 mana spells], etc. to max mana value of deck)
        - mana_pips = ([#: W pips], [#: U pips], [#: B pips], [#: R pips], [#: G pips], [#: C pips])
    --------------------/ /DECKLIST ANALYSIS!\ \--------------------
    """

    r"""--------------------\ \SCRYFALL REQUEST/ /--------------------"""
    # we set the card names as the keys in the library, with the contents of each key as the quantity
    all_names = list(decklist["commanders"].keys()) + list(decklist["the_99"].keys())

    # Scryfall API only allows up to 75 cards at a time to be asked for in collection requests
    all_names_1 = all_names[:75]
    all_names_2 = all_names[75:]
    if len(all_names_2) > 75:
        print(
            f"Decklist too large! Please intput a list with less than 150 unique cards. Currently: {len(all_names)} cards"
        )
        return [], [], [], [], []

    scryfall_request_list_1 = []
    for current_card_name in all_names_1:
        scryfall_request_list_1.append({"name": current_card_name})
    scryfall_request_list_1 = {"identifiers": scryfall_request_list_1}

    scryfall_request_list_2 = []
    for current_card_name in all_names_2:
        scryfall_request_list_2.append({"name": current_card_name})
    scryfall_request_list_2 = {"identifiers": scryfall_request_list_2}

    print("Connecting to Scryfall API...")
    try:
        # this "user-agent" is accosiated with Blake Allen and his computer in ARM 172L.
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0",
            "Accept": "*/*",
        }

        response_1 = requests.post(
            "https://api.scryfall.com/cards/collection",
            json=scryfall_request_list_1,
            headers=headers,
        )
        time.sleep(
            0.1
        )  # Scryfall API website requests 100 milisecond delay between requests
        if all_names_2:
            response_2 = requests.post(
                "https://api.scryfall.com/cards/collection",
                json=scryfall_request_list_2,
                headers=headers,
            )

    except Exception as e:
        print(f"Connection Error: {e}")
        return [], [], [], [], []

    scryfall_data_1 = response_1.json()
    all_card_data = scryfall_data_1["data"]
    if all_names_2:
        scryfall_data_2 = response_2.json()
        all_card_data += scryfall_data_2["data"]
    print(f"Successfully extracted card data from Scryfall")
    r"""--------------------/ /SCRYFALL REQUEST\ \--------------------"""

    r"""--------------------\ \SEPPARATE LANDS/ /--------------------"""
    land_collection = []
    non_land_deck_data = []
    for current_card in all_card_data:
        if "//" in current_card["type_line"]:
            faces = current_card["type_line"].split("//")
            front_face = faces[0]
            back_face = faces[1]

            # Is it a Pathway?
            if "Land" in front_face and "Land" in back_face:
                land_collection.append(current_card)

            # Is it MDFC?
            elif "Land" in current_card["type_line"]:
                land_collection.append(current_card)
                non_land_deck_data.append(current_card)

        elif "Land" in current_card["type_line"]:
            if "Basic" not in current_card["type_line"]:
                # don't include basics in the collection, since they are $0 anyways it doesn't matter
                land_collection.append(current_card)
        else:
            non_land_deck_data.append(current_card)
    r"""--------------------/ /SEPPARATE LANDS\ \--------------------"""

    r"""--------------------\ \CREATE MANA CURVE/ /--------------------"""
    maximum_mana_value = 0
    for current_card in non_land_deck_data:
        if current_card["cmc"] > maximum_mana_value:
            maximum_mana_value = current_card["cmc"]
    maximum_mana_value = int(maximum_mana_value)

    mana_curve = [0] * (maximum_mana_value + 1)
    for current_card in non_land_deck_data:
        quantity = get_quantity(current_card, decklist)

        mana_curve[int(current_card["cmc"])] += quantity

    print(f"Found mana curve: {mana_curve}")

    # print("\n--- DEBUGGING MANA CURVE ---")
    # for current_card in non_lands:
    # card_name = current_card["name"]
    # card_cmc = int(current_card["cmc"])

    # print(f"{card_name}: {card_cmc} drop")
    # print("----------------------------\n")
    r"""--------------------/ /CREATE MANA CURVE\ \--------------------"""

    r"""--------------------\ \CHECK MANA PIPS/ /--------------------"""
    # mana_pips = ([#: W pips], [#: U pips], [#: B pips], [#: R pips], [#: G pips], [#: C pips])
    mana_pips = [0] * 6
    for current_card in non_land_deck_data:
        if "card_faces" in current_card:
            mana_cost = current_card["card_faces"][0]["mana_cost"]
        else:
            mana_cost = current_card["mana_cost"]

        quantity = get_quantity(current_card, decklist)

        mana_pips[0] = mana_pips[0] + mana_cost.count("W") * quantity
        mana_pips[1] = mana_pips[1] + mana_cost.count("U") * quantity
        mana_pips[2] = mana_pips[2] + mana_cost.count("B") * quantity
        mana_pips[3] = mana_pips[3] + mana_cost.count("R") * quantity
        mana_pips[4] = mana_pips[4] + mana_cost.count("G") * quantity
        mana_pips[5] = mana_pips[5] + mana_cost.count("C") * quantity
    # DOES NOT curently supprt activated abilities on cards
    print("Found following mana pips:")
    print(f"W: {mana_pips[0]}")
    print(f"U: {mana_pips[1]}")
    print(f"B: {mana_pips[2]}")
    print(f"R: {mana_pips[3]}")
    print(f"G: {mana_pips[4]}")
    print(f"C: {mana_pips[5]}")
    r"""--------------------/ /CHECK MANA PIPS\ \--------------------"""

    if use_collection == True:
        print(f"Successfully found mana curve and pips")
        print(f"Succesfully added {len(land_collection)} lands to collection")
        return mana_curve, mana_pips, land_collection, all_card_data, non_land_deck_data
    else:
        print(f"Successfully found mana curve and pips")
        return mana_curve, mana_pips, [], all_card_data, non_land_deck_data


def land_count_rec(mana_curve, non_land_deck_data):
    r"""
    --------------------\ \Land Count Reccommender!/ /--------------------
    Inputs:
        - mana_curve: [#0 drops, #1 drops, etc.. to max mana value of deck]
        - non_land_deck_data: scryfall requested data for all non-land cards in the provided decklist
    Outputs:
        - rec_land_count: how many lands shuold this deck run? (36 - 43)
        - max_tap_lands: what is the maximum allowable percentage of lands that could enter tapped reasonably?

    Metholodology:
        - This program applies a version of Frank Karsten's formulas for total lands and tapped lands:
            - rec_land_count = round ( 31.42 + ( 3.13 × average_mana_value ) − ( 0.28 × ( nonland_mana_producers + Cantrips + nonland_land_searchers ) ) )
                - I don't really know how to seach for cantrips...
        - The analyzer is held with hopes and dreams, and most of the data I'm basing my math around came from the depths of the internet.
        - That'll probably change at some point, but for now I'm using this data as a benchmark:
            - An average CMC of 2.75 without lands, 10 non-land 0- and 1-drops, a maximum of 33% of the deck's mana base as taplands.
            - maxTapLands = round ( ( max ( 0 , min ( 5% + ( average_mana_value − 2.75 ) × 10 + ( 10 − low_mana_value ) × 1.5 , 33% ) ) ) / 100) × Lands )

    --------------------/ /Land Count Reccommender!\ \--------------------
    """

    print("calculating recommended number of lands...")

    # Variables required for Frank Karsten's formtulas:
    #    - average_mana_value
    #    - nonland_mana_producers (ex: sol ring)
    #    - nonland_land_searchers (ex: cultivate)
    #    - low_mana_value cards (0 or 1 mana value)

    total_cards = 0
    total_mana_value = 0
    for mana_value, count in enumerate(mana_curve):
        total_cards = total_cards + count
        total_mana_value = total_mana_value + (mana_value * count)

    if total_cards > 0:
        average_mana_value = total_mana_value / total_cards
    else:
        print("Error: average mana value is 0 for some reason")
        average_mana_value = 0.0

    print(f"Average mana value: {average_mana_value}")

    nonland_mana_producers = []
    nonland_land_searchers = []
    low_mana_value = []

    for card in non_land_deck_data:

        # check for mana production
        if "produced_mana" in card:
            nonland_mana_producers.append(card)

        # check for searching for lands
        oracle_text = card.get("oracle_text", "").lower()
        if "search your library" in oracle_text and "land" in oracle_text:
            nonland_land_searchers.append(card)

        # check for low mana value
        if card.get("cmc", 0.0) <= 1.0:
            low_mana_value.append(card)

    rec_land_count = round(
        31.42
        + (3.13 * average_mana_value)
        - (0.28 * (len(nonland_mana_producers) + len(nonland_land_searchers)))
    )

    max_tap_lands = math.floor(
        (
            (
                max(
                    0,
                    min(
                        4
                        + (average_mana_value - 2.75) * 10
                        + (15 - len(low_mana_value)) * 1.5,
                        15,
                    ),
                )
            )
            / 100
        )
        * rec_land_count
    )

    # very oversimplified, but basically never run below 36 or above 43*
    # * unless you know weactly what you're doing
    if rec_land_count > 43:
        print(
            f"This program recommends you run 43 lands, with a maximum of {max_tap_lands} tapped lands."
        )
        return 43, max_tap_lands, nonland_mana_producers, nonland_land_searchers
    elif rec_land_count < 36:
        print(
            f"This program recommends you run 36 lands, with a maximum of {max_tap_lands} tapped lands."
        )
        return 36, max_tap_lands, nonland_mana_producers, nonland_land_searchers
    else:
        print(
            f"This program recommends you run {rec_land_count} lands, with a maximum of {max_tap_lands} tapped lands."
        )
        return (
            rec_land_count,
            max_tap_lands,
            nonland_mana_producers,
            nonland_land_searchers,
        )


def land_pricer(
    land_collection,
    available_lands,
    budget,
    all_card_data,
    decklist,
    refresh_scryfall_api_lookups,
    progress_callback=None,
):
    r"""
    --------------------\ \Land Pricer!/ /--------------------
    Inputs:
        - land_collection: all lands we want to manually set price to $0 for (scryfall library)
        - available_lands: all lands that we could reasonably play for color fixing (plain text list)
        - budget: integer (ex: 100)
        - all_card_data: library of scryfall data for all cards in decklist
        - deklist: commander and other cards (imported here just for commander)
    Outputs:
        - usable_lands_priced: library of all usable lands with scryfall data AND an added section: "float_prices"
    Methodology:
        - Request data for each land individually from scryfall
            - ensure all cards are in paper, have already been released, and are the cheapest printing
        - Filter out all lands that are outside the commander's color identity
        - Set all dual lands = $5000, and basics = $0, and all collection lands = $0
    --------------------/ /Land Pricer!\ \--------------------
    """

    cache_file_name = "scryfall_cache.json"

    r"""--------------------\ \SCRYFALL REQUEST/ /--------------------"""
    clean_available_lands = [
        land.strip() for land in available_lands.splitlines() if land.strip() != ""
    ]
    if refresh_scryfall_api_lookups == False:
        print("Loading card data from local cache...")
        try:
            with open(cache_file_name, "r", encoding="utf-8") as f:
                all_fetched_lands = json.load(f)
            print(f"Successfully loaded {len(all_fetched_lands)} cards from cache")
        except FileNotFoundError:
            print(
                f"Cache file '{cache_file_name}' not found. Run with refresh_scryfall_api_lookups=True first."
            )
            return [], []
        except json.JSONDecodeError as e:
            print(
                f"Cache file is corrupted: {e}. Run with refresh_scryfall_api_lookups=True to rebuild it."
            )
            return [], []
    else:
        print(f"Connecting to Scryfall API for lands")
        all_fetched_lands = []
        try:
            # this "user-agent" is accosiated with Blake Allen and his computer in ARM 172L.
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0",
                "Accept": "*/*",
            }

            for i, land_name in enumerate(clean_available_lands, start=1):
                if progress_callback:
                    progress_callback(i, len(clean_available_lands))
                # we need the current date to make sure the card has a valid release date
                today_str = date.today().strftime("%Y-%m-%d")

                search_query = f'!"{land_name}" is:paper -is:digital is:nonfoil has:usd lang:en date<={today_str} -e:sld'

                payload = {
                    "q": search_query,
                    "unique": "prints",  # Look at every single printing of the card
                    "order": "usd",  # Sort them by USD price
                    "dir": "asc",  # Lowest price first
                }

                response = requests.get(
                    "https://api.scryfall.com/cards/search",
                    params=payload,
                    headers=headers,
                )

                if response.status_code == 200:
                    response_data = response.json()

                    if "data" in response_data and len(response_data["data"]) > 0:
                        for next_cheapest_printing in response_data["data"]:
                            prices = next_cheapest_printing.get("prices", {})
                            raw_usd_string = prices.get("usd")
                            raw_eur_string = prices.get("eur")

                            if raw_usd_string is not None:
                                usd_price = float(raw_usd_string)
                                next_cheapest_printing["float_prices"] = usd_price
                                all_fetched_lands.append(next_cheapest_printing)
                                break

                            elif raw_eur_string is not None:
                                # Calculate the conversion and round to 2 decimal places
                                converted_usd = round(float(raw_eur_string) * 1.18, 2)
                                next_cheapest_printing["float_prices"] = converted_usd
                                all_fetched_lands.append(next_cheapest_printing)
                                break
                        else:
                            print(
                                f"Warning: No price found for {land_name}. Continuing without that land."
                            )
                    else:
                        print(
                            f"Warning: No data returned for {land_name}. Continuing without that land."
                        )

                elif response.status_code == 404:
                    print(
                        f"  Warning: Couldn't find '{land_name}' in Scryfall database"
                    )
                else:
                    print(
                        f"  Scryfall Error (Code {response.status_code}) for '{land_name}': {response.text}"
                    )
                # Sleep at the very end of the loop per Scryfall API request rules
                time.sleep(0.1)

        except Exception as e:
            print(f"Connection Error: {e}")
            return [], []

        print(
            f"\nSuccessfully extracted land data from Scryfall for {len(all_fetched_lands)} lands"
        )
        # Save to cache for future use
        with open(cache_file_name, "w", encoding="utf-8") as f:
            json.dump(all_fetched_lands, f, indent=2)
        print(f"Card data saved to '{cache_file_name}'")
    r"""--------------------/ /SCRYFALL REQUEST\ \--------------------"""

    r"""--------------------\ \FILTER INVALID LANDS/ /--------------------"""

    # find color identity of deck via commander(s)
    deck_color_identity = []
    commander_identity = []
    commander_names = decklist["commanders"]
    for card in all_card_data:
        full_name = card.get("name", "")
        front_name = get_card_front_name(card)
        if full_name in commander_names or front_name in commander_names:
            commander_identity = list(set(commander_identity) | set(card.get("color_identity", [])))
            deck_color_identity = list(
                set(deck_color_identity) | set(commander_identity)
            )

    # lands outside commander's color identity are illegal
    legal_lands = []
    for land in all_fetched_lands:
        if set(land.get("color_identity", [])).issubset(set(deck_color_identity)):
            legal_lands.append(land)
    print(f"Found {len(legal_lands)} legal lands in this color identity")

    # clean the library up so that we can reference the prices easier
    # also removes all lands that are worth over half the budget
    cheap_enough_lands = []
    collection_names = {c.get("name") for c in land_collection}
    for land in legal_lands:
        if land.get("name") in collection_names:
            land["float_prices"] = 0
        elif land.get("reserved", False) == True:
            land["float_prices"] = 5000
        if "Basic Land" in land.get("type_line", ""):
            land["float_prices"] = 0

        price = land.get("float_prices")
        if price <= budget / 4:
            cheap_enough_lands.append(land)
        # else:
        # print(f"Price of {land["name"]} is too high to be considered (${land["float_prices"]})")
    print(f"Found {len(cheap_enough_lands)} that don't exceed 25% of the budget")

    r"""--------------------/ /FILTER INVALID LANDS\ \--------------------"""

    return cheap_enough_lands, commander_identity


def land_tagger(lands):
    r"""
    --------------------\ \Land Tagger!/ /--------------------
    Inputs:
        - lands: just a scryfall data set of all lands you want to tag
    Outputs:
        - usable_lands_tagged: add the following data to each card's library (xamples below)
            - land_types = ['plains', 'mountain']
            - is_basic = True/False
            - tap_class = never (tapped), conditional, always
            - is_fetch = True/False
            - fetches_tapped = never, fabled_passage, always
            - can_fetch = ['any_plains', 'any_mountain']
            - mana_condition = "verge" or "tainted"
            - conditional_mana = ["W"]
            - base_mana = ["U"]
                - last 2 conditions specifically for verge lands
    --------------------/ /Land Tagger!\ \--------------------
    """
    tagged_lands = lands

    for card in tagged_lands:
        oracle_text = card.get("oracle_text", "").lower()
        type_line = card.get("type_line", "").lower()
        card["land_types"] = []

        # check if it's basic
        if "basic land" in type_line:
            card["is_basic"] = True
        else:
            card["is_basic"] = False

        # check if it has land types
        if "plains" in type_line:
            card["land_types"].append("plains")
        if "island" in type_line:
            card["land_types"].append("island")
        if "swamp" in type_line:
            card["land_types"].append("swamp")
        if "mountain" in type_line:
            card["land_types"].append("mountain")
        if "forest" in type_line:
            card["land_types"].append("forest")

        # add initial tapped logic
        if "this land enters tapped" not in oracle_text:
            # never etb tapped
            card["tap_class"] = "always_untapped"
        elif "unless" in oracle_text:
            card["tap_class"] = "conditional"
        elif "don't" in oracle_text:
            card["tap_class"] = "conditional"
        else:
            card["tap_class"] = "always_tapped"

        # ------ fetch land logic ------
        card["is_fetch"] = False
        card["fetches_tapped"] = "never"
        card["can_fetch"] = []

        if (
            "search your library for" in oracle_text
            and "put it onto the battlefield" in oracle_text
        ):
            card["is_fetch"] = True

            # temporarily modify the text to isolate "basic" types so they don't trigger the "any" types
            fetch_text = oracle_text.replace("basic plains", "basic_plains")
            fetch_text = fetch_text.replace("basic island", "basic_island")
            fetch_text = fetch_text.replace("basic swamp", "basic_swamp")
            fetch_text = fetch_text.replace("basic mountain", "basic_mountain")
            fetch_text = fetch_text.replace("basic forest", "basic_forest")

            # basic fetches (evolving wilds)
            if "basic land" in fetch_text:
                card["can_fetch"].append("any_basic")

            # MH3 landscapes OR Alara panoramas
            elif (
                "basic_plains" in fetch_text
                or "basic_island" in fetch_text
                or "basic_swamp" in fetch_text
                or "basic_mountain" in fetch_text
                or "basic_forest" in fetch_text
            ):
                if "plains" in fetch_text:
                    card["can_fetch"].append("basic_plains")
                if "island" in fetch_text:
                    card["can_fetch"].append("basic_island")
                if "swamp" in fetch_text:
                    card["can_fetch"].append("basic_swamp")
                if "mountain" in fetch_text:
                    card["can_fetch"].append("basic_mountain")
                if "forest" in fetch_text:
                    card["can_fetch"].append("basic_forest")

            # fancy untpped fetches (or slow fetches)
            elif (
                "plains" in fetch_text
                or "island" in fetch_text
                or "swamp" in fetch_text
                or "mountain" in fetch_text
                or "forest" in fetch_text
            ):
                if "plains" in fetch_text:
                    card["can_fetch"].append("any_plains")
                if "island" in fetch_text:
                    card["can_fetch"].append("any_island")
                if "swamp" in fetch_text:
                    card["can_fetch"].append("any_swamp")
                if "mountain" in fetch_text:
                    card["can_fetch"].append("any_mountain")
                if "forest" in fetch_text:
                    card["can_fetch"].append("any_forest")

            # does the fetched land enter tapped?
            if "put it onto the battlefield tapped" in oracle_text:
                if "untap that land" in oracle_text or "untap it" in oracle_text:
                    card["fetches_tapped"] = "fabled_passage"
                else:
                    card["fetches_tapped"] = "always"
            else:
                card["fetches_tapped"] = "never"

        # ------ tap classes ------
        # possible tap classes: never, always, fast, slow, check, tango, did_not_find
        if card["tap_class"] == "conditional":

            # shock lands (let's be real, these are just always untapped if you need them to be)
            if "pay 2 life" in oracle_text:
                card["tap_class"] = "always_untapped"

            # battlebond lands (also effectivly always untapped)
            elif "you have two or more opponents" in oracle_text:
                card["tap_class"] = "always_untapped"

            # fast lands
            elif (
                "two or fewer other lands" in oracle_text
                or "first, second, or third turn of the game" in oracle_text
            ):
                card["tap_class"] = "fast"

            # slow lands
            elif "two or more other lands" in oracle_text:
                card["tap_class"] = "slow"

            # tango lands
            elif "you control two or more basic lands" in oracle_text:
                card["tap_class"] = "tango"

            # check lands
            elif "you control" in oracle_text and "or" in oracle_text:
                card["tap_class"] = "check"

            # reveal lands (mathematically the same as a check land)
            elif "you may reveal" in oracle_text:
                card["tap_class"] = "check"

            # for anything I forgot, assume it's always tapped
            else:
                card["tap_class"] = "did_not_find"

        card["mana_condition"] = "none"
        card["base_mana"] = []
        card["conditional_mana"] = []

        produced = card.get("produced_mana", [])

        # verge lands
        if "activate only if you control a" in oracle_text and (
            "or a" in oracle_text or "or an" in oracle_text
        ):
            card["mana_condition"] = "verge"

            # Scryfall formats Verges with a line break.
            # line 1: {t}: add {b}.
            # line 2: {t}: add {r}. activate only if...
            oracle_lines = oracle_text.split("\n")

            for line in oracle_lines:
                if "activate only if" in line:
                    # conditional line = conditional_mana
                    for c in produced:
                        if f"{{{c.lower()}}}" in line:
                            card["conditional_mana"].append(c)
                else:
                    # unconditional line = base_mana
                    for c in produced:
                        if f"{{{c.lower()}}}" in line:
                            card["base_mana"].append(c)

        # tainted lands
        elif "activate only if you control a swamp" in oracle_text:
            card["mana_condition"] = "tainted"

            # all tainted lands tap for colorless
            card["base_mana"] = ["C"]

            # all others are conditional
            for c in produced:
                if c != "C":
                    card["conditional_mana"].append(c)

        # filter lands (not signet lands)
        elif any(f"{c1}/{c2}" in oracle_text for c1 in "wubrg" for c2 in "wubrg"):
            card["mana_condition"] = "filter"
            # filter lands produce all colors listed in produced_mana, but conditionally
            card["base_mana"] = ["C"]
            card["conditional_mana"] = (
                produced  # all production is conditional on having colored mana
            )

        else:
            # if it's not conditional, all mana is base mana
            card["base_mana"] = produced

        # PAIN SCALE
        # Damage is close to irrelevant but not entirly irrelevent
        # This calculates how much damage a land is likely to deal you over the course of an 8 turn game
        turn_checked = 8  # completly arbitrary

        # normal pain lands (battlefield forge)
        if "this land deals 1 damage to you." in oracle_text:
            card["pain_level"] = (turn_checked / 2) * 0.5

        # extra pain lands (damage every time)
        elif ", pay 1 life: add" in oracle_text:
            card["pain_level"] = (turn_checked / 2) * 1
        elif (
            "whenever this land becomes tapped, it deals 1 damage to you" in oracle_text
        ):
            card["pain_level"] = (turn_checked / 2) * 1

        # one off damage (shocks, fetches, etc)
        elif (
            "as this land enters, you may pay 2 life. if you don’t, it enters tapped."
            in oracle_text
        ):
            card["pain_level"] = 2
        elif ", pay 1 life, sacrifice this land:" in oracle_text:
            card["pain_level"] = 1

        # tarnished citadel
        elif "3 damage to you" in oracle_text:
            card["pain_level"] = (turn_checked / 2) * 3

    print(f"Successfully tagged {len(tagged_lands)} lands")

    return tagged_lands


def will_i_draw_this(deck_size, total_hits, cards_seen, required_hits):
    """Calculates the probability of drawing at least 'required_hits' after seeing 'cards_seen'."""
    # If the deck doesn't even have enough hits, the probability is 0
    if total_hits < required_hits:
        return 0.0

    prob_zero = (
        math.comb(total_hits, 0) * math.comb(deck_size - total_hits, cards_seen - 0)
    ) / math.comb(deck_size, cards_seen)

    if required_hits == 1:
        return 1.0 - prob_zero

    elif required_hits == 2:
        prob_one = (
            math.comb(total_hits, 1) * math.comb(deck_size - total_hits, cards_seen - 1)
        ) / math.comb(deck_size, cards_seen)
        return 1.0 - prob_zero - prob_one

    elif required_hits == 3:
        prob_one = (
            math.comb(total_hits, 1) * math.comb(deck_size - total_hits, cards_seen - 1)
        ) / math.comb(deck_size, cards_seen)
        prob_two = (
            math.comb(total_hits, 2) * math.comb(deck_size - total_hits, cards_seen - 2)
        ) / math.comb(deck_size, cards_seen)
        return 1.0 - prob_zero - prob_one - prob_two

    return 0.0


def tango_probability_untapped(candidate_mana_base, deck_size=99, turn_played=4):
    # On turn 3 on the play, you have seen 7 (opening) + 2 (draws) = 9 cards
    cards_seen = 7 + (turn_played - 1)

    # Count how many basic lands are currently in this test list
    basic_count = sum(1 for land in candidate_mana_base if land.get("is_basic") == True)

    # We need 2 basic lands for a Tango land to enter untapped
    return will_i_draw_this(deck_size, basic_count, cards_seen, required_hits=2)


def check_probability_untapped(
    conditional_land, candidate_mana_base, deck_size=99, turn_played=2
):
    # We assume turn 3 for all these since it's a good mid point
    cards_seen = 7 + (turn_played - 1)
    oracle = conditional_land.get("oracle_text", "").lower()

    # what color combo is this check land
    required_types = []
    for basic_type in ["plains", "island", "swamp", "mountain", "forest"]:
        if basic_type in oracle:
            required_types.append(basic_type)

    # how many lands in the land list have one or both of these types
    turn_ons = 0
    for land in candidate_mana_base:

        land_types = land.get("land_types", [])
        is_hit = False
        for req_type in required_types:
            if req_type in land_types:
                is_hit = True
                break

        if is_hit == True:
            turn_ons += 1

    # we only need 1 for it to enter untapped
    return will_i_draw_this(deck_size, turn_ons, cards_seen, required_hits=1)


def verge_probability_color(
    conditional_land, candidate_mana_base, deck_size=99, turn_played=3
):
    # Having it online by turn 3 seems like a good average
    cards_seen = 7 + (turn_played - 1)

    required_types = []  # used for tainted/verge (land type based)
    required_colors = []  # used for filter lands (produced mana based)

    if conditional_land["mana_condition"] == "tainted":
        required_types.append("swamp")

    elif conditional_land["mana_condition"] == "verge":
        oracle = conditional_land.get("oracle_text", "").lower()
        for basic_type in ["plains", "island", "swamp", "mountain", "forest"]:
            if basic_type in oracle:
                required_types.append(basic_type)

    elif conditional_land["mana_condition"] == "filter":
        # Filter lands need another land already in play that produces
        # at least one of the same colors this filter land can produce.
        # We use conditional_mana since that holds all the colors it can filter.
        required_colors = conditional_land.get("conditional_mana", [])

    # Count the "turn ons" in the candidate mana base
    turn_ons = 0
    for land in candidate_mana_base:

        # Don't count the filter land itself as its own turn-on
        if land.get("name") == conditional_land.get("name"):
            continue

        is_hit = False

        if required_types:
            # Tainted / verge path: check land types as before
            land_types = land.get("land_types", [])
            for req_type in required_types:
                if req_type in land_types:
                    is_hit = True
                    break

        elif required_colors:
            # Filter land path: check if this land produces any of the needed colors
            produced = land.get("produced_mana", [])
            for req_color in required_colors:
                if req_color in produced:
                    is_hit = True
                    break

        if is_hit:
            turn_ons += 1

    return will_i_draw_this(deck_size, turn_ons, cards_seen, required_hits=1)


def generate_random_mana_base(non_basics, basics, land_count, budget):
    """Following Restrictions: Exactly 0 or 1 of each non-basic land, any number of each bacic"""

    if not basics and land_count > len(non_basics):
        raise ValueError("No basics provided? Something went wrong")

    max_possible_non_basics = min(land_count, len(non_basics))
    # literally just random lmao
    num_non_basics_to_use = random.randint(0, max_possible_non_basics)
    num_basics_needed = land_count - num_non_basics_to_use

    chosen_non_basics = random.sample(non_basics, num_non_basics_to_use)

    if num_basics_needed > 0:
        chosen_basics = random.choices(basics, k=num_basics_needed)
    else:
        chosen_basics = []

    candidate_mana_base = chosen_non_basics + chosen_basics

    ## make sure the canddate mana base isn't above budget
    total_cost = sum(land.get("float_prices", 0.0) for land in candidate_mana_base)

    while total_cost > budget:
        # Find the single most expensive non-basic land currently in the mana base
        most_expensive = max(
            (land for land in candidate_mana_base if not land.get("is_basic", False)),
            key=lambda land: land.get("float_prices", 0.0),
            default=None,
        )

        # If there are no non-basics left to swap out, we can't reduce cost further
        # (this would mean basics themselves are somehow over budget, which shouldn't happen)
        if most_expensive is None:
            break

        # Swap it out for a random basic (always $0)
        candidate_mana_base.remove(most_expensive)
        candidate_mana_base.append(random.choice(basics))

        # Recalculate total cost after the swap
        total_cost = sum(land.get("float_prices", 0.0) for land in candidate_mana_base)
    return candidate_mana_base


def mana_pip_analysis(candidate_mana_base, nonland_land_searchers):
    r"""
    --------------------\ \Pip Analysis!/ /--------------------
    Inputs:
        - candidate_mana_base: the example mana base we are counting sources of
        - nonland_mana_producers: all non-land cards in decklist that produce mana
        - nonland_land_searchers: all non-alnd cards that tutor lands (into play or into hand, for fixing it doesn't matter)
    Outputs:
        - color_sources = {"W": 0, "U": 0, "B": 0, "R": 0, "G": 0, "C": 0} but with the actual numbers
            - not nesisarily integers, some of these are probabilities
        - untapped_color_sources = same as actual_sources, but each land has it multiplied by it's tap probability added in the tap_lands_checker function
    --------------------/ /Pip Analysis!\ \--------------------
    """

    r"""--------------------\ \SET UP/ /--------------------"""

    # mana_pips is ordered: (W, U, B, R, G, C)

    # We use a dictionary to keep track of how many sources of each color we have
    color_sources = {"W": 0, "U": 0, "B": 0, "R": 0, "G": 0, "C": 0}
    untapped_color_sources = {"W": 0, "U": 0, "B": 0, "R": 0, "G": 0, "C": 0}

    # check what basics are in the deck (for fetch logic and non_land_fetch logic)
    deck_has_basic_plains = False
    deck_has_basic_island = False
    deck_has_basic_swamp = False
    deck_has_basic_mountain = False
    deck_has_basic_forest = False

    for land in candidate_mana_base:
        if land["is_basic"] == True:
            if "plains" in land.get("land_types", []):
                deck_has_basic_plains = True
            if "island" in land.get("land_types", []):
                deck_has_basic_island = True
            if "swamp" in land.get("land_types", []):
                deck_has_basic_swamp = True
            if "mountain" in land.get("land_types", []):
                deck_has_basic_mountain = True
            if "forest" in land.get("land_types", []):
                deck_has_basic_forest = True

    fetch_land_map = {
        "any_plains": "plains",
        "any_island": "island",
        "any_swamp": "swamp",
        "any_mountain": "mountain",
        "any_forest": "forest",
    }
    basic_fetch_map = {
        "basic_plains": ("deck_has_basic_plains", "W"),
        "basic_island": ("deck_has_basic_island", "U"),
        "basic_swamp": ("deck_has_basic_swamp", "B"),
        "basic_mountain": ("deck_has_basic_mountain", "R"),
        "basic_forest": ("deck_has_basic_forest", "G"),
    }
    basic_flags = {
        "deck_has_basic_plains": deck_has_basic_plains,
        "deck_has_basic_island": deck_has_basic_island,
        "deck_has_basic_swamp": deck_has_basic_swamp,
        "deck_has_basic_mountain": deck_has_basic_mountain,
        "deck_has_basic_forest": deck_has_basic_forest,
    }

    r"""--------------------/ /SET UP\ \--------------------"""

    r"""--------------------\ \FIND MANA SOURCES FROM LANDS/ /--------------------"""

    ## this is the finding all sources portion
    for land in candidate_mana_base:
        # tap_lands_checker should have already set this field on every land
        #    - default to 0 (treat as always tapped) if missing
        untap_probability = land.get("untapped_probability", 0)

        # non fetch, non verge lands are simple
        if land["mana_condition"] in ("tainted", "verge"):
            # always add the defualt case of the land as a whole number
            for c in land.get("base_mana", []):
                color_sources[c] += 1
                untapped_color_sources[c] += 1 * untap_probability

            # calculate the probability of the conditional mana turning on
            probability_on = verge_probability_color(land, candidate_mana_base)
            for c in land.get("conditional_mana", []):
                color_sources[c] += probability_on
                untapped_color_sources[c] += probability_on * untap_probability
        elif land["mana_condition"] == "filter":
            probability_on = verge_probability_color(land, candidate_mana_base)
            for c in land.get("conditional_mana", []):
                color_sources[c] += probability_on
                untapped_color_sources[c] += probability_on * untap_probability
        else:
            produced = land.get("produced_mana", [])
            for c in produced:
                color_sources[c] += 1
                untapped_color_sources[c] += 1 * untap_probability

        # possible 'can_fetch' classes: any_basic, any_plains, basic_plains, etc. for all 5 land types
        if land.get("is_fetch") == True:
            can_fetch = land.get("can_fetch", [])
            fetches_untapped = {"W": 0, "U": 0, "B": 0, "R": 0, "G": 0}

            # use a set to avoid double-counting colors
            fetchable_colors = set()

            # logic for just basic fetches (ex:evolving wilds, MH3 landscapes, etc)
            for fetch_key, (flag_name, color) in basic_fetch_map.items():
                if any(
                    fetch_key in target or "any_basic" in target for target in can_fetch
                ):
                    if basic_flags[flag_name]:
                        fetchable_colors.add(color)
                        fetches_untapped[color] = untap_probability

            # logic for non-basic fetches (more complex)
            for fetch_target, land_type in fetch_land_map.items():
                if any(fetch_target in target for target in can_fetch):
                    for fetchable_land in candidate_mana_base:
                        if land_type in fetchable_land.get("land_types", []):
                            for c in fetchable_land.get("produced_mana", []):
                                fetchable_colors.add(c)
                                if (
                                    fetchable_land.get("untapped_probability", 0) == 1
                                    and untap_probability == 1
                                ):
                                    fetches_untapped[c] = 1

            # we finally have all colors this land can find!
            for c in fetchable_colors:
                color_sources[c] += 1

            for c in fetches_untapped:
                untapped_color_sources[c] += fetches_untapped[c]

        ## --- debugging ---
        # rounded_sources         = {k: round(v, 2) for k, v in color_sources.items()}
        # rounded_untapped        = {k: round(v, 2) for k, v in untapped_color_sources.items()}
        # print(f"{land['name']} was checked. It has updated color_sources to {rounded_sources} and untapped_color_sources to {rounded_untapped}")

    r"""--------------------/ /FIND MANA SOURCES FROM LANDS\ \--------------------"""

    r"""--------------------\ \FIND MANA SOURCES FROM NON-LANDS/ /--------------------"""
    ## this is for the non_land_searchers and other mana sources
    for searcher in nonland_land_searchers:
        oracle_text = searcher.get("oracle_text", "").lower()
        if "basic land" in oracle_text:
            if deck_has_basic_plains == True:
                color_sources["W"] += 1
            if deck_has_basic_island == True:
                color_sources["U"] += 1
            if deck_has_basic_swamp == True:
                color_sources["B"] += 1
            if deck_has_basic_mountain == True:
                color_sources["R"] += 1
            if deck_has_basic_forest == True:
                color_sources["G"] += 1
        # print(f"{searcher['name']} was checked. It has updated color_sources to {color_sources} and untapped_color_sources to {untapped_color_sources}")

    r"""--------------------/ /FIND MANA SOURCES FROM NON-LANDS\ \--------------------"""

    return color_sources, untapped_color_sources


def tap_lands_checker(candidate_mana_base, commander_turn):
    # possible tap classes: never_tapped, always, fast, slow, check, tango, did_not_find

    # this function adds a field to each card in the candidate mana base
    # probability that the land will enter UNTAPPED (1 = always untapped)

    total_tapped_lands = 0

    for land in candidate_mana_base:

        tap_class = land.get("tap_class", "")

        if tap_class == "always_tapped":
            land["untapped_probability"] = 0
        elif tap_class == "always_untapped":
            if land["is_fetch"] == True:
                if land["fetches_tapped"] == "always":
                    land["untapped_probability"] = 0
                elif land["fetches_tapped"] == "fabled_passage":
                    land["untapped_probability"] = min(4 / min(commander_turn, 7), 1)
                else:
                    land["untapped_probability"] = 1
            else:
                land["untapped_probability"] = 1
        elif tap_class == "fast":
            # most decks want to hit their land drops untapped until turn 7 or until they play their expensive commander?
            # shakey assumption lol
            land["untapped_probability"] = 3 / max(commander_turn, 5)
        elif tap_class == "slow":
            land["untapped_probability"] = (max(commander_turn, 5) - 3) / max(
                commander_turn, 5
            )
        elif tap_class == "check":
            land["untapped_probability"] = check_probability_untapped(
                land, candidate_mana_base
            )
        elif tap_class == "tango":
            land["untapped_probability"] = tango_probability_untapped(
                candidate_mana_base
            )
        else:
            # if all else fails, assume land is tapped
            print(f"Warning: could not identify tap_class for {land}")
            land["untapped_probability"] = 0

        total_tapped_lands += 1 - land["untapped_probability"]

    return candidate_mana_base, total_tapped_lands


def curve_evaluation(
    candidate_mana_base,
    total_tapped_lands,
    mana_curve,
    commander_importance,
    other_restrictions,
    commander_turn,
    max_tapped_lands,
):
    r"""
    --------------------\ \Curve Evaluation!/ /--------------------
    Inputs:
        - candidate_mana_base: the example mana base we are counting sources of
        - total_tapped_lands: total number of tapped lands (some are fractional)
        - mana_curve: [#0 drops, #1 drops, etc.. to max mana value of deck]
        - commander_importance:     0: never cast, 1: Just another card, 2: Extra weight, 3: A lot of extra weight
        - other_restrictions: "unspecified" or [turn_desired, color] (ex: [2, G])
        - commander_turn: integer 0 - 8
        - max_tapped_lands: from Frank Karsten's formula
    Outputs:
        - curve_out_score: from 0-1, 0 = worst possible, 1 = perfect
    Wights to tune:
        - multipliers in "combined_penalty" calculations
        - change 9 to something else in "commander_severity" and "restriction_severity" calculations
    --------------------/ /Curve Evaluation!\ \--------------------
    """
    restriction_penalty = 0.0
    total_lands = len(candidate_mana_base)

    # penalty for tap lands above Frank Karsten's formula rec.
    # ex: 5 over max tapped land in a 35-land base = 5/35 = 0.14 penalty
    if total_tapped_lands <= max_tapped_lands:
        penalty = 0
    else:
        penalty = (total_tapped_lands - max_tapped_lands) / total_lands
        penalty = max(0, min(1, penalty))

    # impact of a tap land is more with more low mana spells
    # Result is a 0 - 1 multiplier:
    #   1 = the whole deck is 1-3 drops (maximally punished by tapped lands)
    #   0 = no low-cost spells at all (barely affected by tapped lands)

    total_nonland_cards = sum(mana_curve)
    if total_nonland_cards > 0:
        # extra code in case the curve stops at 2 (Feather lol)
        one_drops = mana_curve[1] if len(mana_curve) > 1 else 0
        two_drops = mana_curve[2] if len(mana_curve) > 2 else 0
        three_drops = mana_curve[3] if len(mana_curve) > 3 else 0

        low_drop_count = one_drops + two_drops + three_drops
        tempo_sensitivity = low_drop_count / total_nonland_cards
    else:
        print("Somehow, your deck has no mana curve")
        tempo_sensitivity = 0.5

    # impact of a tap land is more with lower mana commander
    # higher importance commander makes that impact more impactful
    #   ex: turn 1 → urgency = 0.89, turn 7 → urgency = 0.22
    commander_severity = 1 - ((max(1, min(commander_turn, 8))) / 9)

    if commander_importance == 0:
        importance_weight = 0
    elif commander_importance == 1:
        importance_weight = 0.5
    elif commander_importance == 2:
        importance_weight = 1
    else:
        importance_weight = 1.5

    commander_pressure = min(commander_severity * importance_weight, 1)

    # apply wights for the other conditions provided (ex: i want 2 G on turn 2 every game)
    if other_restrictions != "unspecified":
        restriction_turn = other_restrictions[0]  # e.g. turn 2

        # Map restriction_turn to severity on the same 0-1 scale as commander_urgency
        restriction_severity = 1.0 - (max(1, min(restriction_turn, 8)) / 9.0)

        # Only apply a penalty if we're already over the tap land budget
        restriction_penalty = restriction_severity * penalty

    combined_penalty = (
        (penalty * 0.60) + (commander_pressure * 0.30) + (restriction_penalty * 0.10)
    ) * tempo_sensitivity

    # penalty = how bad, score = how good
    curve_out_score = max(0.0, min(1.0, 1.0 - combined_penalty))

    return curve_out_score


def color_fixing_evaluation(
    commander_identity,
    candidate_mana_base,
    untapped_color_sources,
    color_sources,
    mana_pips,
    commander_importance,
    other_restrictions,
    commander_turn,
):
    r"""
    --------------------\ \Color Fixing Evaluation!/ /--------------------
    Inputs:
        - candidate_mana_base: list of land dicts, each with untapped_probability set
        - color_sources: {"W": float, "U": float, ...} from mana_pip_analysis
        - mana_pips: [W_total, U_total, B_total, R_total, G_total, C_total]
        - commander_importance: 0 (never cast) to 3 (critical)
        - other_restrictions: "unspecified" or [turn_desired, color] e.g. [2, "G"]
        - commander_turn: integer 0-8, turn we want to cast commander
    Outputs:
        - color_fixing_score: float from 0.0 to 1.0

    Methodology:
        - For each color the deck actually needs, we calculate two things:
            - How many UNTAPPED sources of that color will we likely have drawn?
            - How many TOTAL sources (including tapped) will we likely have drawn?
        - We then use the hypergeometric calculator to find the probability of having enough sources by the turn we need them, and blend untapped + total together.
        - Colors with more pips, or needed earlier, are weighted more heavily.

        -  TUNABLE WEIGHTS: (there's a lot in this one)
            - tapp/untap weights (60/40 in part 3)
            - importance_boost values in part 4
    --------------------/ /Color Fixing Evaluation!\ \--------------------
    """

    # for indexing later, just all the colors in the order they appear for "mana_pips"
    color_keys = ["W", "U", "B", "R", "G", "C"]

    # -------------------------------------------------------------------------
    # STEP 1: DETERMINE PIP WEIGHTS
    # Instead of bucketing into 1/2/3 required hits, we calculate each color's
    # proportional share of total colored pips. This is the "fair share" target.
    # Example: 28R and 20W out of 48 total → R gets 0.583, W gets 0.417
    # This fraction is stored and used in Step 3 below to replace required_hits.
    # -------------------------------------------------------------------------
    total_colored_pips = sum(
        mana_pips[i] for i in range(5)
    )  # indices 0-4 are W/U/B/R/G, skip C at index 5

    pip_fractions = {}  # {color: fraction of total colored pips}
    for i, color in enumerate(color_keys[:5]):  # skip C
        if mana_pips[i] > 0 and total_colored_pips > 0:
            pip_fractions[color] = mana_pips[i] / total_colored_pips

    # -------------------------------------------------------------------------
    # STEP 2: DETERMINE TARGET TURN PER COLOR
    #
    # For each color, what is the earliest turn we absolutely need it?
    #
    # Default: use commander_turn as a general baseline.
    # If other_restrictions specifies a color and turn, that overrides
    # the baseline for that specific color (since it's a harder constraint).
    # -------------------------------------------------------------------------
    color_target_turns = {}  # {color: turn}

    for color in color_keys:
        if mana_pips[color_keys.index(color)] > 0:
            color_target_turns[color] = commander_turn  # default for all needed colors

    # Override with the explicit restriction if one was given
    if other_restrictions != "unspecified":
        restriction_turn = other_restrictions[0]
        restriction_color = other_restrictions[1]
        # Only apply if the color is actually in our deck
        if restriction_color in color_target_turns:
            # Take the EARLIER of the two turns (harder constraint wins)
            color_target_turns[restriction_color] = min(
                color_target_turns[restriction_color], restriction_turn
            )

    # -------------------------------------------------------------------------
    # STEP 3: CALCULATE PROBABILITY PER COLOR
    #
    # For each color the deck needs, we calculate TWO probabilities:
    #
    #   A) Untapped probability: chance of drawing enough UNTAPPED sources
    #      by the target turn. This is the stricter, more meaningful number.
    #      A source that enters tapped can't help you cast a spell that turn.
    #
    #   B) Total probability: chance of drawing enough sources of any kind.
    #      This matters because tapped sources can contribute mana on LATER turns,
    #      and the target turn is usually a "by when" not an "exactly when".
    #
    # We blend these 60/40 (untapped/total), because:
    #   - Having untapped mana when you need it is the primary concern
    #   - But total source count still matters for future turns and redundancy
    # -------------------------------------------------------------------------
    deck_size = 99

    color_probabilities = {}  # {color: blended_probability}

    for color in color_keys:
        pip_count = mana_pips[color_keys.index(color)]

        if pip_count == 0:
            continue

        target_turn = color_target_turns[color]
        # cards seen = opening hand + draws before the turn we need the mana
        cards_seen = 7 + max(0, target_turn - 1)

        pip_fraction = pip_fractions.get(color, 0)

        # What is the probability of drawing at least 1 untapped source by target_turn?
        # Scaled by pip_fraction so colors with more pips need proportionally more sources.
        # Example: R is 58% of pips, so we ask "do I have 0.583 * 99 ≈ 58 hits worth of R sources?"
        # In practice total_hits will be much smaller than that, which naturally penalizes
        # mana bases that don't have enough sources — exactly what we want.
        scaled_hits_untapped = (
            round(untapped_color_sources[color] / pip_fraction)
            if pip_fraction > 0
            else 0
        )
        scaled_hits_total = (
            round(color_sources[color] / pip_fraction) if pip_fraction > 0 else 0
        )

        prob_untapped = will_i_draw_this(
            deck_size=deck_size,
            total_hits=min(scaled_hits_untapped, deck_size),  # clamp to deck size
            cards_seen=cards_seen,
            required_hits=2,
        )
        prob_total = will_i_draw_this(
            deck_size=deck_size,
            total_hits=min(scaled_hits_total, deck_size),
            cards_seen=cards_seen,
            required_hits=2,
        )

        blended_prob = (prob_untapped * 0.60) + (prob_total * 0.40)
        color_probabilities[color] = blended_prob

    # -------------------------------------------------------------------------
    # STEP 4: WEIGHT PROBABILITIES BY COLOR IMPORTANCE
    #
    # Not all colors are equally important. A color with 20 pips is much more
    # critical to get right than a color with 2 pips (a light splash).
    #
    # We use pip count as the base weight, then apply additional weight for:
    #   - Commander importance: if the commander needs this color, it matters more
    #     (we don't know which colors are in the commander cost here, so we apply
    #      a flat boost based on commander_importance as a general signal)
    #   - Restriction turn: a color needed on turn 2 is harder to satisfy and
    #     therefore more important to weight highly in the final score
    # -------------------------------------------------------------------------
    importance_boost = {0: 0.0, 1: 0.0, 2: 0.15, 3: 0.30}
    commander_boost = importance_boost.get(commander_importance, 0.0)

    weighted_sum = 0.0
    total_weight = 0.0

    for color in color_keys:
        pip_count = mana_pips[color_keys.index(color)]

        if pip_count == 0 or color not in color_probabilities:
            continue

        # Start with raw pip count as weight (more pips = color matters more)
        weight = float(pip_count)

        # Apply commander importance as a flat percentage boost to all active colors
        # (since the commander generally rewards having all needed colors online)
        weight *= 1.0 + commander_boost

        # Extra boost if this specific color has a tighter restriction turn
        if other_restrictions != "unspecified":
            if other_restrictions[1] == color:
                # Earlier restriction turn = larger bonus weight
                # Turn 1 restriction → +50% weight. Turn 8 → +6% weight.
                restriction_turn = other_restrictions[0]
                restriction_weight_bonus = (9 - restriction_turn) / 16.0  # max ~0.5
                weight *= 1.0 + restriction_weight_bonus

        weighted_sum += color_probabilities[color] * weight
        total_weight += weight

    # final score is a shrimple weighted average of all color probabilities.
    #   - 0.0 to 1.0: 1.0 means every needed color is perfectly covered.
    if total_weight == 0:
        # congrts on mono brown, perfect score
        return 1.0

    color_fixing_score = weighted_sum / total_weight

    ## OPTIMIZE FOR TOTAL PIPS TOO

    total_lands = len(candidate_mana_base)
    maximum_total_pips = total_lands * len(commander_identity)

    total_pips = 0
    for c in commander_identity:
        total_pips += color_sources[c]

    total_pips_score = total_pips / maximum_total_pips

    color_fixing_score = color_fixing_score * 0.95 + total_pips_score * 0.05

    # floating point arithmetic can drift very slightly outside [0, 1]
    color_fixing_score = max(0.0, min(1.0, color_fixing_score))

    return color_fixing_score


def miscilaneous_penalty_evaluation(candidate_mana_base, commander_identity):
    r"""
    --------------------\ \Penalty Evaluation!/ /--------------------
    Inputs:
        - candidate_mana_base: list of land dicts, each with untapped_probability set
        -
    Outputs:
        - penalty: float from 0.0 to 1.0

    Methodology:
        - check for how much damage this mana base will deal you
        - check for "less desirable" lands (signet lands, pathways, forbidden ochard)
        - check for utility in the lands (ex: cycling, cracking for cards, plaza of heros, horizon of progress)
        - check for at least 1 basic of each type
    --------------------/ /Penalty Evaluation!\ \--------------------
    """

    allawable_damage = 0.20

    ## ------ dammage ------ ##
    total_damage = 0
    for land in candidate_mana_base:
        total_damage += land.get("pain_level", 0.0)

    if not candidate_mana_base:
        print("somehow your mana base is empty")
        return 0
    average_damage = total_damage / len(candidate_mana_base)

    damage_penalty = average_damage - allawable_damage

    damage_penalty = damage_penalty / 10

    # clamp between 0 and 1 in case of error
    damage_penalty = min(1.0, max(0.0, damage_penalty))

    ## ------ basics ------ ##
    # check what basics are in the deck (for fetch logic and non_land_fetch logic)
    deck_has_basic_plains = False
    deck_has_basic_island = False
    deck_has_basic_swamp = False
    deck_has_basic_mountain = False
    deck_has_basic_forest = False
    basics_count = 0
    for land in candidate_mana_base:
        if land["is_basic"] == True:
            if "plains" in land.get("land_types", []):
                deck_has_basic_plains = True
            if "island" in land.get("land_types", []):
                deck_has_basic_island = True
            if "swamp" in land.get("land_types", []):
                deck_has_basic_swamp = True
            if "mountain" in land.get("land_types", []):
                deck_has_basic_mountain = True
            if "forest" in land.get("land_types", []):
                deck_has_basic_forest = True
            basics_count += 1

    basic_flags = {
        "W": deck_has_basic_plains,
        "U": deck_has_basic_island,
        "B": deck_has_basic_swamp,
        "R": deck_has_basic_mountain,
        "G": deck_has_basic_forest,
    }

    basics_penalty = 0
    for c in commander_identity:
        if not basic_flags[c]:
            basics_penalty += 1 / len(commander_identity)
    if basics_count <= 5:
        basics_penalty += 0.5

    basics_penalty = basics_penalty / 100

    basics_penalty = min(1.0, max(0.0, basics_penalty))

    ## ------ undesirable ------ ##
    deck_lands_penalty = 0
    for land in candidate_mana_base:
        this_land_penalty = 0
        oracle_text = land.get("oracle_text", "").lower()

        # signet lands (not filter lands)
        if any(
            f"add {{{c1}}}{{{c2}}}" in oracle_text for c1 in "wubrg" for c2 in "wubrg"
        ):
            if land.get("mana_condition", "") != "filter":
                this_land_penalty += 1

        # pathways
        if land.get("card_faces"):
            this_land_penalty += 1

        # forbidden orchard
        if "target opponent creates a 1/1" in oracle_text:
            this_land_penalty += 2

        deck_lands_penalty += this_land_penalty

    if deck_lands_penalty >= 5:
        deck_lands_penalty = deck_lands_penalty / 100
    else:
        deck_lands_penalty = deck_lands_penalty / 1000

    penalty = deck_lands_penalty + (basics_penalty + damage_penalty) / 2

    penalty = min(1.0, max(0.0, penalty))

    return penalty


def selection_algorithm(
    tagged_lands,
    mana_curve,
    mana_pips,
    commander_importance,
    commander_turn,
    other_restrictions,
    final_land_count,
    max_tapped_lands,
    nonland_land_searchers,
    budget,
    commander_identity,
):
    r"""
    --------------------\ \OPTIMIZATION ALGORITHM!/ /--------------------
    Inputs:
        - tagged_lands: Scryfall library of all lands we could play in the deck (including basics) and their prices. Used indecies:
            - "produced_mana" = Ex: ["C", "W", "R"]
            - "type_line" = Ex: "Land" or "Basic Land - Plains" or "Land // Land" or "Legendary Land" or "Enchantment // Land"
            - "float_prices" = integer number rounded to 2 decimal places (ex: 26.82) in USD
                - all basic lands are $0
                - all lands in the "collection" are marked $0
                - all OG dual lands will only be included if the budget is set to an effectivly infinite number
            - "oracle" = all rules text on the card
            - "land_types" = a list of all basic lands types on the card
            - "is_basic" = True/False
            - "is_fetch" = True/False
            - "tap_class" = never, always, fast, slow, check, tango, reveal
            - "fetches_tapped" = never, fabled_passage, always
            - "can_fetch" = any_basic, any_plains, basic_plains, etc.
        - mana_curve: [#0 drops, #1 drops, etc.. to max mana value of deck]
        - mana_pips = ([#: W pips], [#: U pips], [#: B pips], [#: R pips], [#: G pips], [#: C pips])
        - commander_importance: 0 - 3 (0 = never cast, 3 = always cast)
        - commander_turn: 0 - 8 (what turn do I want to cast my commander)
        - other_restrictions[0]: turn you need a certain color by (treat like a commander importance 2)
        - final_land_count: integer number of lands we will run
        - max_tap_lands: the maximum number of tapped lands this program will allow
            - given the budget restrictions, this can be altered
        - nonland_land_searchers: scryfall data of all non-land cards that search for lands (almost always basic)
    Outputs:
        - final_mana_base_data: scryfall data of all cards in list
        - final_mana_base_list: list of all lands in the mana base with quantities, formatted for export to Moxfield or other as plain text

    Genetic Algorithm Methodology
        - POPULATION: Create a list of "population_size" candidate mana bases (each from generate_random_mana_base)
        - FITNESS: Each candidate is then scored (this is where all the weights will need to be tweaked):
            - tap_lands_checker, mana_pip_analysis for info on the deck
            - curve_evaluation, color_fixing_evaluation for scoring the deck
            - current weight: 80% fixing, 20% tap lands
        - SELECT: Keep the top 50% of candidates
        - CROSSOVER: Pair up remaining decks to "breed new children" by splitting the lands from each parent and combining them
        - MUTATE: Randomly swap one land in a candidate for a different one
        - REPEAT: Repeat for "number of generations", tracking the highest scored mana base seen across all generations

    --------------------/ /OPTIMIZATION ALGORITHM!\ \--------------------
    """
    print("\n------------ COMMENCING GENETIC ALGORITHM ------------")

    population_size = 100
    num_generations = 1000
    mutation_rate = 0.50
    color_weight = 0.80
    curve_weight = 1 - color_weight

    print(f"\nPOPULATION SIZE: {population_size}")
    print(f"GENERATIONS: {num_generations}")
    print(f"MUTATION RATE: {mutation_rate}")

    basics = [land for land in tagged_lands if land.get("is_basic") == True]
    non_basics = [land for land in tagged_lands if land.get("is_basic") == False]

    r"""--------------------\ \DEFINE FUNCTIONS/ /--------------------"""

    ## -------------------- FITNESS FUNCTION -------------------- ##
    def score_candidate(candidate_mana_base):
        # takes a candidate mana base as input, gives a single float 0 - 1 as output. 1 is best. 0 is worst

        # adds "untapped_probability" as a field to each land in candidate_mana_base
        #    - needs to run sepparatly for candidate base due to things like check lands
        candidate_mana_base, total_tapped_lands = tap_lands_checker(
            candidate_mana_base, commander_turn
        )

        # count color sources (and untap-weighted color sources) of the mana base
        #   - again, needs to run sepparatly due to the untap-weights added in tap_lands_checker
        color_sources, untapped_color_sources = mana_pip_analysis(
            candidate_mana_base, nonland_land_searchers
        )

        # score color fixing
        color_fixing_score = color_fixing_evaluation(
            commander_identity,
            candidate_mana_base,
            untapped_color_sources,
            color_sources,
            mana_pips,
            commander_importance,
            other_restrictions,
            commander_turn,
        )

        # score curve (tap land impact)
        curve_out_score = curve_evaluation(
            candidate_mana_base,
            total_tapped_lands,
            mana_curve,
            commander_importance,
            other_restrictions,
            commander_turn,
            max_tapped_lands,
        )

        # other penalties (damage taken, signet lands, not enough basics, no basic of each type, etc)
        other_penalties = miscilaneous_penalty_evaluation(
            candidate_mana_base, commander_identity
        )

        total_score = (
            (color_weight * color_fixing_score)
            + (curve_weight * curve_out_score)
            - other_penalties
        )

        return total_score

    ## -------------------- CROSSOVER FUNCTION -------------------- ##
    # takes two mana bases as input, gives one mana base as output
    def crossover(parent_a, parent_b):

        # get all unique non-basics from both parents, remove duplicates
        combined_non_basics = {}
        for land in parent_a + parent_b:
            if not land.get("is_basic", False):
                combined_non_basics[land["name"]] = land
        combined_non_basics = list(combined_non_basics.values())

        max_non_basics = min(final_land_count, len(combined_non_basics))
        num_non_basics = random.randint(0, max_non_basics)
        child_non_basics = random.sample(combined_non_basics, num_non_basics)

        num_basics = final_land_count - num_non_basics

        parent_basics_pool = [
            land for land in parent_a + parent_b if land.get("is_basic", False)
        ]

        if parent_basics_pool and num_basics > 0:
            # random.choices allows repeats, which is correct — basics can appear multiple times
            child_basics = random.choices(parent_basics_pool, k=num_basics)
        elif num_basics > 0:
            # if parents somehow had no basics, generate randomly
            child_basics = random.choices(basics, k=num_basics)
        else:
            child_basics = []

        child = child_non_basics + child_basics

        # budget repair (same as in generate_random_mana_base)
        total_cost = sum(land.get("float_prices", 0.0) for land in child)
        while total_cost > budget:
            most_expensive = max(
                (land for land in child if not land.get("is_basic", False)),
                key=lambda land: land.get("float_prices", 0.0),
                default=None,
            )
            if most_expensive is None:
                break
            child.remove(most_expensive)
            child.append(random.choice(basics))
            total_cost = sum(land.get("float_prices", 0.0) for land in child)

        return child

    ## -------------------- MUTATION FUNCTION -------------------- ##
    # randomly swaps one land in candidate for another
    def mutate(candidate):

        if not candidate:
            return candidate

        swap_index = random.randrange(len(candidate))
        removed_land = candidate[swap_index]

        if removed_land.get("is_basic", False):
            # keeps frunction from replacing a basic with the same card
            different_basics = [b for b in basics if b["name"] != removed_land["name"]]
            if different_basics:
                candidate[swap_index] = random.choice(different_basics)
            else:
                # deck is mono colored, don't swap
                candidate[swap_index] = random.choice(basics)

        else:
            current_non_basic_names = {
                land["name"] for land in candidate if not land.get("is_basic", False)
            }
            available_replacements = [
                land
                for land in non_basics
                if land["name"] not in current_non_basic_names
            ]
            if available_replacements:
                candidate[swap_index] = random.choice(available_replacements)
            else:
                candidate[swap_index] = random.choice(basics)

        # budget repair (same as in generate_random_mana_base)
        total_cost = sum(land.get("float_prices", 0.0) for land in candidate)
        while total_cost > budget:
            most_expensive = max(
                (land for land in candidate if not land.get("is_basic", False)),
                key=lambda land: land.get("float_prices", 0.0),
                default=None,
            )
            if most_expensive is None:
                break
            candidate.remove(most_expensive)
            candidate.append(random.choice(basics))
            total_cost = sum(land.get("float_prices", 0.0) for land in candidate)

        return candidate

    r"""--------------------/ /DEFINE FUNCTIONS\ \--------------------"""

    print("Generating initial population...")
    population = [
        generate_random_mana_base(non_basics, basics, final_land_count, budget)
        for _ in range(population_size)
    ]
    print(f"Generated {population_size} random mana bases")
    best_candidate = None
    best_score = -1.0
    generations_since_improvement = 0

    r"""--------------------\ \GENERATIONAL LOOP/ /--------------------"""
    # SCORE -> SELECT -> CROSSOVER -> MUTATE -> REPEAT
    for generation in range(num_generations):
        # -------------------- SCORE --------------------
        # each entry in scored_population is (score, candidate)
        scored_population = [
            (score_candidate(candidate), candidate) for candidate in population
        ]

        # sort descending score
        scored_population.sort(key=lambda x: x[0], reverse=True)

        # do we have a new best candidate?
        top_score, top_candidate = scored_population[0]
        if top_score > best_score:
            best_score = top_score
            best_candidate = top_candidate
            generations_since_improvement = 0
            print(
                f"  Generation {generation + 1:>4}: new best score = {best_score:.4f}"
            )
        else:
            generations_since_improvement += 1

        # -------------------- SELECT --------------------
        cutoff = population_size // 2  # top 50% survive
        survivors = [candidate for _, candidate in scored_population[:cutoff]]

        # -------------------- CROSSOVER --------------------
        random.shuffle(survivors)
        children = []

        # pair up survivors, and each pair produces 2 children
        for i in range(0, len(survivors) - 1, 2):
            parent_a = survivors[i]
            parent_b = survivors[i + 1]
            children.append(crossover(parent_a, parent_b))
            children.append(crossover(parent_b, parent_a))  # swap order for variety

        # idk why we would be short one land but it's a nice failsafe
        while len(survivors) + len(children) < population_size:
            children.append(
                generate_random_mana_base(non_basics, basics, final_land_count, budget)
            )

        # -------------------- MUTATION --------------------
        for i in range(len(children)):
            if random.random() < mutation_rate:
                children[i] = mutate(children[i])

        if generations_since_improvement >= 20:
            inject_count = max(1, population_size // 10)
            # Replace the worst inject_count candidates with fresh randoms
            population = (
                survivors[:-inject_count]
                + [
                    generate_random_mana_base(
                        non_basics, basics, final_land_count, budget
                    )
                    for _ in range(inject_count)
                ]
                + children
            )
            generations_since_improvement = 0
        else:
            # we do not mutate the survivors, only the children, so we will never decrease in quality
            population = survivors + children

    # get quantities (there will be duplicates of basics, this cleans the printout list)
    quantity_map = {}
    for land in best_candidate:
        name = land["name"]
        quantity_map[name] = quantity_map.get(name, 0) + 1

    # plain text to output
    final_mana_base_list = "\n".join(
        f"{qty} {name}" for name, qty in sorted(quantity_map.items())
    )

    return best_candidate, final_mana_base_list
