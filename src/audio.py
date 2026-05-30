"""
audio.py — Procedural sound and music generation.
No external audio files needed — everything generated with numpy.
"""

import io
import wave
import struct
import numpy as np

try:
    import pygame
    _PYGAME_AVAILABLE = True
except ImportError:
    _PYGAME_AVAILABLE = False

SAMPLE_RATE = 44100


# ---------------------------------------------------------------------------
# Low-level wave generators
# ---------------------------------------------------------------------------

def sine(freq, duration, vol=0.4, sr=SAMPLE_RATE):
    """Generate a sine wave array (float32)."""
    t = np.linspace(0, duration, int(sr * duration), False, dtype=np.float32)
    return np.sin(2 * np.pi * freq * t).astype(np.float32) * vol


def square(freq, duration, vol=0.3, sr=SAMPLE_RATE):
    """Generate a square wave array (float32)."""
    t = np.linspace(0, duration, int(sr * duration), False, dtype=np.float32)
    return np.sign(np.sin(2 * np.pi * freq * t)).astype(np.float32) * vol


def triangle(freq, duration, vol=0.35, sr=SAMPLE_RATE):
    """Generate a triangle wave array (float32)."""
    t = np.linspace(0, duration, int(sr * duration), False, dtype=np.float32)
    return (2 / np.pi * np.arcsin(np.sin(2 * np.pi * freq * t))).astype(np.float32) * vol


def noise(duration, vol=0.1, sr=SAMPLE_RATE):
    """Generate white noise array (float32)."""
    n = int(sr * duration)
    return (np.random.uniform(-1, 1, n).astype(np.float32) * vol)


def sweep(freq_start, freq_end, duration, vol=0.4, wave_type='sine', sr=SAMPLE_RATE):
    """Frequency sweep from freq_start to freq_end."""
    n = int(sr * duration)
    t = np.linspace(0, duration, n, False, dtype=np.float32)
    freq = np.linspace(freq_start, freq_end, n, dtype=np.float32)
    phase = np.cumsum(2 * np.pi * freq / sr).astype(np.float32)
    if wave_type == 'square':
        return np.sign(np.sin(phase)).astype(np.float32) * vol
    return np.sin(phase).astype(np.float32) * vol


def adsr(arr, attack=0.01, decay=0.05, sustain=0.7, release=0.1, sr=SAMPLE_RATE):
    """Apply ADSR envelope to array."""
    n = len(arr)
    env = np.ones(n, dtype=np.float32)
    a = int(attack * sr)
    d = int(decay * sr)
    r = int(release * sr)
    s = max(0, n - a - d - r)

    if a > 0:
        env[:a] = np.linspace(0, 1, a)
    if d > 0 and a < n:
        end = min(a + d, n)
        env[a:end] = np.linspace(1, sustain, end - a)
    if s > 0:
        start = a + d
        env[start:start + s] = sustain
    if r > 0:
        start = n - r
        if start >= 0:
            env[start:] = np.linspace(sustain, 0, n - start)

    return arr * env


def concat(*arrays):
    """Concatenate multiple arrays."""
    return np.concatenate(arrays).astype(np.float32)


def mix(*arrays):
    """Mix multiple arrays (pad shorter ones with zeros)."""
    max_len = max(len(a) for a in arrays)
    result = np.zeros(max_len, dtype=np.float32)
    for a in arrays:
        result[:len(a)] += a
    return np.clip(result, -1, 1)


# ---------------------------------------------------------------------------
# pygame.mixer helpers
# ---------------------------------------------------------------------------

def _to_stereo_int16(arr):
    """Convert float32 mono array to int16 stereo numpy array."""
    clipped = np.clip(arr, -1, 1)
    mono = (clipped * 32767).astype(np.int16)
    return np.column_stack([mono, mono])


def _make_sound(arr):
    """Create a pygame.mixer.Sound from a float32 array."""
    if not _PYGAME_AVAILABLE:
        return None
    stereo = _to_stereo_int16(arr)
    return pygame.sndarray.make_sound(stereo)


def _array_to_wav_bytes(arr, sr=SAMPLE_RATE):
    """Convert int16 stereo numpy array to in-memory WAV bytes."""
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(arr.tobytes())
    buf.seek(0)
    return buf


