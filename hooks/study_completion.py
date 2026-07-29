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
import time
from datetime import datetime, timedelta

from aqt import mw
from aqt.webview import AnkiWebView
from aqt.utils import showInfo

from ..helpers.config import get_synced_conf, save_synced_conf
from ..helpers.pokemon_helpers import get_pokemon_by_id, set_pokemon_by_id, add_xp_to_pokemon, create_pokemon, HATCH_EGG_LEVEL, generate_by_rarity, get_pokemon_evolution_mapping

# Constants
CARDS_PER_EGG = 100


def _cards_since(timestamp_ms):
    """Count review log entries after a given millisecond timestamp."""
    try:
        return mw.col.db.scalar(
            "select count() from revlog where id > ?", timestamp_ms
        ) or 0
    except Exception as e:
        print(f"DB query failed: {e}")
        return 0


def _apply_rpg_xp(pokemon, cards):
    """
    Progressive RPG leveling.
    1 card = 1 XP. Level N needs N*2 XP to reach N+1.
    Still calls add_xp_to_pokemon for egg-hatching and evolution.
    """
    if not pokemon:
        return

    total_xp = pokemon.get("xp", 0.0) + cards * 20
    current_level = int(pokemon.get("level", 1))

    # Level-up loop (each level costs current_level * 2 XP)
    while True:
        needed = current_level * 2
        if total_xp >= needed:
            total_xp -= needed
            current_level += 1
        else:
            break

    # Compute decimal gain for add_xp_to_pokemon
    old_level = pokemon.get("level", 1.0)
    new_level = float(current_level) + (total_xp / max(current_level * 2, 1))
    xp_gain = new_level - old_level

    pokemon["xp"] = total_xp

    # Delegate to add_xp_to_pokemon so eggs hatch & pokemon evolve
    add_xp_to_pokemon(pokemon, xp_gain)


def pokemon_finish_session(*args, **kwargs):
    """
    Called when a study session ends.
    Uses a DB-backed card count so you can quit mid-session and still get
    credit when you finish later — no double-counting.
    """

    if mw and mw.col:
        synced_config_data = get_synced_conf()

        # ---- Reliable card count via DB (resilient to mid-session quits) ----
        last_xp_cutoff = synced_config_data.get("last_xp_cutoff", 0)
        now_ms = int(time.time() * 1000)

        cards_to_award = _cards_since(last_xp_cutoff)
        if cards_to_award == 0:
            print("No new cards since last XP award.")
            return

        print(f"Cards since last XP award: {cards_to_award}")

        # ---- Award progressive RPG XP ----
        current_pokemon_id = synced_config_data.get("current_pokemon_id")
        if current_pokemon_id:
            current_pokemon = get_pokemon_by_id(current_pokemon_id)
            if current_pokemon:
                print(f"Granting {cards_to_award} XP to active pal!")
                _apply_rpg_xp(current_pokemon, cards_to_award)
                set_pokemon_by_id(current_pokemon_id, current_pokemon)

        incubator_egg_id = synced_config_data.get("incubator_egg_id")
        if incubator_egg_id:
            incubator_pokemon = get_pokemon_by_id(incubator_egg_id)
            if incubator_pokemon:
                print(f"Granting {cards_to_award} XP to incubator egg!")
                _apply_rpg_xp(incubator_pokemon, cards_to_award)
                set_pokemon_by_id(incubator_egg_id, incubator_pokemon)

        # ---- Eggs: card_counter is already incremented per-card by show_answer ----
        card_counter = synced_config_data.get("card_counter", 0)
        eggs_earned = int(card_counter // CARDS_PER_EGG)
        print(f"Card counter: {card_counter}, eggs earned: {eggs_earned}")

        if eggs_earned > 0:
            thresholds = [30, 50, 70, 80, 90, 99]
            rarities = ["F", "E", "D", "C", "B", "A", "S"]
            pokemon_list = synced_config_data.get("pokemon_list", [])

            for _ in range(eggs_earned):
                rarity_level = random.randint(0, 100)
                rarity = rarities[bisect.bisect_left(thresholds, rarity_level)]
                pokemon_list.append(
                    create_pokemon(name="Egg", level=1, rarity=rarity, nickname=None)
                )

            save_synced_conf("pokemon_list", pokemon_list)
            showInfo(
                f"Oh? You received {eggs_earned} Egg(s)! Check your party.",
                title="Pokémanki Go",
            )

        # Trade refresh counter
        if "trade_refresh_counter" not in synced_config_data:
            synced_config_data["trade_refresh_counter"] = 0
        trade_refresh_counter = (
            synced_config_data["trade_refresh_counter"] + eggs_earned
        )
        save_synced_conf("trade_refresh_counter", trade_refresh_counter)
        print(f"Trade refreshes: {trade_refresh_counter}")

        # ---- Save state ----
        remaining_cards = card_counter % CARDS_PER_EGG
        save_synced_conf("card_counter", remaining_cards)
        save_synced_conf("cards_this_session", 0)
        save_synced_conf("last_xp_cutoff", now_ms)

    return
