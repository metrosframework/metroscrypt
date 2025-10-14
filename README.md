# MetrosCrypt

A modern file encryption/decryption application built with PyQt6.

## Features

- **File Encryption/Decryption**: Support for AES, DES, and RSA encryption
- **Modern UI**: Dark theme with VS Code-inspired file explorer
- **Password Strength Indicator**: Real-time password strength analysis
- **Recent Files**: Quick access to recently opened files
- **Cross-Platform**: Works on Windows, Linux, and macOS

## Installation

### Prerequisites

- Python 3.9 or higher
- pip

#### System Requirements

**Linux:**
```bash
# Ubuntu/Debian
sudo apt-get install python3-pyqt6 libegl1 libxcb-xinerama0

# Fedora/RHEL
sudo dnf install python3-pyqt6 mesa-libEGL
```

**Windows:**
- No additional system packages required

**macOS:**
- No additional system packages required

### Install Dependencies

```bash
pip install -r requirements.txt
```

## Usage

Run the application:

```bash
python3 main.py
```

## Validation

To validate the code without running the GUI (useful in headless environments):

```bash
python3 validate.py
```

## Platform-Specific Features

- **Windows**: Enhanced window styling with custom title bar colors (via `pywinstyles`)
- **Linux/macOS**: Standard Qt Fusion theme

The application automatically detects the platform and applies appropriate styling.

## Development

The application uses:
- **PyQt6** for the GUI framework
- **Qt Fusion** style for consistent cross-platform appearance
- **Custom dark theme** for modern look
- **Platform detection** for OS-specific features

### Code Validation

The `validate.py` script checks:
- Python syntax for all source files
- Cross-platform compatibility
- Proper conditional platform-specific code

## File Structure

- `main.py` - Application entry point with platform detection
- `main_window.py` - Main window and UI layout
- `explorer.py` - Custom file explorer component
- `theme.py` - Dark theme configuration
- `ui/` - UI utility components (scrollbar, search box, etc.)
- `res/` - SVG icons and resources
- `requirements.txt` - Python dependencies
- `validate.py` - Code validation script

## Known Issues

- On headless systems (no display), PyQt6 will fail to import. This is expected behavior.
- The application requires a graphical environment to run.

## License

This project is provided as-is for educational purposes.
