import json
import os
from datetime import datetime

class BookmarkManager:
    def __init__(self, file_path='bookmarks.json'):
        self.file_path = file_path
        self.bookmarks = self._load_bookmarks()
        self._validate_bookmarks()

    def _load_bookmarks(self):
        """Load bookmarks from JSON file"""
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return []
        return []

    def _save_bookmarks(self):
        """Save bookmarks to JSON file"""
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump(self.bookmarks, f, ensure_ascii=False, indent=4)

    def _validate_bookmarks(self):
        """Validate existing bookmarks (check if files still exist)"""
        valid_bookmarks = []
        for bookmark in self.bookmarks:
            if os.path.exists(bookmark['path']):
                valid_bookmarks.append(bookmark)
        self.bookmarks = valid_bookmarks
        self._save_bookmarks()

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
            'bookmark_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'note': note
        }
        self.bookmarks.append(new_bookmark)
        self._save_bookmarks()
        return True

    def remove_bookmark(self, path):
        """Remove a bookmark"""
        initial_length = len(self.bookmarks)
        self.bookmarks = [b for b in self.bookmarks if b['path'] != path]
        self._save_bookmarks()
        return len(self.bookmarks) != initial_length

    def update_note(self, path, new_note):
        """Update note for a bookmark"""
        for bookmark in self.bookmarks:
            if bookmark['path'] == path:
                bookmark['note'] = new_note
                self._save_bookmarks()
                return True
        return False

    def is_bookmarked(self, path):
        """Check if a path is bookmarked"""
        return any(b['path'] == path for b in self.bookmarks)

    def get_bookmark(self, path):
        """Get bookmark details for a path"""
        for bookmark in self.bookmarks:
            if bookmark['path'] == path:
                return bookmark
        return None

    def get_all_bookmarks(self):
        """Get all bookmarks"""
        return self.bookmarks.copy()

# Create a global instance
bookmark_manager = BookmarkManager()
