# ChronoCut - Change Log

## Version 2.0 - Enhanced Features (May 25, 2025)

### ✅ COMPLETED MODIFICATIONS

#### 1. Enhanced Time Parsing Support
- **Feature**: Modified `time_str_to_seconds()` function to support both comma (`,`) and period (`.`) as decimal separators
- **Implementation**: Added `time_str.replace(',', '.')` normalization
- **Benefit**: Users can now input timestamps using either European (00:01:23,456) or American (00:01:23.456) decimal notation
- **Testing**: Verified with test cases showing identical parsing results for both formats

#### 2. Quick Launch Method
- **Feature**: Created `Chronocut.bat` batch file for quick application launching
- **Implementation**: 
  - Batch file with proper directory handling
  - Error checking and user-friendly messages
  - Window title set to "ChronoCut"
  - Pause on error for debugging
- **Usage**: Double-click `Chronocut.bat` or run `.\Chronocut.bat` from PowerShell

#### 3. Comprehensive Settings Memory System
- **Feature**: Added `ConfigManager` class for persistent configuration storage
- **Settings Saved**:
  - Output directory path
  - Video format preference (mp4, avi, mkv, etc.)
  - Quality settings (CRF values)
  - Filename prefix
  - Window size and position
  - Last used video directory
  - Timestamp text (optional)

#### 4. Smart Configuration Management
- **Auto-Save**: Settings automatically saved with 500ms delay to prevent excessive file I/O
- **Memory Features**:
  - Remembers last video directory for Browse dialog
  - Retains output directory preference
  - Saves window geometry between sessions
  - Optional timestamp text persistence
- **Config File**: `config.json` (auto-generated) with example in `config_example.json`

#### 5. Enhanced User Experience
- **GUI Updates**: 
  - Updated instructions to show support for both decimal separators
  - Format example: "00:01:23.456 or 00:01:23,456"
- **Automatic Loading**: Application loads previous settings on startup
- **Graceful Closing**: Settings saved when application is closed

### 📁 FILE STRUCTURE
```
Chronocut/
├── Chronocut.py          # Main application (enhanced)
├── Chronocut.bat         # Quick launcher
├── config.json           # Auto-generated user settings
└── config_example.json   # Configuration reference
```

### 🔧 TECHNICAL IMPROVEMENTS
1. **Import Addition**: Added `import json` for configuration handling
2. **Class Addition**: New `ConfigManager` class for settings persistence
3. **Method Enhancements**: Enhanced `__init__`, `browse_video`, `browse_output_dir` methods
4. **New Methods**: Added `save_config_delayed`, `on_config_change`, `on_timestamps_change`, `on_closing`
5. **Error Handling**: Robust config loading with fallback to defaults

### 📋 TESTING RESULTS
- ✅ Syntax errors resolved
- ✅ Time parsing works with both decimal separators
- ✅ Configuration system functional (config.json created and updated)
- ✅ Application launches successfully
- ✅ All dependencies (tkinter, moviepy) working

### 🚀 USAGE NOTES
1. **Time Format**: Use either `00:01:23.456` or `00:01:23,456` for milliseconds
2. **Quick Launch**: Use `Chronocut.bat` for easy access
3. **Settings**: All preferences automatically remembered between sessions
4. **Config Reset**: Delete `config.json` to reset to defaults

### 📝 CONFIGURATION EXAMPLE
```json
{
  "last_video_dir": "C:\\Users\\MAX\\Videos",
  "output_dir": "C:\\Users\\MAX\\Desktop\\output",
  "output_format": "mp4",
  "output_quality": "23",
  "output_prefix": "cut_",
  "window_geometry": "650x620+100+100",
  "remember_last_timestamps": true,
  "last_timestamps": "00:01:00.000 --> 00:02:00.000"
}
```

All requested modifications have been successfully implemented and tested!