# ---------------------------------------------------------------------------
# Sound effect generators
# ---------------------------------------------------------------------------

def make_dot_eat_a():
    """Short high beep A (for alternating dot eat)."""
    arr = adsr(sine(800, 0.05, vol=0.5), attack=0.005, decay=0.01,
               sustain=0.8, release=0.02)
    return _make_sound(arr)


def make_dot_eat_b():
    """Short high beep B (for alternating dot eat)."""
    arr = adsr(sine(600, 0.05, vol=0.5), attack=0.005, decay=0.01,
               sustain=0.8, release=0.02)
    return _make_sound(arr)


def make_pellet_eat():
    """Sweep up 400→1200Hz over 0.2s."""
    arr = adsr(sweep(400, 1200, 0.2, vol=0.5), attack=0.01, decay=0.05,
               sustain=0.6, release=0.08)
    return _make_sound(arr)


def make_ghost_eat():
    """Ascending arpeggio 200, 400, 800 Hz."""
    arr = concat(
        adsr(sine(200, 0.06, vol=0.5), release=0.02),
        adsr(sine(400, 0.06, vol=0.5), release=0.02),
        adsr(sine(800, 0.06, vol=0.5), release=0.02),
    )
    return _make_sound(arr)


def make_death():
    """Descending chromatic run 880→110Hz over 1.2s."""
    arr = adsr(sweep(880, 110, 1.2, vol=0.6, wave_type='square'),
               attack=0.02, decay=0.1, sustain=0.8, release=0.2)
    return _make_sound(arr)


def make_extra_life():
    """Happy ascending jingle."""
    notes = [523, 659, 784, 1047]  # C5 E5 G5 C6
    parts = []
    for freq in notes:
        parts.append(adsr(sine(freq, 0.12, vol=0.45),
                          attack=0.01, decay=0.02, sustain=0.8, release=0.04))
    arr = concat(*parts)
    return _make_sound(arr)


def make_game_start():
    """Classic 4-note intro jingle using square waves."""
    # Classic Pac-Man startup sequence approximation
    seq = [
        (494, 0.12),  # B4
        (494, 0.12),  # B4
        (494, 0.12),  # B4
        (370, 0.09),  # F#4
        (494, 0.09),  # B4
        (587, 0.18),  # D5
        (370, 0.09),  # F#4
        (440, 0.18),  # A4
        (330, 0.09),  # E4
        (415, 0.09),  # Ab4
        (440, 0.18),  # A4
        (349, 0.09),  # F4
        (415, 0.09),  # Ab4
        (440, 0.18),  # A4
        (494, 0.09),  # B4
        (440, 0.09),  # A4
        (415, 0.09),  # Ab4
        (440, 0.28),  # A4
    ]
    parts = []
    for freq, dur in seq:
        note = adsr(square(freq, dur, vol=0.3),
                    attack=0.01, decay=0.02, sustain=0.75, release=0.03)
        # Short silence between notes
        silence = np.zeros(int(SAMPLE_RATE * 0.01), dtype=np.float32)
        parts.append(concat(note, silence))
    arr = concat(*parts)
    return _make_sound(arr)


# ---------------------------------------------------------------------------
# Background music
# ---------------------------------------------------------------------------

def make_bg_music():
    """
    Generate a looping 4-bar chip-tune and return an io.BytesIO WAV buffer.
    Pattern: C major arpeggio with bass line.
    """
    bpm = 160
    beat = 60.0 / bpm
    eighth = beat / 2
    sr = SAMPLE_RATE

    # Bass line: C2, G2, A2, E2 pattern
    bass_notes = [65, 98, 110, 82, 65, 98, 110, 82,
                  65, 98, 110, 82, 65, 98, 110, 82]
    # Melody arpeggio: C4, E4, G4, C5, G4, E4 pattern
    melody_notes = [262, 330, 392, 523, 392, 330, 262, 330,
                    392, 523, 392, 330, 262, 330, 392, 523]

    bass_parts = []
    for freq in bass_notes:
        note = adsr(square(freq, eighth * 0.85, vol=0.25),
                    attack=0.005, decay=0.02, sustain=0.6, release=0.05)
        gap = np.zeros(int(sr * eighth * 0.15), dtype=np.float32)
        bass_parts.append(concat(note, gap))

    melody_parts = []
    for freq in melody_notes:
        note = adsr(triangle(freq, eighth * 0.85, vol=0.2),
                    attack=0.01, decay=0.02, sustain=0.7, release=0.05)
        gap = np.zeros(int(sr * eighth * 0.15), dtype=np.float32)
        melody_parts.append(concat(note, gap))

    bass_arr    = concat(*bass_parts)
    melody_arr  = concat(*melody_parts)

    # Mix
    max_len = max(len(bass_arr), len(melody_arr))
    combined = np.zeros(max_len, dtype=np.float32)
    combined[:len(bass_arr)] += bass_arr
    combined[:len(melody_arr)] += melody_arr
    combined = np.clip(combined, -1, 1)

    stereo = _to_stereo_int16(combined)
    return _array_to_wav_bytes(stereo, sr)


