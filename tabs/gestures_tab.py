from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QGridLayout,
                               QScrollArea, QFrame, QPushButton, QSizePolicy,
                               QHBoxLayout, QDialog, QLineEdit, QSpinBox,
                               QColorDialog, QMessageBox)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont, QColor
import random
import os
import json


class GesturesTab(QWidget):
    def __init__(self, parent=None, app_controller=None):
        super().__init__(parent)
        self.app_controller = app_controller
        # Check if we're in learner mode via app_controller
        self.is_learner_mode = getattr(app_controller, 'is_learner_mode', False)
        # Define the base directory for gesture categories
        self.base_categories_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "gesture_categories")
        # Create base directory if it doesn't exist
        os.makedirs(self.base_categories_dir, exist_ok=True)

        self.gesture_categories = self.load_initial_categories()
        self.setup_ui()
        self.populate_category_grid(self.gesture_categories)

    def load_initial_categories(self):
        """
        Loads categories from the file system. Creates initial categories if none exist.
        """
        categories = []

        # Check if base directory exists and has category folders
        if os.path.exists(self.base_categories_dir):
            for item in os.listdir(self.base_categories_dir):
                category_path = os.path.join(self.base_categories_dir, item)
                if os.path.isdir(category_path):
                    # Look for category info file
                    info_file = os.path.join(category_path, "category_info.json")
                    if os.path.exists(info_file):
                        try:
                            with open(info_file, 'r', encoding='utf-8') as f:
                                category_data = json.load(f)
                                categories.append(category_data)
                        except Exception as e:
                            print(f"Error loading category info for {item}: {e}")
                    else:
                        # Create basic category info if missing
                        category_data = {
                            "name": item,
                            "count": self.count_gestures_in_category(category_path),
                            "color": f"#{random.randint(0, 0xFFFFFF):06x}",
                            "folder_name": item
                        }
                        categories.append(category_data)
                        self.save_category_info(category_path, category_data)

        # If no categories exist, create default ones
        if not categories:
            categories = self.create_default_categories()

        return categories

    def create_default_categories(self):
        """Creates default categories if none exist."""
        default_categories = [
            {"name": "Alphabet (A-Z)", "count": 26, "color": "#007BFF", "folder_name": "alphabet"},
            {"name": "Numbers (0-9)", "count": 10, "color": "#28A745", "folder_name": "numbers"},
            {"name": "Greetings", "count": 12, "color": "#DC3545", "folder_name": "greetings"},
        ]

        for category in default_categories:
            self.create_category_folder(category)

        return default_categories

    def create_category_folder(self, category_data):
        """Creates a folder for a category and saves its info."""
        # Create folder-safe name
        folder_name = category_data.get("folder_name",
                                        category_data["name"].lower().replace(" ", "_").replace("(", "").replace(")",
                                                                                                                 ""))
        category_path = os.path.join(self.base_categories_dir, folder_name)

        # Create the folder
        os.makedirs(category_path, exist_ok=True)

        # Update folder name in category data
        category_data["folder_name"] = folder_name

        # Save category info
        self.save_category_info(category_path, category_data)

        return category_path

    def save_category_info(self, category_path, category_data):
        """Saves category information to a JSON file in the category folder."""
        info_file = os.path.join(category_path, "category_info.json")
        try:
            with open(info_file, 'w', encoding='utf-8') as f:
                json.dump(category_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving category info: {e}")

    def count_gestures_in_category(self, category_path):
        """Counts the number of gesture files in a category folder."""
        count = 0
        try:
            # Count files (excluding the category_info.json and other system files)
            for item in os.listdir(category_path):
                item_path = os.path.join(category_path, item)
                if os.path.isfile(item_path) and item != "category_info.json":
                    # You can add more specific file extensions here if needed
                    count += 1
        except Exception as e:
            print(f"Error counting gestures in {category_path}: {e}")

        return count

    def setup_ui(self):
        # --- Main Layout ---
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 30, 40, 30)
        main_layout.setSpacing(20)

        # --- Header Section ---
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(15)

        # Title
        header_label = QLabel("Hand Gestures 🤟")
        header_label.setStyleSheet("color: #0057A8; font-size: 32px; font-weight: bold;")
        header_layout.addWidget(header_label)

        # Dynamic Add Button - ONLY SHOW FOR ADMIN (not learner mode)
        if not self.is_learner_mode:
            self.add_category_button = QPushButton("➕ Add New Category")
            self.add_category_button.setStyleSheet("""
                QPushButton {
                    background-color: #FF9800;
                    color: white;
                    border: none;
                    padding: 10px 15px;
                    border-radius: 8px;
                    font-weight: bold;
                    font-size: 14px;
                }
                QPushButton:hover {
                    background-color: #F57C00;
                }
            """)
            self.add_category_button.clicked.connect(self.show_add_category_dialog)
            self.add_category_button.setCursor(Qt.CursorShape.PointingHandCursor)
            header_layout.addWidget(self.add_category_button)

        main_layout.addLayout(header_layout)

        # Description text changes based on mode
        if self.is_learner_mode:
            desc_text = "Explore different categories of hand gestures, typically used in sign language."
        else:
            desc_text = "Explore different categories of hand gestures, typically used in sign language. Use the '+' button to define your own custom categories."

        desc_label = QLabel(desc_text)
        desc_label.setStyleSheet("color: #666666; font-size: 14px;")
        desc_label.setWordWrap(True)
        main_layout.addWidget(desc_label)

        # --- Content Area (Scrollable) ---
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        main_layout.addWidget(scroll_area)

        # --- Container for the Grid ---
        self.category_container = QWidget()
        self.category_grid_layout = QGridLayout(self.category_container)
        self.category_grid_layout.setContentsMargins(0, 10, 0, 0)
        self.category_grid_layout.setHorizontalSpacing(20)
        self.category_grid_layout.setVerticalSpacing(20)
        self.category_container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)

        scroll_area.setWidget(self.category_container)

    def clear_category_grid(self):
        """Removes all widgets from the grid layout."""
        while self.category_grid_layout.count():
            item = self.category_grid_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def populate_category_grid(self, categories):
        """Clears the grid and then recreates category cards."""
        self.clear_category_grid()

        column = 0
        row = 0
        max_cols = 3  # Maximum number of columns

        for category_data in categories:
            card = self.create_category_card(
                category_data['name'],
                category_data['count'],
                category_data['color']
            )
            self.category_grid_layout.addWidget(card, row, column)

            # Move to the next position in the grid
            column += 1
            if column >= max_cols:
                column = 0
                row += 1

        # Add a final stretch to ensure cards are aligned to the top-left
        if column != 0:
            self.category_grid_layout.setColumnStretch(max_cols, 1)
        self.category_grid_layout.setRowStretch(row, 1)

    def create_category_card(self, name, count, color_code):
        """Creates a stylized clickable widget for a single gesture category."""
        card_widget = QWidget()
        card_widget.setObjectName("CategoryCard")
        # Base styling for the card container
        card_widget.setStyleSheet(f"""
            #CategoryCard {{
                border: 1px solid #E0E0E0;
                border-radius: 10px;
                background-color: #FFFFFF;
                padding: 15px;
            }}
            #CategoryCard:hover {{
                border: 2px solid {color_code};
                background-color: #F8F9FA;
            }}
        """)
        card_widget.setCursor(Qt.CursorShape.PointingHandCursor)
        card_widget.setMinimumSize(QSize(180, 100))
        card_widget.setMaximumHeight(160)

        card_layout = QVBoxLayout(card_widget)
        card_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        card_layout.setContentsMargins(15, 15, 15, 15)
        card_layout.setSpacing(8)

        # Category Name
        name_label = QLabel(name)
        name_label.setStyleSheet(f"color: {color_code}; font-size: 20px; font-weight: bold;")
        name_label.setWordWrap(True)
        card_layout.addWidget(name_label)

        # Gesture Count
        count_label = QLabel(f"{count} gestures to learn")
        count_label.setStyleSheet("color: #6C757D; font-size: 13px;")
        card_layout.addWidget(count_label)

        card_layout.addStretch(1)

        # Call to action button
        view_button = QPushButton("View Gestures →")
        view_button.setStyleSheet(f"""
            QPushButton {{
                background-color: {color_code};
                color: white;
                border: none;
                padding: 6px 12px;
                border-radius: 5px;
                font-weight: 500;
                font-size: 13px;
            }}
            QPushButton:hover {{
                background-color: {QColor(color_code).darker(120).name()};
            }}
        """)
        view_button.clicked.connect(lambda: self.open_category(name))
        card_layout.addWidget(view_button)

        return card_widget

    def open_category(self, category_name):
        """Handler for when a category card is clicked."""
        # Find the category data
        category_data = next((cat for cat in self.gesture_categories if cat['name'] == category_name), None)
        if category_data:
            folder_path = os.path.join(self.base_categories_dir, category_data.get('folder_name', ''))
            QMessageBox.information(self, "Category Clicked",
                                    f"You clicked on the '{category_name}' category.\n"
                                    f"Folder location: {folder_path}\n"
                                    f"This would open a detailed gesture list.")
        else:
            QMessageBox.warning(self, "Error", f"Category '{category_name}' not found.")

    # ----------------------------------------------------------------------
    # DYNAMIC ADDITION LOGIC (Only available in Admin mode)
    # ----------------------------------------------------------------------

    def show_add_category_dialog(self):
        """Presents a dialog box to the user for creating a new category."""
        # Double check we're not in learner mode (shouldn't happen due to UI, but just in case)
        if self.is_learner_mode:
            QMessageBox.warning(self, "Access Denied", "Learners cannot add new categories.")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Add New Gesture Category")
        dialog.setFixedSize(400, 300)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        # --- Name Input ---
        layout.addWidget(QLabel("Category Name:"))
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("e.g., Household Items")
        layout.addWidget(self.name_input)

        # --- Count Input ---
        layout.addWidget(QLabel("Number of Gestures (Placeholder):"))
        self.count_input = QSpinBox()
        self.count_input.setRange(1, 1000)
        self.count_input.setValue(1)
        layout.addWidget(self.count_input)

        # --- Color Picker ---
        color_layout = QHBoxLayout()
        color_layout.addWidget(QLabel("Category Color:"))
        self.color_preview = QLabel("   ")
        self.color_preview.setFixedSize(50, 25)

        # Start with a random appealing color
        initial_color = f"#{random.randint(0, 0xFFFFFF):06x}"
        self.selected_color = initial_color
        self.color_preview.setStyleSheet(f"background-color: {self.selected_color}; border: 1px solid #999;")

        color_layout.addWidget(self.color_preview)

        color_button = QPushButton("Pick Color")
        color_button.clicked.connect(self.pick_color)
        color_layout.addWidget(color_button)
        color_layout.addStretch(1)
        layout.addLayout(color_layout)

        layout.addStretch(1)

        # --- Action Buttons ---
        button_layout = QHBoxLayout()
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(dialog.reject)
        button_layout.addWidget(cancel_button)

        add_button = QPushButton("Create Category")
        add_button.setStyleSheet("background-color: #0057A8; color: white;")
        add_button.clicked.connect(lambda: self.handle_add_category(dialog))
        button_layout.addWidget(add_button)

        layout.addLayout(button_layout)

        dialog.exec()

    def pick_color(self):
        """Opens the system color dialog to choose a category color."""
        color = QColorDialog.getColor(QColor(self.selected_color))
        if color.isValid():
            self.selected_color = color.name()
            self.color_preview.setStyleSheet(f"background-color: {self.selected_color}; border: 1px solid #999;")

    def handle_add_category(self, dialog):
        """Validates input and adds the new category with a real folder."""
        name = self.name_input.text().strip()
        count = self.count_input.value()
        color = self.selected_color

        if not name:
            QMessageBox.warning(dialog, "Input Error", "Category Name cannot be empty.")
            return

        if any(c['name'].lower() == name.lower() for c in self.gesture_categories):
            QMessageBox.warning(dialog, "Input Error", "A category with this name already exists.")
            return

        # Create the new category data
        new_category = {
            "name": name,
            "count": count,
            "color": color
        }

        # Create the actual folder for the category
        category_path = self.create_category_folder(new_category)

        if not category_path:
            QMessageBox.critical(dialog, "Error", f"Failed to create folder for category '{name}'.")
            return

        # Add the new category to the list
        self.gesture_categories.append(new_category)

        # Redraw the entire grid to include the new category
        self.populate_category_grid(self.gesture_categories)

        dialog.accept()
        QMessageBox.information(self, "Success",
                                f"Category '{name}' added successfully!\n"
                                f"Folder created at: {category_path}")