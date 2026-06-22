# -*- coding: utf-8 -*-

# Pokémanki
# Copyright (C) 2022 Exkywor and zjosua

# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.

# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import bisect
import os
import random
from datetime import datetime, timedelta

from aqt import mw
from aqt.webview import AnkiWebView
from aqt.utils import showInfo

from ..helpers.config import get_synced_conf, save_synced_conf
from ..helpers.pokemon_helpers import get_pokemon_by_id, set_pokemon_by_id, add_xp_to_pokemon, create_pokemon

# Constants
LEVEL_INCREMENT_AMOUNT_COMPLETION = 0.15  # 3x faster hatching (was 0.05)
CARDS_PER_EGG = 100

def _incubator_xp(cards_studied_today, incubator_pokemon):
    """Apply the 3x XP formula to an incubator egg."""
    add_xp_to_pokemon(incubator_pokemon, cards_studied_today * LEVEL_INCREMENT_AMOUNT_COMPLETION)

def pokemon_finish_session(*args, **kwargs):    
    """Called when a study session ends to calculate and award XP and eggs"""

    if mw and mw.col:
        synced_config_data = get_synced_conf()
        
        # Initialize card_counter if it doesn't exist
        if "card_counter" not in synced_config_data:
            synced_config_data["card_counter"] = 0
        
        # Safe reading to avoid KeyError crashes
        cards_studied_today = synced_config_data.get("cards_this_session", 0)
        card_counter = synced_config_data["card_counter"] + cards_studied_today

        print(f"Congratulations! Cards studied today: {cards_studied_today}")
        print(f"Current egg counter: {card_counter}")
        
        current_pokemon_id = synced_config_data.get("current_pokemon_id")
        if current_pokemon_id:
            current_pokemon = get_pokemon_by_id(current_pokemon_id)
            if current_pokemon:
                print(f"Granting: {cards_studied_today * LEVEL_INCREMENT_AMOUNT_COMPLETION} XP for finishing the study session today!")
                add_xp_to_pokemon(current_pokemon, cards_studied_today * LEVEL_INCREMENT_AMOUNT_COMPLETION)
                set_pokemon_by_id(current_pokemon_id, current_pokemon)

        # Background Egg Incubator: hatch an egg in the incubator while main pal gets its own XP
        incubator_egg_id = synced_config_data.get("incubator_egg_id")
        if incubator_egg_id and cards_studied_today > 0:
            incubator_pokemon = get_pokemon_by_id(incubator_egg_id)
            if incubator_pokemon:
                print(f"Incubator: granting {cards_studied_today * LEVEL_INCREMENT_AMOUNT_COMPLETION} XP to incubator egg!")
                _incubator_xp(cards_studied_today, incubator_pokemon)
                set_pokemon_by_id(incubator_egg_id, incubator_pokemon)

        # Calculate eggs based on persistent counter
        eggs_earned = int(card_counter // CARDS_PER_EGG)
        print(f"You received {eggs_earned} eggs for reviewing {card_counter} cards total!")
        
        if eggs_earned > 0:
            thresholds = [30, 50, 70, 80, 90, 99]
            rarities = ["F", "E", "D", "C", "B", "A", "S"]
            pokemon_list = synced_config_data.get("pokemon_list", [])
            
            for _ in range(eggs_earned):
                rarity_level = random.randint(0, 100)
                rarity = rarities[bisect.bisect_left(thresholds, rarity_level)]
                pokemon_list.append(create_pokemon(name="Egg", level=1, rarity=rarity, nickname=None))
            
            # Save the updated list structure back to your profile database
            save_synced_conf("pokemon_list", pokemon_list)
            
            # Show a native pop-up alert window immediately
            showInfo(f"Oh? You received {eggs_earned} Egg(s)! Check your party.", title="Pokémanki Go")

        # Calculate and update trade refresh counter
        if "trade_refresh_counter" not in synced_config_data:
            synced_config_data["trade_refresh_counter"] = 0
            
        trade_refresh_counter = synced_config_data["trade_refresh_counter"] + eggs_earned
        save_synced_conf("trade_refresh_counter", trade_refresh_counter)
        print(f"You received {eggs_earned} trade refreshes! New balance: {trade_refresh_counter}")
        
        # Reset session and keep leftover card remainders
        remaining_card_counter = card_counter - (eggs_earned * CARDS_PER_EGG)
        save_synced_conf("card_counter", remaining_card_counter)
        save_synced_conf("cards_this_session", 0)
        
    return
