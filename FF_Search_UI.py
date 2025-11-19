# This source file is a part of File Find made by Pixel-Master
#
# Copyright 2022-2025 Pixel-Master
#
# This software is licensed under the "GPLv3" License as described in the "LICENSE" file,
# which should be included with this package. The terms are also available at
# http://www.gnu.org/licenses/gpl-3.0.html

# This file contains the code for the search-results window

# Imports
import logging
import os
from json import dump, load
from time import perf_counter, ctime, time

# PySide6 Gui Imports
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QMainWindow, QLabel, QFileDialog, \
    QListWidget, QMenu, QWidget, QGridLayout, QHBoxLayout, QScrollArea, QSplitter, QTextEdit

# Projects Libraries
import FF_Additional_UI
import FF_Compare
import FF_Duplicated
import FF_Files
import FF_Main_UI
import FF_Menubar


class SearchWindow:
    def __init__(self, time_dict, matched_list, search_path, cache_file_path, parent):
        # Debug
        logging.info("Setting up Search UI...")

        # Setting search_path and matched_list to a local variable
        self.search_path = search_path
        self.matched_list = matched_list.copy()
        del matched_list

        # Saves Time
        time_dict["time_before_building"] = perf_counter()

        # Window setup
        # Define the window
        self.Search_Results_Window = QMainWindow(parent)
        # Set the Title of the Window
        self.Search_Results_Window.setWindowTitle(f"File Find Search Results | {FF_Files.display_path(search_path)}")
        # Set the start size of the Window, because it's resizable
        self.BASE_WIDTH = 700
        self.BASE_HEIGHT = 700
        self.Search_Results_Window.setBaseSize(self.BASE_WIDTH, self.BASE_HEIGHT)
        # Display the Window
        self.Search_Results_Window.show()

        # Adding Layouts
        # Main Layout
        # Create a central widget
        self.Central_Widget = QWidget(self.Search_Results_Window)
        self.Search_Results_Window.setCentralWidget(self.Central_Widget)
        # Create the main Layout
        self.Search_Results_Layout = QGridLayout(self.Central_Widget)
        self.Search_Results_Layout.setContentsMargins(20, 20, 20, 20)
        self.Search_Results_Layout.setVerticalSpacing(20)

        # Bottom Layout
        self.Bottom_Layout = QHBoxLayout(self.Search_Results_Window)
        self.Bottom_Layout.setContentsMargins(0, 0, 0, 0)
        # Add to main Layout
        self.Search_Results_Layout.addLayout(self.Bottom_Layout, 10, 0, 1, 6)
        # DON'T TRY TO USE LAYOUTS! YOU ARE JUST GOING TO END UP WASTING YOUR TIME!
        # If used File Find crashes with a 'Memory Error' and no further information.
        # I wasted several hours, trying to fix this.
        # Btw, You can fix it with disabling Pythons garbage collection.

        # Seconds needed Label
        seconds_text = QLabel(self.Search_Results_Window)
        # Setting a Font
        seconds_text.setFont(FF_Additional_UI.BOLD_QT_FONT)
        # Displaying
        self.Search_Results_Layout.addWidget(seconds_text, 0, 0)

        # Files found label
        objects_text = QLabel(self.Search_Results_Window)
        objects_text.setText(f"Files found: {len(self.matched_list)}")
        objects_text.setFont(FF_Additional_UI.BOLD_QT_FONT)
        # Displaying
        self.Search_Results_Layout.addWidget(objects_text, 0, 2)

        '''Creating a QScrollArea in which the QListWidget is put. This is because QListWidget.setUniformItemSizes(True)
        allows for insane speed gains (up to 100x), but it makes all item the same size (if they are too long it will
        cut them of) so to profit from the speed gains but at the same time not cutting of the file paths, the
         QListWidget (takes care of vertical scrolling)
        is put into a QScrollArea, which takes care of the horizontal scrolling.'''
        self.result_area = QScrollArea(self.Search_Results_Window)
        # List widget for displaying all found files
        self.result_listbox = QListWidget(self.Search_Results_Window)
        # Place the Listbox in the area
        self.result_area.setWidget(self.result_listbox)
        
        # Create preview panel
        self.preview_widget = QWidget(self.Search_Results_Window)
        self.preview_layout = QGridLayout(self.preview_widget)
        self.preview_widget.setLayout(self.preview_layout)
        
        # Preview header label
        self.preview_header = QLabel(self.preview_widget)
        self.preview_header.setFont(FF_Additional_UI.BOLD_QT_FONT)
        self.preview_header.setStyleSheet("color: #333; padding-bottom: 8px;")
        self.preview_layout.addWidget(self.preview_header, 0, 0)
        
        # Text preview widget
        self.text_preview = QTextEdit(self.preview_widget)
        self.text_preview.setReadOnly(True)
        self.text_preview.setPlaceholderText("Select a file to preview...")
        self.preview_layout.addWidget(self.text_preview, 1, 0)
        
        # Image preview widget
        self.image_preview = QLabel(self.preview_widget)
        self.image_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_preview.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ccc; border-radius: 4px;")
        self.image_preview.hide()
        self.preview_layout.addWidget(self.image_preview, 1, 0)
        
        # Create splitter for上下布局
        self.splitter = QSplitter(self.Search_Results_Window)
        self.splitter.setOrientation(Qt.Orientation.Vertical)
        self.splitter.addWidget(self.result_area)
        self.splitter.addWidget(self.preview_widget)
        # Set initial sizes - 70% top, 30% bottom
        self.splitter.setSizes([int(self.BASE_HEIGHT * 0.7), int(self.BASE_HEIGHT * 0.3)])
        
        # Add splitter to layout
        self.Search_Results_Layout.addWidget(self.splitter, 1, 0, 9, 6)

        # Store the time
        self.search_opened_time = time()

        # Show more time info's
        def show_time_stats():
            # Debug
            logging.debug("Displaying time stats.")

            # Getting the creation time of the cache file which is stored separately
            cache_created_time = "Unknown"
            try:
                with open(FF_Files.get_metadata_file_from_cache_file(cache_file_path)) as time_file:
                    # Load time
                    cache_created_time = ctime(load(time_file)["c_time"])
            except (FileNotFoundError, KeyError):
                pass

            search_opened_time = ctime(self.search_opened_time)

            # Displaying infobox with time info
            FF_Additional_UI.PopUps.show_info_messagebox(
                "Time Stats",
                "Time needed:\n"
                f"Scanning: {round(time_dict['time_searching'], 3)}s\n"
                f"Indexing: {round(time_dict['time_indexing'], 3)}s\n"
                f"Sorting: {round(time_dict['time_sorting'], 3)}s\n"
                f"Creating UI: {round(time_dict['time_building'], 3)}s\n"
                "---------\n"
                f"Total: {round(time_dict['time_total'] + time_dict['time_building'], 3)}s\n\n\n"
                ""
                "Timestamps:\n"
                f"Cache (basis for search results) created:\n{cache_created_time}\n"
                f"Search opened:\n{search_opened_time}",
                self.Search_Results_Window, large=True)

        # Save Search
        def save_search():
            save_dialog = QFileDialog.getSaveFileName(self.Search_Results_Window, "Export File Find Search",
                                                      FF_Files.USER_FOLDER,
                                                      "File Find Search (*.FFSearch);;Plain Text File (*.txt)")
            # Debug
            logging.debug(f"Asked for storage place of search. Got: {save_dialog}")

            if save_dialog[0] == "":
                return

            # Normalize the path and selecting the first item, because it's the path
            save_file = os.path.normpath(save_dialog[0])

            # If the suffix wasn't added, add it
            if not (save_file.endswith(".FFSearch") or save_file.endswith(".txt")):
                if "FFSearch" in save_dialog[1]:
                    save_file += ".FFSearch"
                else:
                    save_file += ".txt"

            if save_file.endswith(".txt"):
                with open(save_file, "w") as export_file:
                    for save_file in self.matched_list:
                        export_file.write(save_file + "\n")
            elif save_file.endswith(".FFSearch"):
                with open(save_file, "w") as export_file:
                    dump(
                        {"VERSION": FF_Files.FF_SEARCH_VERSION,
                         "matched_list": self.matched_list,
                         "marked_files": list(menu_bar.marked_files)}, export_file)

        # Building Menu-bar
        menu_bar = FF_Menubar.MenuBar(
            parent=self.Search_Results_Window,
            listbox=self.result_listbox,
            window="search",
            matched_list=self.matched_list,
            search_path=search_path,
            file_count_text=objects_text,
            save_search=save_search,
            cache_file_path=cache_file_path,
            bottom_layout=self.Bottom_Layout)

        # Debug
        logging.info("Finished Setting up menu-bar")

        # Time stat Button
        show_time = menu_bar.generate_button(
            None, show_time_stats, icon=os.path.join(FF_Files.ASSETS_FOLDER, "Time_button_img_small.png"))
        # Resize
        show_time.setMaximumSize(50, 50)
        # Tooltip
        show_time.setToolTip("Show time stats and time stamps..")
        # Add to Layout
        self.Search_Results_Layout.addWidget(show_time, 0, 1, alignment=Qt.AlignmentFlag.AlignLeft)

        # More Options
        # Options Menu
        options_menu = QMenu(self.Search_Results_Window)

        # Reload Action
        options_menu_reload_action = options_menu.addAction("&Reload")
        options_menu_reload_action.triggered.connect(menu_bar.reload_files)
        # Save Action
        options_menu_save_action = options_menu.addAction("&Save Search")
        options_menu_save_action.triggered.connect(save_search)
        # Separator
        options_menu.addSeparator()
        # Compare Action
        options_menu_compare_action = options_menu.addAction(
            "&Compare to other Search...")
        options_menu_compare_action.triggered.connect(
            lambda: FF_Compare.CompareSearches(self.matched_list, search_path, cache_file_path, menu_bar.marked_files,
                                               self.Search_Results_Window))
        # Separator
        options_menu.addSeparator()
        # Duplicated Action
        options_menu_duplicated_action = options_menu.addAction(
            "&Find duplicated...")
        options_menu_duplicated_action.triggered.connect(
            lambda: FF_Duplicated.DuplicatedSettings(self.Search_Results_Window, search_path, self.matched_list,
                                                     cache_file_path, menu_bar.marked_files))

        # More Options Button
        options_button = menu_bar.generate_button(
            # Displaying the menu at the right position,
            # using the .mapToParent function with the position of the window.
            None, lambda: options_menu.exec(options_button.mapToParent(self.Search_Results_Window.pos())),
            icon=os.path.join(FF_Files.ASSETS_FOLDER, "More_button_img_small.png"))
        # Icon size
        options_button.setIconSize(QSize(50, 50))
        # Resize
        options_button.setMaximumSize(50, 50)
        # Tooltip
        options_button.setToolTip("More options..")
        # Add to Layout
        self.Search_Results_Layout.addWidget(options_button, 0, 5)

        # Compare Button
        compare_button = menu_bar.generate_button(
            None,
            lambda: FF_Compare.CompareSearches(self.matched_list, search_path, cache_file_path, menu_bar.marked_files,
                                               self.Search_Results_Window),
            icon=os.path.join(FF_Files.ASSETS_FOLDER, "Compare_files_img_small.png"))
        # Icon size
        compare_button.setIconSize(QSize(50, 50))
        # Resize
        compare_button.setMaximumSize(50, 50)
        # Tooltip
        compare_button.setToolTip("Compare this search to an other search..")
        # Add to Layout
        self.Search_Results_Layout.addWidget(compare_button, 0, 3)

        # Duplicated Button
        duplicated_button = menu_bar.generate_button(
            None,
            lambda: FF_Duplicated.DuplicatedSettings(self.Search_Results_Window, search_path, self.matched_list,
                                                     cache_file_path, menu_bar.marked_files),
            icon=os.path.join(FF_Files.ASSETS_FOLDER, "Duplicated_files_img_small.png"))
        # Icon size
        duplicated_button.setIconSize(QSize(50, 50))
        # Resize
        duplicated_button.setMaximumSize(50, 50)
        # Tooltip
        duplicated_button.setToolTip("Find duplicated files...")
        # Add to Layout
        self.Search_Results_Layout.addWidget(duplicated_button, 0, 4)

        # Adding every object from matched_list to self.result_listview
        logging.debug("Adding Files to Listbox...")
        # If there was no file found and the list is empty
        if not self.matched_list:
            self.result_listbox.setDisabled(True)
            self.result_listbox.addItem("No file of directory found")
        else:
            # If there is at least one file
            self.result_listbox.addItems(self.matched_list)
            # Setting the row to the first
            self.result_listbox.setCurrentRow(0)

        # Improvements for a faster QListWidget
        '''Created a QScrollArea in which the QListWidget was put. This is because QListWidget.setUniformItemSizes(True)
            allows for insane speed gains (up to 100x), but it makes all item the same length (if they are too long it
            will cut them of) so to profit from the speed gains but at the same time not cutting of the file paths, the
            QListWidget (takes care of vertical scrolling) is put into a QScrollArea, which takes care of
            the horizontal scrolling. QScrollArea.setWidgetResizable() takes care of the dynamic height,
            the minimum size is set to 15px times the number of characters of the longest string. All scrollbars
            except the horizontal of the scroll area are disabled, the vertical scrollbar gets overlapped onto the
            ScrollArea in the main layout. (A bit of a dirty solution)'''
        self.result_area.setWidgetResizable(True)
        self.result_listbox.setUniformItemSizes(True)
        try:
            # Get the longest file, fails if there is no item, and then multiply by font size to get the length
            self.result_listbox.setMinimumWidth(
                len(max(self.matched_list, key=len)) * self.result_listbox.font().pointSize())
        except ValueError:
            pass
        # Setting all the Scrollbars
        self.result_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.result_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.result_listbox.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Moving the Scrollbar into the right place, so it's always visible
        self.Search_Results_Layout.addWidget(self.result_listbox.verticalScrollBar(), 1, 0, 9, 6,
                                             Qt.AlignmentFlag.AlignRight)

        # Action, user choice, on double click
        self.result_listbox.itemDoubleClicked.connect(menu_bar.double_clicking_item)
        # Action, show preview when selection changes
        self.result_listbox.itemSelectionChanged.connect(self.show_preview)
        # Mark the files that need to be marked
        menu_bar.mark_marked_files()

        # The final action run when the UI is build, to measure time properly
        def finish():
            # Update Seconds needed Label
            seconds_text.setText(
                "Time needed: "
                f"{round(time_dict['time_total'] + (perf_counter() - time_dict['time_before_building']), 3)}s")
            seconds_text.adjustSize()

            # Time building UI
            time_dict["time_building"] = perf_counter() - time_dict['time_before_building']

            time_dict["time_total"] = time_dict["time_total"] + time_dict["time_building"]

            # Debug
            logging.info("\nSeconds needed:\n"
                         f"Scanning: {time_dict['time_searching']}\n"
                         f"Indexing: {time_dict['time_indexing']}\n"
                         f"Sorting: {time_dict['time_sorting']}\n"
                         f"Building UI: {time_dict['time_building']}\n"
                         f"Total: {time_dict['time_total']}")

            # Push Notification
            FF_Main_UI.menu_bar_icon.showMessage(
                "File Find - Search finished!", f"Your Search finished!\nin {search_path}",
                QIcon(os.path.join(FF_Files.ASSETS_FOLDER, "Find_button_img_small.png")),
                100000)
            # Update Search indicator
            FF_Main_UI.MainWindow.update_search_status_label()

            logging.info("Finished Building Search-Results-UI!\n")

        # Adding the finish function to the Qt event loop so it measures the time correctly
        QTimer.singleShot(0, finish)
        
    def show_preview(self):
        """Show preview of selected file"""
        # Hide both preview widgets first
        self.text_preview.hide()
        self.image_preview.hide()
        
        selected_items = self.result_listbox.selectedItems()
        if not selected_items:
            self.preview_header.setText("")
            return
            
        file_path = selected_items[0].text()
        
        # Show file name and size in header
        if os.path.isfile(file_path):
            file_name = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)
            # Format file size
            if file_size < 1024:
                size_str = f"{file_size} B"
            elif file_size < 1024 * 1024:
                size_str = f"{round(file_size / 1024, 1)} KB"
            elif file_size < 1024 * 1024 * 1024:
                size_str = f"{round(file_size / (1024 * 1024), 1)} MB"
            else:
                size_str = f"{round(file_size / (1024 * 1024 * 1024), 1)} GB"
            self.preview_header.setText(f"{file_name} ({size_str})")
        else:
            self.preview_header.setText(os.path.basename(file_path))
            self.text_preview.show()
            self.text_preview.setText("Selected item is not a file")
            return
            
        ext = os.path.splitext(file_path)[1].lower()
        
        # Define file extensions
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif']
        text_extensions = ['.txt', '.py', '.cpp', '.h', '.c', '.java', '.js', '.html', '.css', '.json', '.xml']
        
        # Check if it's an image file
        if ext in image_extensions:
            self.show_image_preview(file_path)
        # Check if it's a text file
        elif ext in text_extensions:
            self.show_text_preview(file_path)
        else:
            # For other file types
            self.text_preview.show()
            self.text_preview.setText(f"Preview not available for .{ext[1:]} files")
            
    def show_text_preview(self, file_path):
        """Show text preview of file"""
        try:
            # Read only first 1000 characters to prevent UI freeze
            with open(file_path, 'rb') as f:
                content_bytes = f.read(1000)
                
            # Try UTF-8 first with error replacement
            try:
                content = content_bytes.decode('utf-8', errors='replace')
                encoding = 'UTF-8'
            except UnicodeDecodeError:
                # Try GBK with error replacement
                try:
                    content = content_bytes.decode('gbk', errors='replace')
                    encoding = 'GBK'
                except UnicodeDecodeError:
                    # Try UTF-16 with error replacement
                    try:
                        content = content_bytes.decode('utf-16', errors='replace')
                        encoding = 'UTF-16'
                    except UnicodeDecodeError:
                        content = "Unable to decode file content"
                        encoding = 'Unknown'
            
            self.text_preview.show()
            self.text_preview.setText(f"Encoding: {encoding}\n\n" + content)
            
        except Exception as e:
            self.text_preview.show()
            self.text_preview.setText(f"Error reading file: {str(e)}")
            
    def show_image_preview(self, file_path):
        """Show image preview of file"""
        try:
            pixmap = QPixmap(file_path)
            if pixmap.isNull():
                self.text_preview.show()
                self.text_preview.setText("Unable to load image")
                return
            
            # Scale image to fit the preview area while maintaining aspect ratio
            preview_size = self.image_preview.size()
            scaled_pixmap = pixmap.scaled(preview_size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            
            self.image_preview.setPixmap(scaled_pixmap)
            self.image_preview.show()
            
        except Exception as e:
            self.text_preview.show()
            self.text_preview.setText(f"Error loading image: {str(e)}")
