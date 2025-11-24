import json
import os
import time

class BookmarkManager:
    def __init__(self, file_path='bookmarks.json'):
        self.file_path = file_path
        self.bookmarks = []
        self.load_bookmarks()
        self.validate_bookmarks()

    def load_bookmarks(self):
        """Load bookmarks from JSON file"""
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r', encoding='utf-8') as f:
                    self.bookmarks = json.load(f)
            except json.JSONDecodeError:
                self.bookmarks = []
        else:
            self.bookmarks = []

    def save_bookmarks(self):
        """Save bookmarks to JSON file"""
        try:
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump(self.bookmarks, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving bookmarks: {e}")
            return False

    def validate_bookmarks(self):
        """Validate bookmarked files still exist"""
        valid_bookmarks = []
        for bookmark in self.bookmarks:
            if os.path.exists(bookmark['path']):
                valid_bookmarks.append(bookmark)
        self.bookmarks = valid_bookmarks
        self.save_bookmarks()

    def add_bookmark(self, path, note=''):
        """Add a new bookmark"""
        if not os.path.exists(path):
            return False
        
        # Check if already bookmarked
        for bookmark in self.bookmarks:
            if bookmark['path'] == path:
                return False
        
        new_bookmark = {
            'path': path,
            'bookmark_time': time.time(),
            'note': note
        }
        self.bookmarks.append(new_bookmark)
        return self.save_bookmarks()

    def remove_bookmark(self, path):
        """Remove a bookmark"""
        for i, bookmark in enumerate(self.bookmarks):
            if bookmark['path'] == path:
                del self.bookmarks[i]
                return self.save_bookmarks()
        return False

    def update_note(self, path, new_note):
        """Update the note for a bookmark"""
        for bookmark in self.bookmarks:
            if bookmark['path'] == path:
                bookmark['note'] = new_note
                return self.save_bookmarks()
        return False

    def is_bookmarked(self, path):
        """Check if a path is already bookmarked"""
        for bookmark in self.bookmarks:
            if bookmark['path'] == path:
                return True
        return False

    def get_note(self, path):
        """Get the note for a bookmarked path"""
        for bookmark in self.bookmarks:
            if bookmark['path'] == path:
                return bookmark['note']
        return ''

# Create a global instance
bookmark_manager = BookmarkManager()