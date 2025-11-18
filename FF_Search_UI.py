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
import threading
from json import dump, load
from time import perf_counter, ctime, time

# PySide6 Gui Imports
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMainWindow, QLabel, QFileDialog, \
    QListWidget, QMenu, QWidget, QGridLayout, QHBoxLayout, QScrollArea

# Matplotlib imports
from matplotlib.figure import Figure
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge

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
        self.original_matched_list = self.matched_list.copy()  # Save original list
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

        # ------------------- Visual Dashboard -------------------
        # Create dashboard widget
        self.dashboard_widget = QWidget(self.Search_Results_Window)
        self.dashboard_layout = QGridLayout(self.dashboard_widget)
        self.Search_Results_Layout.addWidget(self.dashboard_widget, 1, 6, 9, 3)
        
        # Dashboard title
        dashboard_title = QLabel(self.dashboard_widget)
        dashboard_title.setText("File Type Statistics")
        dashboard_title.setFont(FF_Additional_UI.BOLD_QT_FONT)
        self.dashboard_layout.addWidget(dashboard_title, 0, 0, alignment=Qt.AlignmentFlag.AlignCenter)
        
        # Create matplotlib figure and canvas
        self.figure = Figure(figsize=(5, 5), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.dashboard_layout.addWidget(self.canvas, 1, 0)
        
        # Initialize file type data
        self.file_type_data = self.calculate_file_type_stats()
        
        # Draw initial pie chart
        self.draw_pie_chart()
        
        # Connect click event
        self.canvas.mpl_connect('pick_event', self.on_pie_click)

        '''Creating a QScrollArea in which the QListWidget is put. This is because QListWidget.setUniformItemSizes(True)
        allows for insane speed gains (up to 100x), but it makes all item the same size (if they are too long it will
        cut them of) so to profit from the speed gains but at the same time not cutting of the file paths, the
         QListWidget (takes care of vertical scrolling)
        is put into a QScrollArea, which takes care of the horizontal scrolling.'''
        self.result_area = QScrollArea(self.Search_Results_Window)
        # List widget for displaying all found files
        self.result_listbox = QListWidget(self.Search_Results_Window)
        # Place
        self.Search_Results_Layout.addWidget(self.result_area, 1, 0, 9, 6)
        # Place the Listbox in the area
        self.result_area.setWidget(self.result_listbox)

        # Store the time
        self.search_opened_time = time()

        # Show more time info's
        def show_time_stats():
            # Debug
            logging.debug("Displaying time stats.")

            # Getting the creation time of the cache file which is stored separately
            with open(FF_Files.get_metadata_file_from_cache_file(cache_file_path)) as time_file:
                # Load time
                cache_created_time = ctime(load(time_file)["c_time"])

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

        # Reset button
        self.reset_button = menu_bar.generate_button(
            "重置", self.reset_filter, 
            icon=os.path.join(FF_Files.ASSETS_FOLDER, "Find_button_img_small.png"))
        self.reset_button.setMaximumSize(100, 30)
        self.reset_button.setToolTip("恢复完整搜索结果")
        self.dashboard_layout.addWidget(self.reset_button, 2, 0, alignment=Qt.AlignmentFlag.AlignCenter)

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

        # Export to Excel Button
        def export_to_excel():
            # Debug
            logging.info("Exporting search results to Excel...")
            
            # Show file save dialog
            save_dialog = QFileDialog.getSaveFileName(
                self.Search_Results_Window, "Export to Excel",
                FF_Files.USER_FOLDER, "Excel Files (*.xlsx)"
            )
            
            if save_dialog[0] == "":
                return
            
            save_file = os.path.normpath(save_dialog[0])
            # Ensure the file has the correct extension
            if not save_file.endswith(".xlsx"):
                save_file += ".xlsx"
            
            # Start a new thread to avoid blocking the UI
            def export_thread():
                import pandas as pd
                from FF_Files import get_file_size, conv_file_size
                from time import ctime
                
                # Prepare data for Excel
                data = []
                for file_path in self.matched_list:
                    if os.path.isfile(file_path):
                        filename = os.path.basename(file_path)
                        size_bytes = get_file_size(file_path)
                        size = conv_file_size(size_bytes)
                        mod_time = ctime(os.path.getmtime(file_path))
                        data.append([filename, file_path, size, mod_time])
                
                # Create DataFrame
                df = pd.DataFrame(data, columns=["文件名", "绝对路径", "文件大小", "修改时间"])
                
                # Export to Excel
                df.to_excel(save_file, index=False)
                
                # Show completion message
                FF_Additional_UI.PopUps.show_info_messagebox(
                    "导出完成", f"搜索结果已成功导出到\n{save_file}",
                    self.Search_Results_Window
                )
            
            # Start the export thread
            threading.Thread(target=export_thread, daemon=True).start()
        
        export_button = menu_bar.generate_button(
            None, export_to_excel, icon=os.path.join(FF_Files.ASSETS_FOLDER, "Find_button_img_small.png"))
        # Icon size
        export_button.setIconSize(QSize(50, 50))
        # Resize
        export_button.setMaximumSize(50, 50)
        # Tooltip
        export_button.setToolTip("Export search results to Excel file..")
        # Add to Layout
        self.Search_Results_Layout.addWidget(export_button, 0, 4)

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
        # Mark the files that need to be marked
        menu_bar.mark_marked_files()
        
    def calculate_file_type_stats(self):
        """Calculate file type statistics from matched_list"""
        file_type_counts = {}
        
        # File type mapping for friendly names
        file_type_map = {
            ".jpg": "图片", ".jpeg": "图片", ".png": "图片", ".gif": "图片",
            ".pdf": "PDF", ".docx": "Word", ".doc": "Word",
            ".xlsx": "Excel", ".xls": "Excel",
            ".ppt": "PPT", ".pptx": "PPT",
            ".txt": "文本", ".md": "Markdown", ".rtf": "Rich Text",
            ".py": "Python", ".java": "Java", ".cpp": "C++", ".c": "C", ".js": "JavaScript",
            ".html": "HTML", ".css": "CSS",
            ".zip": "压缩文件", ".rar": "压缩文件", ".7z": "压缩文件",
            ".exe": "可执行文件", ".dll": "DLL",
            ".mp3": "音频", ".wav": "音频", ".ogg": "音频",
            ".mp4": "视频", ".avi": "视频", ".mov": "视频"
        }
        
        for file_path in self.matched_list:
            if os.path.isfile(file_path):
                file_ext = os.path.splitext(file_path)[1].lower() or "(No Extension)"
                # Get friendly name or use extension
                file_type = file_type_map.get(file_ext, file_ext)
                file_type_counts[file_type] = file_type_counts.get(file_type, 0) + 1
        
        return file_type_counts
        
    def draw_pie_chart(self):
        """Draw the pie chart based on file type data"""
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        
        if not self.file_type_data:
            ax.text(0.5, 0.5, 'No file types found', ha='center', va='center')
            self.canvas.draw()
            return
        
        labels = list(self.file_type_data.keys())
        sizes = list(self.file_type_data.values())
        
        # Set Chinese font
        import matplotlib.font_manager as fm
        # Try different Chinese fonts that are commonly available on Windows
        chinese_fonts = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
        selected_font = None
        for font in chinese_fonts:
            if fm.FontProperties(family=font).get_name() == font:
                selected_font = font
                break
        if selected_font:
            plt.rcParams['font.sans-serif'] = [selected_font]
            plt.rcParams['axes.unicode_minus'] = False  # Fix minus sign display
        
        # Draw pie chart with pickable wedges
        # Hide labels by setting labels=None, we'll show them in the legend instead
        wedges, texts, autotexts = ax.pie(
            sizes, labels=None, autopct='%1.1f%%', startangle=90,
            wedgeprops=dict(edgecolor='w'),
            radius=0.8
        )
        
        # Only show percentage for slices larger than 5%
        for autotext, size in zip(autotexts, sizes):
            if size / sum(sizes) * 100 < 5:
                autotext.set_visible(False)
        
        # Add legend
        ax.legend(wedges, labels, loc='center left', bbox_to_anchor=(1, 0.5), fontsize='small')
        
        # Make wedges pickable
        for wedge in wedges:
            wedge.set_picker(True)
        
        ax.axis('equal')  # Equal aspect ratio ensures that pie is drawn as a circle
        self.figure.tight_layout()
        self.canvas.draw()
        
    def on_pie_click(self, event):
        """Handle click event on pie chart"""
        if hasattr(event, 'artist') and isinstance(event.artist, Wedge):
            # Get the index of the clicked wedge
            wedge = event.artist
            wedges = list(wedge.figure.gca().patches)
            index = wedges.index(wedge)
            
            # Get the selected file type
            selected_type = list(self.file_type_data.keys())[index]
            
            # File type mapping for filtering
            file_type_map = {
                "图片": [".jpg", ".jpeg", ".png", ".gif"],
                "PDF": [".pdf"],
                "Word": [".docx", ".doc"],
                "Excel": [".xlsx", ".xls"],
                "PPT": [".ppt", ".pptx"],
                "文本": [".txt"],
                "Markdown": [".md"],
                "Rich Text": [".rtf"],
                "Python": [".py"],
                "Java": [".java"],
                "C++": [".cpp"],
                "C": [".c"],
                "JavaScript": [".js"],
                "HTML": [".html"],
                "CSS": [".css"],
                "压缩文件": [".zip", ".rar", ".7z"],
                "可执行文件": [".exe"],
                "DLL": [".dll"],
                "音频": [".mp3", ".wav", ".ogg"],
                "视频": [".mp4", ".avi", ".mov"]
            }
            
            # Filter the list to show only selected file type
            filtered_list = []
            for file_path in self.original_matched_list:
                if os.path.isfile(file_path):
                    file_ext = os.path.splitext(file_path)[1].lower() or "(No Extension)"
                    
                    # Check if file type matches selected type
                    if selected_type in file_type_map:
                        if file_ext in file_type_map[selected_type]:
                            filtered_list.append(file_path)
                    else:
                        # Handle unknown file types
                        if file_ext == selected_type:
                            filtered_list.append(file_path)
            
            # Update the listbox
            self.result_listbox.clear()
            self.result_listbox.addItems(filtered_list)
            
            # Update the files found count
            objects_text = self.Search_Results_Layout.itemAtPosition(0, 2).widget()
            objects_text.setText(f"Files found: {len(filtered_list)}")
            
    def reset_filter(self):
        """Reset the filter and show all search results"""
        # Update the listbox
        self.result_listbox.clear()
        self.result_listbox.addItems(self.original_matched_list)
        
        # Update the files found count
        objects_text = self.Search_Results_Layout.itemAtPosition(0, 2).widget()
        objects_text.setText(f"Files found: {len(self.original_matched_list)}")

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
