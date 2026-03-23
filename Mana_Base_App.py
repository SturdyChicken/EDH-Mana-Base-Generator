r"""
--------------------\ \EDH MANA BASE CREATOR 9000/ /--------------------
Project Inputs:
    - raw_decklist: plain text export copy/pasted from moxfield
    - available_lands: static list of available lands to choose from (may be updated later)
    - use_collection:
        - True = set price of all lands in raw_decklist to 0
        - False = do not consider lands included in decklist differently
    - budget: float in USD
    - commander_turn: integer 0 - 8 (when do you want to play your commander?)
        - set earlier for more weight given to untap lands and better spread of color fixing across color identity
    - commander_importance: 0 - 3: 0 = never cast, 1 = normal card, 2 = extra weight, 3 = more weight
    - other_restrictions: "unspecified" or [2, "G"]. What turn do you NEED this color by most games?
    - land_count_requested: integer
    - refresh_scryfall_api_lookups: True = get new scryfall data for the lands, False = use cached list (prices may be out of date)


Project Outputs:
    - copiable list of lands to paste into scryfall
    - effective number of tapped lands
    - effective colored sources (tpped and untapped)
    - cost of mana base (considering or excluding collection as specified)
    - POSSIBLE ADDITIONS:
        - images of all the lands (scryfall api returns links to high res images, they are stored in the mana base)
        - more statistics on existing decklist, like displaying mana curve and color pip requirements
        - more statistics about how the mana base performs, what trun can you expect to get each color by?
        - more outputs from the scoring function, like untap probability of each land and what mana they produce
        - might add more...


Project Mthodology:
    Project Inputs:
        - for now, all defined manually in this python file
    Decklist Analysis:
        - takes in given decklist, looks up data from scryfall
        - returns information about deck and the raw data to be further tagged
    Land Count Reccomendation:
        - uses Karsten's formulas to reccomend number of tapped lands and total lands in deck
    Land Pricer / Tagger:
        - requests data from scryfall for lands
        - adds many taggs to the lands used later in the optimiation algorithm
            - ex: "float_price", "tap_class", "conditional_colors", "can_fetch", "land_types", etc
    Selection Algorthim:
        - uses a series of scoring functions in a genetic algorithm model with corssover and mutation to find the optimal mana base
        - optimizes for the following:
            - minimize number of effective tapped lands (using hypergeoetric calculators to find probabilies of lands entering tapped)
            - match distribution of color sources compared to pips in deck
            - maximize total number of color sources in mana base
            - minimize other drawbacks (damage from lands, not finding basics off path to exile, too vulnerable to blood moon, etc)
            - not to exceed given budget
        - some weights are fixed, some depend on other data from the decklist (commander turn, weight, other restrictions, average mana value, etc)

--------------------/ /EDH MANA BASE CREATOR 9000\ \--------------------
"""

### --------------------\ \IMPORT FUNCTIONS/ /-------------------- ###
import Mana_Base_Functions as mbf
import streamlit as st

# test with: C:\Users\ballen47.ASURITE\AppData\Local\Programs\Python\Python313\python.exe -m streamlit run Mana_Base_App.py
### --------------------/ /IMPORT FUNCTIONS\ \-------------------- ###


### --------------------\ \GATHER INPUTS/ /-------------------- ###
# title displayed at top of web page
st.title("EDH Mana Base Creator 9000")

