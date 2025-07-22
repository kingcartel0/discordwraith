#!/usr/bin/env python3
"""
Force clear all caches for lootbox system updates
"""
import os
import shutil
import glob

def clear_all_caches():
    """Clear all possible caches"""
    print("🧹 CLEARING ALL CACHES FOR LOOTBOX UPDATES...")
    
    # Clear Python cache files
    for root, dirs, files in os.walk('.'):
        for dir_name in dirs:
            if dir_name == '__pycache__':
                cache_path = os.path.join(root, dir_name)
                print(f"Clearing Python cache: {cache_path}")
                try:
                    shutil.rmtree(cache_path)
                except Exception as e:
                    print(f"Error clearing {cache_path}: {e}")
    
    # Clear .pyc files
    pyc_files = glob.glob('**/*.pyc', recursive=True)
    for pyc_file in pyc_files:
        try:
            os.remove(pyc_file)
            print(f"Removed: {pyc_file}")
        except Exception as e:
            print(f"Error removing {pyc_file}: {e}")
    
    # Clear any generated animation files
    animation_patterns = [
        'lootbox_*.gif',
        'animation_*.gif', 
        'spinning_*.gif',
        'winner_*.png'
    ]
    
    for pattern in animation_patterns:
        files = glob.glob(pattern)
        for file in files:
            try:
                os.remove(file)
                print(f"Removed animation file: {file}")
            except Exception as e:
                print(f"Error removing {file}: {e}")
    
    # Clear artwork cache directories if they exist
    cache_dirs = [
        'generated_artwork',
        'artwork_cache',
        'animation_cache'
    ]
    
    for cache_dir in cache_dirs:
        if os.path.exists(cache_dir):
            try:
                shutil.rmtree(cache_dir)
                print(f"Cleared cache directory: {cache_dir}")
            except Exception as e:
                print(f"Error clearing {cache_dir}: {e}")
    
    print("✅ ALL CACHES CLEARED - READY FOR FRESH LOOTBOX ANIMATIONS!")

if __name__ == "__main__":
    clear_all_caches()