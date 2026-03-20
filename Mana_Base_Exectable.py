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

r"""--------------------\ \IMPORT FUNCTIONS/ /--------------------"""
import Mana_Base_Functions as mbf

r"""--------------------/ /IMPORT FUNCTIONS\ \--------------------"""


r"""--------------------\ \INPUT VARIABLES/ /--------------------"""
raw_decklist = """
1 Amphibian Downpour
1 Arcane Signet
1 Archway of Innovation
1 Blasphemous Act
1 Bootleggers' Stash
1 Breya's Apprentice
1 Bribery
1 Cinder Glade
1 Command Tower
1 Commandeer
1 Control Magic
1 Cyberdrive Awakener
1 Desolate Lighthouse
1 Emry, Lurker of the Loch
1 Encroaching Mycosynth
1 Evolving Wilds
5 Forest
1 Frontier Bivouac
1 Frozen Aether
1 Great Furnace
1 Growth Spiral
1 Hulking Metamorph
1 Idol of Oblivion
1 Inspiring Statuary
1 Invert Polarity
12 Island
1 Jolene, the Plunder Queen
1 Junk Winder
1 Kellan, Inquisitive Prodigy
1 Kenrith's Transformation
1 Ketria Triome
1 Lantern of Insight
1 Liquimetal Torque
1 Lonis, Cryptozoologist
1 Magda, the Hoardmaster
1 Memnite
1 Memory Lapse
1 Mind Spring
5 Mountain
1 Narset, Parter of Veils
1 Nature's Claim
1 Nature's Lore
1 Negate
1 Noble's Purse
1 Ornithopter
1 Ornithopter of Paradise
1 Override
1 Pia and Kiran Nalaar
1 Professional Face-Breaker
1 Prosperous Innkeeper
1 Ragavan, Nimble Pilferer
1 Rampant Growth
1 Rashmi, Eternities Crafter
1 Reality Shift
1 Reckless Fireweaver
1 Saheeli, Filigree Master
1 Saheeli, Sublime Artificer
1 Sakura-Tribe Elder
1 Seat of the Synod
1 Shivan Reef
1 Silverbluff Bridge
1 Slagwoods Bridge
1 Spire of Industry
1 Spore Frog
1 Strionic Resonator
1 Sword of Wealth and Power
1 Talisman of Creativity
1 Talisman of Curiosity
1 Talisman of Impulse
1 Tanglepool Bridge
1 Thada Adel, Acquisitor
1 Third Path Iconoclast
1 Thopter Spy Network
1 Thought Monitor
1 Thoughtcast
1 Thran Spider
1 Three Visits
1 Tireless Provisioner
1 Tree of Tales
1 Yavimaya Coast

1 Rashmi and Ragavan
    """
available_lands = """
Adarkar Wastes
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
"""
use_collection = False  # True or False
budget = 100  # In USD
commander_turn = 4  # Number 0 - 8
commander_importance = 1
# 0: never cast
# 1: Just another card
# 2: Extra weight
# 3: A lot of extra weight
other_restrictions = "unspecified"  # other_restrictions = (turn_desired, color)
land_count_requested = 38
refresh_scryfall_api_lookups = (
    False  # True: fetch fresh scryfall data, False: use cached data
)
r"""--------------------/ /INPUT VARIABLES\ \--------------------"""


r"""--------------------\ \CALL FUNCTIONS/ /--------------------"""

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

# Ask the user if they would like to consider the recommendation made by the program
print("\n--- Finalize Your Land Count ---")
print(f"Option 1: Your originally requested lands ({land_count_requested})")
print(f"Option 2: The program's recommendation ({land_count_recommended})")
while True:
    user_choice = input("Which option would you like to use? (Type 1 or 2): ")

    if user_choice == "1":
        final_land_count = land_count_requested
        print(f"\nIf you're sure... running calculations for {final_land_count} lands.")
        break

    elif user_choice == "2":
        final_land_count = land_count_recommended
        print(f"\nHow disciplined. Running calculations for {final_land_count} lands.")
        break

    else:
        print("Please type exactly 1 or 2.")

usable_lands_priced, commander_identity = mbf.land_pricer(
    land_collection,
    available_lands,
    budget,
    all_card_data,
    decklist,
    refresh_scryfall_api_lookups,
)

tagged_lands = mbf.land_tagger(usable_lands_priced)

final_mana_base_data, final_mana_base_list = mbf.selection_algorithm(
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
)

r"""--------------------/ /CALL FUNCTIONS\ \--------------------"""


r"""--------------------\ \PRINT RESULTS/ /--------------------"""

print(f"\nOptimization complete!")

print("\n--- Your Optimized Mana Base ---")
print(final_mana_base_list)

final_mana_base_data, total_tapped_lands = mbf.tap_lands_checker(
    final_mana_base_data, commander_turn
)
print(f"\nThis mana base contains {round(total_tapped_lands, 2)} tapped lands")

color_sources, untapped_color_sources = mbf.mana_pip_analysis(
    final_mana_base_data, nonland_land_searchers
)
rounded_sources = {k: round(v, 2) for k, v in color_sources.items()}
rounded_untapped = {k: round(v, 2) for k, v in untapped_color_sources.items()}
print(f"This mana base contains the following mana sources: {rounded_sources}")
print(
    f"This mana base contains the following UNTAPPED mana sources: {rounded_untapped}"
)

total_mana_base_cost = 0
for card in final_mana_base_data:
    total_mana_base_cost += card["float_prices"]
total_mana_base_cost = round(total_mana_base_cost, 2)

if use_collection == True:
    print(
        f"This mana base would cost ${total_mana_base_cost} to put together using basics and lands already in your provided decklist"
    )
else:
    print(f"This mana base would cost ${total_mana_base_cost} to put together")

r"""--------------------/ /PRINT RESULTS\ \--------------------"""