# st.text_area() creates a multi-line text box
raw_decklist = st.text_area(
    "Paste your decklist here (plain text export from Moxfield)",
    value="""1 Adarkar Wastes
1 An Offer You Can't Refuse
1 Anguished Unmaking
1 Arcane Sanctum
1 Arcane Signet
1 As Foretold
1 Ascend from Avernus
1 Ashes to Ashes
1 Assault Intercessor
1 Authority of the Consuls
1 Baral's Expertise
1 Bastion Protector
1 Bitterblossom
1 Black Market Connections
1 Blood Artist
1 Bojuka Bog
1 Brightclimb Pathway
1 Castle Ardenvale
1 Chart a Course
1 Choked Estuary
1 Collective Effort
1 Combat Research
1 Command Tower
1 Commander's Sphere
1 Company Commander
1 Counterspell
1 Court of Grace
1 Cybernetica Datasmith
1 Damn
1 Dauthi Voidwalker
1 Deploy to the Front
1 Dimir Signet
1 Dress Down
1 Everflowing Chalice
1 Exorcise
1 Exotic Orchard
1 Fetid Heath
1 Funeral Room/Awakening Hall
1 Glacial Fortress
1 Godless Shrine
1 Hallowed Fountain
1 Hydroelectric Specimen
1 Inquisitor Greyfax
1 Intrepid Hero
4 Island
1 Isolated Chapel
1 Kaya, Spirits' Justice
1 Knight Paladin
1 Marionette Apprentice
1 Mind Stone
1 Moonshaker Cavalry
1 Negate
1 Odric, Lunarch Marshal
1 Ophiomancer
1 Orzhov Signet
1 Path of Ancestry
7 Plains
1 Prairie Stream
1 Prince Imrahil the Fair
1 Raffine's Tower
1 Reconnaissance
1 Reliquary Tower
1 Return to Dust
1 Sanguinary Priest
1 Sejiri Shelter
1 Serra Paragon
1 Skullclamp
1 Slip Out the Back
1 Smothering Tithe
1 Stormscape Familiar
1 Sunfall
7 Swamp
1 Swords to Plowshares
1 Talisman of Dominance
1 Talisman of Hierarchy
1 Talisman of Progress
1 Teysa, Opulent Oligarch
1 Thalisse, Reverent Medium
1 The Eternal Wanderer
1 The Golden Throne
1 The Phasing of Zhalfir
1 Ultramarines Honour Guard
1 Vanguard Suppressor
1 Vindicate

1 Marneus Calgar
""",
    height=300,
)

