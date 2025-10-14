#!/usr/bin/env python3
"""
Validation script for metroscrypt application.
This script checks code syntax and structure without requiring a display.
"""

import ast
import sys
import os

def validate_python_file(filepath):
    """Validate Python file syntax."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            code = f.read()
        ast.parse(code)
        return True, "OK"
    except SyntaxError as e:
        return False, f"Syntax error: {e}"
    except Exception as e:
        return False, f"Error: {e}"

def main():
    """Main validation function."""
    files_to_check = [
        'main.py',
        'main_window.py',
        'theme.py',
        'explorer.py',
        'ui/config.py',
        'ui/constants.py',
        'ui/custom_scrollbar.py',
        'ui/search_box.py',
        'ui/style_menu.py',
        'ui/window_state_manager.py',
    ]
    
    print("Validating Python files...")
    print("-" * 60)
    
    all_valid = True
    for filepath in files_to_check:
        if os.path.exists(filepath):
            valid, message = validate_python_file(filepath)
            status = "✓" if valid else "✗"
            print(f"{status} {filepath:40} {message}")
            if not valid:
                all_valid = False
        else:
            print(f"✗ {filepath:40} File not found")
            all_valid = False
    
    print("-" * 60)
    
    # Check requirements.txt
    if os.path.exists('requirements.txt'):
        print("✓ requirements.txt exists")
    else:
        print("✗ requirements.txt not found")
        all_valid = False
    
    # Check for cross-platform compatibility
    print("\nCross-platform compatibility checks...")
    with open('main.py', 'r') as f:
        main_content = f.read()
        if 'platform.system()' in main_content:
            print("✓ Platform detection implemented")
        else:
            print("✗ Platform detection missing")
            all_valid = False
            
        if 'pywinstyles' in main_content and 'Windows' in main_content:
            print("✓ Windows-specific code is conditional")
        else:
            print("⚠ Warning: Check Windows-specific code")
    
    print("-" * 60)
    
    if all_valid:
        print("\n✓ All validation checks passed!")
        return 0
    else:
        print("\n✗ Some validation checks failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())
