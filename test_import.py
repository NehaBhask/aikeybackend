"""Quick test to import main and see startup errors"""
import sys
sys.path.insert(0, '.')

try:
    print("Importing main...")
    import main
    print("✓ Main imported successfully!")
except Exception as e:
    print(f"✗ Error during import: {e}")
    import traceback
    traceback.print_exc()