# ---------------------------------------------------------------------------
# AudioManager
# ---------------------------------------------------------------------------

class AudioManager:
    """Central manager for all game audio."""

    def __init__(self):
        self._initialized = False
        self._sounds = {}
        self._dot_toggle = False
        self._music_loaded = False
        self._music_enabled = True
        self._sfx_enabled = True

    def init(self):
        """Initialize pygame mixer and generate all sounds."""
        if not _PYGAME_AVAILABLE:
            return
        try:
            pygame.mixer.pre_init(SAMPLE_RATE, -16, 2, 512)
            pygame.mixer.init()
            self._initialized = True
            self._load_sounds()
        except Exception as e:
            print(f"[Audio] Failed to initialize mixer: {e}")
            self._initialized = False

    def _load_sounds(self):
        """Generate and cache all sound effects."""
        try:
            self._sounds['dot_a']      = make_dot_eat_a()
            self._sounds['dot_b']      = make_dot_eat_b()
            self._sounds['pellet']     = make_pellet_eat()
            self._sounds['ghost_eat']  = make_ghost_eat()
            self._sounds['death']      = make_death()
            self._sounds['extra_life'] = make_extra_life()
            self._sounds['start']      = make_game_start()
        except Exception as e:
            print(f"[Audio] Sound generation error: {e}")

    def play(self, name, volume=1.0):
        """Play a named sound effect."""
        if not self._initialized or not self._sfx_enabled:
            return
        sound = self._sounds.get(name)
        if sound:
            try:
                sound.set_volume(volume)
                sound.play()
            except Exception:
                pass

    def play_dot_eat(self):
        """Alternate between two dot eat sounds."""
        key = 'dot_a' if self._dot_toggle else 'dot_b'
        self._dot_toggle = not self._dot_toggle
        self.play(key, 0.7)

    def play_start_music(self):
        """Play the game start jingle."""
        self.play('start', 0.8)

    def play_death(self):
        """Play death sound."""
        self.stop_music()
        self.play('death', 0.9)

    def play_ghost_eat(self):
        self.play('ghost_eat', 0.8)

    def play_pellet(self):
        self.play('pellet', 0.8)

    def play_extra_life(self):
        self.play('extra_life', 0.9)

    def start_music(self):
        """Start looping background music."""
        if not self._initialized or not self._music_enabled:
            return
        if self._music_loaded:
            try:
                pygame.mixer.music.play(-1)
            except Exception:
                pass
            return
        try:
            buf = make_bg_music()
            pygame.mixer.music.load(buf)
            pygame.mixer.music.set_volume(0.35)
            pygame.mixer.music.play(-1)
            self._music_loaded = True
        except Exception as e:
            print(f"[Audio] Music load error: {e}")

    def stop_music(self):
        if not self._initialized:
            return
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

    def pause_music(self):
        if not self._initialized:
            return
        try:
            pygame.mixer.music.pause()
        except Exception:
            pass

    def resume_music(self):
        if not self._initialized:
            return
        try:
            pygame.mixer.music.unpause()
        except Exception:
            pass

    def toggle_music(self):
        self._music_enabled = not self._music_enabled
        if self._music_enabled:
            self.start_music()
        else:
            self.stop_music()

    def toggle_sfx(self):
        self._sfx_enabled = not self._sfx_enabled