# we prefill this but I guess they can add some?
available_lands = st.text_area(
    "Available Lands (edit if desired)",
    value="""Adarkar Wastes
Alpine Meadow
Arcane Sanctum
Arctic Treeline
Arid Mesa
Azorius Chancery
Bad River
Badlands
Barkchannel Pathway
Battlefield Forge
Bayou
Blackcleave Cliffs
Blazemire Verge
Bleachbone Verge
Blightstep Pathway
Blood Crypt
Bloodstained Mire
Blooming Marsh
Boros Garrison
Botanical Sanctum
Bountiful Landscape
Bountiful Promenade
Branchloft Pathway
Breeding Pool
Brightclimb Pathway
Brushland
Canopy Vista
Canyon Slough
Cascade Bluffs
Caves of Koilos
Choked Estuary
Cinder Glade
City of Brass
Clearwater Pathway
Clifftop Retreat
Command Tower
Commercial District
Concealed Courtyard
Contaminated Aquifer
Contaminated Landscape
Copperline Gorge
Cragcrown Pathway
Crumbling Necropolis
Darkbore Pathway
Darkslick Shores
Darkwater Catacombs
Deathcap Glade
Deceptive Landscape
Deserted Beach
Desolate Mire
Dimir Aqueduct
Dragonskull Summit
Dreamroot Cascade
Drowned Catacomb
Elegant Parlor
Escape Tunnel
Evolving Wilds
Exotic Orchard
Fabled Passage
Ferrous Lake
Festering Thicket
Fetid Heath
Fetid Pools
Fiery Islet
Fire-Lit Thicket
Flood Plain
Flooded Grove
Flooded Strand
Floodfarm Verge
Forbidden Orchard
Foreboding Landscape
Foreboding Ruins
Forest
Fortified Village
Frontier Bivouac
Frostboil Snarl
Furycalm Snarl
Game Trail
Geothermal Bog
Glacial Floodplain
Glacial Fortress
Glittering Massif
Gloomlake Verge
Godless Shrine
Golgari Rot Farm
Grand Coliseum
Grasslands
Graven Cairns
Grove of the Burnwillows
Gruul Turf
Hallowed Fountain
Haunted Mire
Haunted Ridge
Hedge Maze
Hengegate Pathway
Hidden Hideout
Highland Forest
Hinterland Harbor
Horizon Canopy
Horizon of Progress
Hushwood Verge
Ice Tunnel
Idyllic Beachfront
Indatha Triome
Inspiring Vantage
Irrigated Farmland
Island
Isolated Chapel
Izzet Boilerworks
Jetmir's Garden
Jungle Shrine
Karplusan Forest
Ketria Triome
Llanowar Wastes
Lush Portico
Luxury Suite
Mana Confluence
Marsh Flats
Meticulous Archive
Misty Rainforest
Molten Tributary
Morphic Pool
Mossfire Valley
Mount Doom
Mountain
Mountain Valley
Mystic Gate
Mystic Monastery
Necroblossom Snarl
Needleverge Pathway
Nimbus Maze
Nomad Outpost
Nurturing Peatland
Opulent Palace
Orzhov Basilica
Oscorp Industries
Overflowing Basin
Overgrown Farmland
Overgrown Tomb
Path of Ancestry
Perilous Landscape
Plains
Plateau
Plaza of Heroes
Polluted Delta
Port Town
Prairie Stream
Prismatic Vista
Radiant Grove
Radiant Summit
Raffine's Tower
Rain-Slicked Copse
Rakdos Carnarium
Raucous Theater
Raugrin Triome
Razorverge Thicket
Rejuvenating Springs
Rimewood Falls
River of Tears
Riverglide Pathway
Riverpyre Verge
Rockfall Vale
Rocky Tar Pit
Rootbound Crag
Rugged Prairie
Sacred Foundry
Sacred Peaks
Sandsteppe Citadel
Savage Lands
Savai Triome
Savannah
Scalding Tarn
Scattered Groves
Scrubland
Sea of Clouds
Seachrome Coast
Seaside Citadel
Seething Landscape
Selesnya Sanctuary
Shadowblood Ridge
Shadowy Backstreet
Shattered Landscape
Shattered Sanctum
Sheltered Thicket
Sheltering Landscape
Shineshadow Snarl
Shipwreck Marsh
Shivan Reef
Silent Clearing
Simic Growth Chamber
Skycloud Expanse
Smoldering Marsh
Snowfield Sinkhole
Sodden Verdure
Spara's Headquarters
Spectator Seating
Spire Garden
Spirebluff Canal
Starting Town
Steam Vents
Stomping Ground
Stormcarved Coast
Sulfur Falls
Sulfurous Mire
Sulfurous Springs
Sunbaked Canyon
Sunbillow Verge
Sundown Pass
Sungrass Prairie
Sunken Hollow
Sunken Ruins
Sunlit Marsh
Sunpetal Grove
Sunscorched Divide
Swamp
Taiga
Tainted Field
Tainted Isle
Tainted Peak
Tainted Wood
Tangled Islet
Tarnished Citadel
Temple Garden
Temple of Abandon
Temple of Deceit
Temple of Enlightenment
Temple of Epiphany
Temple of Malady
Temple of Malice
Temple of Mystery
Temple of Plenty
Temple of Silence
Temple of Triumph
Terramorphic Expanse
The World Tree
Thornspire Verge
Thundering Falls
Training Center
Tranquil Landscape
Tropical Island
Tundra
Twilight Mire
Twisted Landscape
Undercity Sewers
Underground Mortuary
Underground River
Underground Sea
Undergrowth Stadium
Urban Retreat
Vault of Champions
Verdant Catacombs
Vernal Fen
Vineglimmer Snarl
Viridescent Bog
Volatile Fjord
Volcanic Island
Wastewood Verge
Waterlogged Grove
Watery Grave
Willowrush Verge
Windswept Heath
Wooded Bastion
Wooded Foothills
Wooded Ridgeline
Woodland Cemetery
Woodland Chasm
Xander's Lounge
Yavimaya Coast
Zagoth Triome
Ziatora's Proving Ground
""",  # paste full available_lands list here
    height=300,
)

# st.checkbox() creates a tick box, returns True if checked, False if not
use_collection = st.checkbox(
    "Use collection? (sets price of lands already in your decklist to $0)", value=False
)

