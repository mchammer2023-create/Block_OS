#!/usr/bin/env python3
"""
Generate BlockOS UI sound effects as WAV files.
Original 8-bit style sounds for click, notification, block place, block break.
Run with: python3 generate_sounds.py
"""

import struct
import math
import wave
import os

# Audio parameters
SAMPLE_RATE = 44100
BIT_DEPTH = 16
MAX_AMPLITUDE = 32767

def write_wav(filename, samples):
    """Write samples to a WAV file."""
    with wave.open(filename, 'wb') as wav:
        wav.setnchannels(1)  # Mono
        wav.setsampwidth(BIT_DEPTH // 8)
        wav.setframerate(SAMPLE_RATE)
        # Convert float samples to 16-bit PCM
        data = b''.join(struct.pack('<h', int(max(-MAX_AMPLITUDE, min(MAX_AMPLITUDE, s * MAX_AMPLITUDE)))) for s in samples)
        wav.writeframes(data)
    print(f"Generated {filename} ({len(samples)/SAMPLE_RATE:.2f}s)")

def generate_tone(frequency, duration, volume=0.3, wave_type='sine', fade_out=True):
    """Generate a tone with specified parameters."""
    samples = []
    num_samples = int(SAMPLE_RATE * duration)

    for i in range(num_samples):
        t = i / SAMPLE_RATE
        phase = 2 * math.pi * frequency * t

        if wave_type == 'sine':
            sample = math.sin(phase)
        elif wave_type == 'square':
            sample = 1.0 if math.sin(phase) > 0 else -1.0
        elif wave_type == 'triangle':
            sample = 2 * abs(2 * (t * frequency - math.floor(t * frequency + 0.5))) - 1
        elif wave_type == 'sawtooth':
            sample = 2 * (t * frequency - math.floor(t * frequency + 0.5))
        else:
            sample = math.sin(phase)

        # Apply volume envelope
        if fade_out:
            envelope = 1.0 - (t / duration)
            sample *= envelope * envelope  # Quadratic fade
        sample *= volume
        samples.append(sample)

    return samples

def generate_click():
    """Sharp click sound - short square wave."""
    # Two quick beeps
    samples = []
    for freq in [1000, 600]:
        samples.extend(generate_tone(freq, 0.04, 0.15, 'square'))
        samples.extend([0.0] * int(SAMPLE_RATE * 0.02))  # Gap
    return samples

def generate_notification():
    """Pleasant notification - ascending major triad."""
    samples = []
    # C5, E5, G5 (C major triad)
    for freq, dur in [(523.25, 0.12), (659.25, 0.12), (783.99, 0.18)]:
        samples.extend(generate_tone(freq, dur, 0.12, 'sine'))
    return samples

def generate_block_place():
    """Block placement sound - low pop."""
    samples = []
    # Quick downward sweep
    for i in range(int(SAMPLE_RATE * 0.1)):
        t = i / SAMPLE_RATE
        freq = 300 * (1 - t * 5)  # 300Hz down to lower
        phase = 2 * math.pi * freq * t
        sample = math.sin(phase) * (1 - t * 10) * 0.15
        samples.append(sample)
    return samples

def generate_block_break():
    """Block breaking sound - crunch."""
    samples = []
    # Noise burst with downward pitch
    for i in range(int(SAMPLE_RATE * 0.15)):
        t = i / SAMPLE_RATE
        # Mix of noise and tone
        noise = (hash(str(i)) % 1000) / 500 - 1.0
        freq = 150 * (1 - t * 6)
        phase = 2 * math.pi * freq * t
        tone = math.sin(phase) * 0.3
        sample = (noise * 0.7 + tone * 0.3) * (1 - t * 6) * 0.1
        samples.append(sample)
    return samples

def generate_startup():
    """System startup - ascending arpeggio."""
    samples = []
    notes = [261.63, 329.63, 392.00, 523.25, 659.25, 783.99]  # C4, E4, G4, C5, E5, G5
    for freq in notes:
        samples.extend(generate_tone(freq, 0.08, 0.1, 'triangle'))
    return samples

def generate_shutdown():
    """System shutdown - descending arpeggio."""
    samples = []
    notes = [783.99, 659.25, 523.25, 392.00, 329.63, 261.63]  # Descending
    for freq in notes:
        samples.extend(generate_tone(freq, 0.08, 0.1, 'triangle'))
    return samples

def main():
    output_dir = os.path.dirname(os.path.abspath(__file__))

    sounds = {
        'click.wav': generate_click(),
        'notification.wav': generate_notification(),
        'block-place.wav': generate_block_place(),
        'block-break.wav': generate_block_break(),
        'startup.wav': generate_startup(),
        'shutdown.wav': generate_shutdown(),
    }

    for filename, samples in sounds.items():
        filepath = os.path.join(output_dir, filename)
        write_wav(filepath, samples)

    # Also create OGA versions info
    print("\nWAV files generated. For production, convert to OGA (OGG) format:")
    print("  for f in *.wav; do ffmpeg -i \"$f\" -c:a libvorbis -q:a 4 \"${f%.wav}.oga\"; done")
    print("\nOr use the Web Audio API in greeter.js for synthetic sounds (already implemented).")

if __name__ == '__main__':
    main()