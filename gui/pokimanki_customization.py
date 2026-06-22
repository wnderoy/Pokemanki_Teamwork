# -*- coding: utf-8 -*-

# Pokémanki - Pokemon Customization Dialog
# Copyright (C) 2022 Exkywor and zjosua

"""
Pokemon Customization Dialog - Allows users to customize individual Pokemon
"""

from aqt import mw
from aqt.qt import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QCheckBox, QGroupBox, QPixmap, Qt, QFrame, QMovie, QSize
)
from aqt.utils import tooltip

from ..helpers.pokemon_helpers import get_pokemon_by_id, get_pokemon_image_name
from ..helpers.config import get_synced_conf, save_synced_conf
from ..utils import addon_dir
from ..custom_py.path_manager import CustomDialog

from ..features.customization import save_changes


class PokemonCustomizationDialog(CustomDialog):
    """Dialog for customizing individual Pokemon"""

    def __init__(self, pokemon_id: str, parent=None):
        super().__init__(parent or mw)
        self.pokemon_id = pokemon_id
        self.pokemon_data = get_pokemon_by_id(pokemon_id)
        
        if not self.pokemon_data:
            tooltip("Pokemon not found!")
            self.close()
            return
            
        self.setup_ui()
        self.load_current_values()
    
    def setup_ui(self):
        """Setup the dialog UI"""
        self.setWindowTitle(f"Customize Pokémon")
        self.setMinimumWidth(400)
        
        layout = QVBoxLayout()
        
        # Pokemon header with image and name
        header_layout = QHBoxLayout()
        
        # Pokemon image
        self.pokemon_image = QLabel()
        config = mw.addonManager.getConfig(__name__)
        poke_type = config.get("PokeType", True) if config else True
        
        img_folder_name = "pokemon_images" if poke_type else "pokemon_images_static"
        img_name = get_pokemon_image_name(self.pokemon_data)
        img_path = str(addon_dir / img_folder_name / f"{img_name}.webp")
        
        # Consistent bounding box with 10px internal padding
        box_size = 120  # 96 + 10*2 for padding
        img_size = 100   # Actual image area
        self.pokemon_image.setFixedSize(box_size, box_size)
        self.pokemon_image.setStyleSheet("border: 1px solid #ccc; border-radius: 8px;")
        self.pokemon_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pokemon_image.setContentsMargins(10, 10, 10, 10)
        
        # Use QMovie for animated images, QPixmap for static
        if poke_type:
            # Animated image - use QMovie
            self.pokemon_movie = QMovie(img_path)
            self.pokemon_movie.jumpToFrame(0)
            original_size = self.pokemon_movie.currentImage().size()
            if not original_size.isEmpty():
                scaled_size = original_size.scaled(img_size, img_size, Qt.AspectRatioMode.KeepAspectRatio)
                self.pokemon_movie.setScaledSize(scaled_size)
            self.pokemon_image.setMovie(self.pokemon_movie)
            self.pokemon_movie.start()
        else:
            # Static image - use QPixmap
            pixmap = QPixmap(img_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(img_size, img_size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                self.pokemon_image.setPixmap(scaled_pixmap)
        
        header_layout.addWidget(self.pokemon_image)
        
        # Pokemon info
        info_layout = QVBoxLayout()
        
        name = self.pokemon_data.get("nickname") or self.pokemon_data.get("name", "Unknown")
        self.name_label = QLabel(f"<h2>{name}</h2>")
        info_layout.addWidget(self.name_label)
        
        level = self.pokemon_data.get("level", 0)
        self.level_label = QLabel(f"Level: {int(level)}")
        info_layout.addWidget(self.level_label)
        
        info_layout.addStretch()
        header_layout.addLayout(info_layout)
        header_layout.addStretch()
        
        layout.addLayout(header_layout)
        
        # Separator
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(separator)
        
        # Nickname section
        nickname_group = QGroupBox("Nickname")
        nickname_layout = QHBoxLayout()
        
        self.nickname_input = QLineEdit()
        self.nickname_input.setPlaceholderText("Enter a nickname...")
        self.nickname_input.setMaxLength(20)
        nickname_layout.addWidget(self.nickname_input)
        
        self.clear_nickname_btn = QPushButton("Clear")
        self.clear_nickname_btn.clicked.connect(self.clear_nickname)
        nickname_layout.addWidget(self.clear_nickname_btn)
        
        nickname_group.setLayout(nickname_layout)
        layout.addWidget(nickname_group)
        
        # Items section
        items_group = QGroupBox("Items")
        items_layout = QVBoxLayout()
        
        self.everstone_checkbox = QCheckBox("Everstone (Prevents evolution)")
        items_layout.addWidget(self.everstone_checkbox)
        
        self.megastone_checkbox = QCheckBox("Mega Stone (Enables Mega Evolution)")
        items_layout.addWidget(self.megastone_checkbox)
        
        self.alolan_checkbox = QCheckBox("Alolan Passport (Alolan form)")
        items_layout.addWidget(self.alolan_checkbox)
        
        items_group.setLayout(items_layout)
        layout.addWidget(items_group)
        
        # Favorite section
        favorite_group = QGroupBox("Favorite Team")
        favorite_layout = QVBoxLayout()
        
        self.favorite_checkbox = QCheckBox("♥ Mark as Favorite (appears in Favorite Team row)")
        favorite_layout.addWidget(self.favorite_checkbox)
        
        favorite_group.setLayout(favorite_layout)
        layout.addWidget(favorite_group)
        
        # Incubator section (only shown for eggs)
        self.incubator_group = QGroupBox("Egg Incubator")
        incubator_layout = QVBoxLayout()
        self.incubator_checkbox = QCheckBox("Place this egg in the incubator (hatches while studying with your main pal)")
        incubator_layout.addWidget(self.incubator_checkbox)
        self.incubator_group.setLayout(incubator_layout)
        layout.addWidget(self.incubator_group)

        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self._save_changes)
        self.save_btn.setDefault(True)
        button_layout.addWidget(self.save_btn)
        
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def clear_nickname(self):
        """Clear the nickname input"""
        self.nickname_input.clear()

    def load_current_values(self):
        """Load current pokemon values into the form"""
        # Load nickname
        nickname = self.pokemon_data.get("nickname", "")
        self.nickname_input.setText(nickname if nickname else "")
        
        # Load items status (with backwards compatibility for old data)
        items = self.pokemon_data.get("items", {"everstone": False, "megastone": False, "alolan": False})
        self.everstone_checkbox.setChecked(items.get("everstone", False))
        self.megastone_checkbox.setChecked(items.get("megastone", False))
        self.alolan_checkbox.setChecked(items.get("alolan", False))
        
        # Load favorite flag
        self.favorite_checkbox.setChecked(self.pokemon_data.get("is_favorite", False))
        
        # Load incubator state (only relevant if this is an egg)
        is_egg = self.pokemon_data.get("name") == "Egg"
        self.incubator_group.setVisible(is_egg)
        if is_egg:
            conf = get_synced_conf()
            self.incubator_checkbox.setChecked(conf.get("incubator_egg_id") == self.pokemon_id)

    def _save_changes(self):
        save_changes(
            self.pokemon_id, 
            self.nickname_input.text().strip(), 
            self.everstone_checkbox.isChecked(), 
            self.megastone_checkbox.isChecked(), 
            self.alolan_checkbox.isChecked(),
            self.favorite_checkbox.isChecked()
        )

        # Handle incubator toggle for eggs
        is_egg = self.pokemon_data.get("name") == "Egg"
        if is_egg:
            if self.incubator_checkbox.isChecked():
                save_synced_conf("incubator_egg_id", self.pokemon_id)
            else:
                conf = get_synced_conf()
                if conf.get("incubator_egg_id") == self.pokemon_id:
                    save_synced_conf("incubator_egg_id", None)

        self.accept()

def open_pokemon_customization(pokemon_id: str):
    """Open the customization dialog for a specific pokemon"""
    dialog = PokemonCustomizationDialog(pokemon_id, mw)
    dialog.exec()