# st.number_input() creates a numeric input box
#   - "min_value" and "max_value" clamp what the user can enter
#   - "value" is the default, "step" is how much +/- buttons change it
budget = st.number_input(
    "Budget in USD (enter 100000 as 'infinity', for proxying)",
    min_value=0,
    max_value=100000,
    value=100,
    step=10,
)

# st.slider() creates a draggable slider
commander_turn = st.slider(
    "Commander Turn (when do you want to cast your commander?)",
    min_value=1,
    max_value=8,
    value=4,
)

# st.selectbox() creates a dropdown menu
commander_importance = st.selectbox(
    "Commander Importance",
    options=["0 - Never cast", "1 - Normal card", "2 - Extra weight", "3 - Essential"],
    index=2,  # defaults to "1 - Normal card"
)
commander_importance = int(commander_importance[0])

use_restriction = st.checkbox("Set a color restriction?", value=False)
if use_restriction:
    # if they want to use a restriction, select restrictions
    col1, col2 = st.columns(2)
    with col1:
        restriction_turn = st.number_input(
            "Need this color by turn:", min_value=1, max_value=8, value=2
        )
    with col2:
        restriction_color = st.selectbox(
            "Which color?", options=["W", "U", "B", "R", "G"]
        )
    other_restrictions = [restriction_turn, restriction_color]
else:
    # if unchecked, they don't want a restriction
    other_restrictions = "unspecified"

land_count_requested = st.number_input(
    "Requested Land Count", min_value=30, max_value=50, value=38, step=1
)

refresh_scryfall_api_lookups = st.checkbox(
    "Refresh Scryfall data? (MUCH slower, but gets up-to-date prices)", value=False
)
### --------------------/ /GATHER INPUTS\ \-------------------- ###


### --------------------\ \ANALYZE DECKLIST/ /-------------------- ###
## FIRST BUTTON
if st.button("Analyze Decklist"):
    decklist = mbf.parse_decklist(raw_decklist)

    mana_curve, mana_pips, land_collection, all_card_data, non_land_deck_data = (
        mbf.decklist_analysis(decklist, use_collection)
    )

    (
        land_count_recommended,
        max_tapped_lands,
        nonland_mana_producers,
        nonland_land_searchers,
    ) = mbf.land_count_rec(mana_curve, non_land_deck_data)

    st.session_state.decklist = decklist
    st.session_state.mana_curve = mana_curve
    st.session_state.mana_pips = mana_pips
    st.session_state.land_collection = land_collection
    st.session_state.all_card_data = all_card_data
    st.session_state.non_land_deck_data = non_land_deck_data
    st.session_state.land_count_recommended = land_count_recommended
    st.session_state.max_tapped_lands = max_tapped_lands
    st.session_state.nonland_mana_producers = nonland_mana_producers
    st.session_state.nonland_land_searchers = nonland_land_searchers
    st.session_state.analyse_complete = True
### --------------------/ /ANALYZE DECKLIST\ \-------------------- ###


