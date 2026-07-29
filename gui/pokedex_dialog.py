# -*- coding: utf-8 -*-

"""
Pokédex Dialog — Shows all supported Pokemon with their rarities and generations.
Accessible from the Pokémanki menu.
"""

import csv
from pathlib import Path

from aqt import mw
from aqt.qt import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QPushButton, QBrush, QColor, QFont, Qt
)
from ..utils import addon_dir


TIER_COLORS = {
    "F": "#9E9E9E",
    "E": "#8BC34A",
    "D": "#03A9F4",
    "C": "#9C27B0",
    "B": "#E91E63",
    "A": "#F44336",
    "S": "#FFD700",
}

TIER_LABELS = {
    "F": "Common",
    "E": "Uncommon",
    "D": "Rare",
    "C": "Epic",
    "B": "Legendary",
    "A": "Mythic",
    "S": "Ultimate",
}


def load_all_pokemon():
    """Read all gen CSV files and return list of (name, tier, gen, evolvable)."""
    evo_dir = addon_dir / "pokemon_evolutions"
    results = []
    for f in sorted(evo_dir.glob("pokemon_gen*.csv")):
        if "no2" in f.name or "plus2" in f.name or "no4" in f.name or "plus4" in f.name:
            continue  # skip variant files, only read main gen files
        try:
            with open(f, newline="", encoding="utf-8") as fh:
                reader = csv.DictReader(fh)
                for row in reader:
                    name = row["pokemon"].strip()
                    tier = row["tier"].strip()
                    gen = row.get("generation", f.name.replace("pokemon_gen", "").replace(".csv", ""))
                    has_evo = row.get("first_evolution", "NA").strip() != "NA"
                    results.append({"name": name, "tier": tier, "gen": gen, "evolvable": has_evo})
        except Exception as e:
            print(f"Error reading {f}: {e}")
    return results


class PokedexDialog(QDialog):
    """Dialog showing all supported Pokemon with rarities."""

    def __init__(self, parent=None):
        super().__init__(parent or mw)
        self.setWindowTitle("Pokédex")
        self.setMinimumSize(600, 500)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()

        # Header
        header = QLabel(
            "<h2>🦊 Pokédex</h2>"
            "<p style='color:#888;font-size:12px;'>"
            "All Pokemon supported by this addon with their rarity tiers.</p>"
        )
        layout.addWidget(header)

        # Legend row
        legend_layout = QHBoxLayout()
        for tier in ["F", "E", "D", "C", "B", "A", "S"]:
            lbl = QLabel(
                f"<b style='color:{TIER_COLORS[tier]};font-size:10px;'>"
                f"{tier} {TIER_LABELS[tier]}</b>"
            )
            legend_layout.addWidget(lbl)
        legend_layout.addStretch()
        evo_label = QLabel("<span style='color:#888;font-size:10px;'>⚡ = can evolve</span>")
        legend_layout.addWidget(evo_label)
        layout.addLayout(legend_layout)

        # Table
        data = load_all_pokemon()
        data.sort(key=lambda x: x["name"])

        self.table = QTableWidget(len(data), 4)
        self.table.setHorizontalHeaderLabels(["Name", "Tier", "Gen", ""])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)

        bold_font = QFont()
        bold_font.setBold(True)

        for i, pkmn in enumerate(data):
            # Name
            self.table.setItem(i, 0, QTableWidgetItem(pkmn["name"]))

            # Tier (colored)
            tier_item = QTableWidgetItem(pkmn["tier"])
            color = TIER_COLORS.get(pkmn["tier"], "#888")
            tier_item.setForeground(QBrush(QColor(color)))
            tier_item.setFont(bold_font)
            self.table.setItem(i, 1, tier_item)

            # Gen
            self.table.setItem(i, 2, QTableWidgetItem(f"Gen {pkmn['gen']}"))

            # Evolvable badge
            badge = QTableWidgetItem("⚡" if pkmn["evolvable"] else "")
            badge.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(i, 3, badge)

        layout.addWidget(self.table)

        # Label showing total count
        count_label = QLabel(f"<i>Total: {len(data)} Pokemon</i>")
        count_label.setStyleSheet("color: #888; font-size: 11px;")
        layout.addWidget(count_label)

        # Close button
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)


def open_pokedex():
    """Open the Pokedex dialog."""
    dialog = PokedexDialog(mw)
    dialog.exec()
