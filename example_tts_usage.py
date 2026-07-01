"""Example usage of the TTS service."""

import sys
sys.path.insert(0, ".")

from app.core.tts import tts_service


def main():
    print("TTS Service Status:")
    print(f"  Available: {tts_service.is_available()}")
    print(f"  Backends: {tts_service.get_available_backends()}\n")

    text = "Hello, I am Nexus, your AI assistant."
    print(f"Synthesizing: '{text}'")

    # Method 1: Get audio bytes
    audio_bytes = tts_service.synthesize_to_bytes(text)
    if audio_bytes:
        print(f"  Generated {len(audio_bytes)} bytes of audio")
    else:
        print("  Failed to generate audio (TTS may not be configured)")
        return

    # Method 2: Save to file
    output_path = "example_output.wav"
    success = tts_service.synthesize_to_file(text, output_path)
    if success:
        print(f"  Saved audio to: {output_path}")
    else:
        print("  Failed to save audio to file")


if __name__ == "__main__":
    main()