### --------------------\ \DISPLAY DECK ANALYSIS/ /-------------------- ###
if st.session_state.get("analyse_complete"):
    import matplotlib.pyplot as plt

    st.header("Deck Analysis")

    # ------------ Commanders ------------
    st.subheader("Commander(s)")
    # decklist["commanders"] is a dict of {card_name: quantity}
    for commander_name in st.session_state.decklist["commanders"]:
        st.write(f"**{commander_name}**")

    # ------------ Color Identity ------------
    color_map = [
        ("W", "White"),
        ("U", "Blue"),
        ("B", "Black"),
        ("R", "Red"),
        ("G", "Green"),
        ("C", "Colorless"),
    ]
    # only show colors if they appear in the deck
    active_colors = [
        label
        for (key, label), pip_count in zip(color_map, st.session_state.mana_pips)
        if pip_count > 0
    ]
    st.write("  |  ".join(active_colors))

    # ------------ Mana Pips + Mana Curve ------------
    st.subheader("Mana Pip Distribution & Mana Curve")

    pip_labels = [
        key
        for (key, _), count in zip(color_map, st.session_state.mana_pips)
        if count > 0
    ]
    pip_values = [count for count in st.session_state.mana_pips if count > 0]

    # color index for pie slices
    pip_colors = {
        "W": "#CCCCCC",  # light grey
        "U": "#0E68AB",  # blue
        "B": "#2D2D2D",  # dark grey/black
        "R": "#D3202A",  # red
        "G": "#00733E",  # green
        "C": "#AAAAAA",  # grey for colorless
    }
    slice_colors = [pip_colors[label] for label in pip_labels]

    fig, ax = plt.subplots()
    # autopct adds the percentage label inside each slice
    ax.pie(
        pip_values,
        labels=pip_labels,
        colors=slice_colors,
        autopct="%1.1f%%",
        startangle=90,
        # white edge between slices makes them easier to distinguish
        wedgeprops={"edgecolor": "white", "linewidth": 1.5},
    )
    ax.set_title("Mana Pip Distribution")
    fig.patch.set_facecolor("#0E1117")  # outer figure background
    ax.set_facecolor("#0E1117")  # inner axes background
    # recolor all text elements
    ax.title.set_color("white")
    for text in ax.texts:  # the percentage and label text inside/outside slices
        text.set_color("white")

    mana_curve = st.session_state.mana_curve

    # X axis: one label per mana value (0, 1, 2 ... up to the highest in the deck)
    x_labels = list(range(len(mana_curve)))

    fig2, ax2 = plt.subplots()
    ax2.bar(
        x_labels,
        mana_curve,
        color="#306DA7",  # neutral blue bar color
        edgecolor="white",
        linewidth=0.8,
    )
    ax2.set_xlabel("Mana Value")
    ax2.set_ylabel("Number of Cards")
    ax2.set_title("Mana Curve")
    ax2.set_xticks(x_labels)  # only whole numbers
    ax2.set_ylim(bottom=0)
    fig2.patch.set_facecolor("#0E1117")
    ax2.set_facecolor("#0E1117")
    ax2.title.set_color("white")
    ax2.xaxis.label.set_color("white")
    ax2.yaxis.label.set_color("white")
    # tick labels on both axes
    ax2.tick_params(colors="white")
    # the four border lines around the plot area
    for spine in ax2.spines.values():
        spine.set_edgecolor("white")

    col1, col2 = st.columns(2)
    with col1:
        st.pyplot(fig)
        plt.close(fig)
    with col2:
        st.pyplot(fig2)
        plt.close(fig2)

### --------------------/ /DISPLAY DECK ANALYSIS\ \-------------------- ###


### --------------------\ \RUN OPTIMIZATION/ /-------------------- ###

