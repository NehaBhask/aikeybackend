"""Test FeatureFlags loading"""
from config.features import FeatureFlags

try:
    features = FeatureFlags()
    print("✓ FeatureFlags loaded successfully!")
    print(f"  MOOD_ESTIMATION: {features.MOOD_ESTIMATION}")
    print(f"  VOICE_INPUT: {features.VOICE_INPUT}")
except Exception as e:
    print(f"✗ FeatureFlags failed to load:")
    print(f"  Error: {e}")