## Ask the user if they would like to consider the recommendation made by the program
if st.session_state.get("analyse_complete"):

    rec = st.session_state.land_count_recommended

    # st.radio() for the two options, showing both numbers so the user knows what they're picking
    land_count_choice = st.radio(
        "Choose your land count:",
        options=[
            f"{land_count_requested} (your request)",
            f"{rec} (program recommendation)",
        ],
    )

    final_land_count = int(land_count_choice.split(" ")[0])

    # NEXT BUTTON
    if st.button("Generate Mana Base"):
        with st.spinner("Running optimization... this may take a minute"):

            progress_bar = st.progress(0)
            progress_text = st.empty()

            def update_progress(current, total):
                progress_bar.progress(current / total)
                progress_text.text(f"Fetching land data... {current}/{total}")

            # pull everything back out of session_state
            usable_lands_priced, commander_identity = mbf.land_pricer(
                st.session_state.land_collection,
                available_lands,
                budget,
                st.session_state.all_card_data,
                st.session_state.decklist,
                refresh_scryfall_api_lookups,
                progress_callback=update_progress,
            )

            # clears progress bar since we're done
            progress_bar.empty()
            progress_text.empty()

            tagged_lands = mbf.land_tagger(usable_lands_priced)

            final_mana_base_data, final_mana_base_list = mbf.selection_algorithm(
                tagged_lands,
                st.session_state.mana_curve,
                st.session_state.mana_pips,
                commander_importance,
                commander_turn,
                other_restrictions,
                final_land_count,  # <-- the user's choice from the radio
                st.session_state.max_tapped_lands,
                st.session_state.nonland_land_searchers,
                budget,
                commander_identity,
            )
        ### --------------------/ /RUN OPTIMIZATION\ \-------------------- ###

        ### --------------------\ \DISPLAY OUTPUTS/ /-------------------- ###

        # st.success() displays a green banner
        st.success("Optimization complete!")

        st.subheader("Your Optimized Mana Base")
        # st.code() has a built in copy button!
        st.code(final_mana_base_list)

        final_mana_base_data, total_tapped_lands = mbf.tap_lands_checker(
            final_mana_base_data, commander_turn
        )

        # st.metric() shows a number display with a label above it
        st.metric(label="Effective Tapped Lands", value=round(total_tapped_lands, 2))

        color_sources, untapped_color_sources = mbf.mana_pip_analysis(
            final_mana_base_data, st.session_state.nonland_land_searchers
        )
        rounded_sources = {k: round(v, 2) for k, v in color_sources.items()}
        rounded_untapped = {k: round(v, 2) for k, v in untapped_color_sources.items()}

        st.subheader("Color Sources")
        # st.columns() lets us lay out the color source metrics side by side

        # only show columns for colors in the commander's identity
        active_colors = [c for c in rounded_sources if c in commander_identity]

        cols = st.columns(len(active_colors))

        for col, color in zip(cols, active_colors):
            with col:
                st.metric(
                    label=f"{color} Sources",
                    value=rounded_sources[color],
                    delta=f"{rounded_untapped[color]} untapped",
                    delta_color="off",
                )

        total_mana_base_cost = round(
            sum(card["float_prices"] for card in final_mana_base_data), 2
        )

        if use_collection:
            st.metric(
                label="Estimated Cost (using your collection)",
                value=f"${total_mana_base_cost}",
            )
        else:
            st.metric(label="Estimated Cost", value=f"${total_mana_base_cost}")

        st.subheader("Mana Base Cards")
        images_per_row = 5
        card_list = list(final_mana_base_data)

        for i in range(0, len(card_list), images_per_row):
            row_cards = card_list[i : i + images_per_row]
            cols = st.columns(images_per_row)
            for col, card in zip(cols, row_cards):
                with col:
                    image_uris = card.get("image_uris")
                    if image_uris:
                        # use normal for faster load speeds
                        st.image(
                            image_uris["normal"],
                            caption=card.get("name", ""),
                            width="content",
                        )
                    else:
                        # in case no image is available
                        st.write(f"No image: {card.get('name', 'Unknown')}")

        # ------------ Untap Probability ------------
        conditional_tap_lands = [
            card
            for card in final_mana_base_data
            if card.get("untapped_probability", 1) < 1
        ]

        if conditional_tap_lands:
            st.subheader("Possible Tapped Lands")

            for i in range(0, len(conditional_tap_lands), images_per_row):
                row_cards = conditional_tap_lands[i : i + images_per_row]
                cols = st.columns(images_per_row)

                for col, card in zip(cols, row_cards):
                    with col:
                        image_uris = card.get("image_uris")
                        if image_uris:
                            st.image(
                                image_uris["normal"],
                                caption=f"Untapped: {round(card.get('untapped_probability', 0) * 100, 1)}%",
                            )
                        else:
                            st.write(f"No image: {card.get('name', 'Unknown')}")

        # ------------ Conditional Mana Probability ------------
        conditional_mana_lands = [
            card
            for card in final_mana_base_data
            if card.get("mana_condition", "none") != "none"
        ]

        if conditional_mana_lands:
            st.subheader("Lands With Conditional Mana")

            for i in range(0, len(conditional_mana_lands), images_per_row):
                row_cards = conditional_mana_lands[i : i + images_per_row]
                cols = st.columns(images_per_row)

                for col, card in zip(cols, row_cards):
                    with col:
                        image_uris = card.get("image_uris")
                        if image_uris:
                            prob_on = mbf.verge_probability_color(
                                card, final_mana_base_data
                            )
                            st.image(
                                image_uris["normal"],
                                caption=f"Condition active: {round(prob_on * 100, 1)}%",
                            )
                        else:
                            st.write(f"No image: {card.get('name', 'Unknown')}")
        ### --------------------/ /DISPLAY OUTPUTS\ \-------------------- ###
