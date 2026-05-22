# sound.py — Sound effect and music manager
# Place audio files in assets/sounds/ — missing files are silently skipped.
#
# Required files (WAV for SFX, OGG for music):
#   assets/sounds/shoot.wav          player ranged attack fires
#   assets/sounds/melee_swing.wav    player melee swing
#   assets/sounds/melee_hit.wav      melee connects with an enemy
#   assets/sounds/player_hurt.wav    player takes damage
#   assets/sounds/player_die.wav     player death
#   assets/sounds/enemy_die.wav      enemy killed
#   assets/sounds/enemy_hit.wav      bullet hits enemy
#   assets/sounds/coin_pickup.wav    coin auto-collected
#   assets/sounds/health_pickup.wav  health pack auto-collected
#   assets/sounds/room_enter.wav     room transition completes
#   assets/sounds/door_unlock.wav    all enemies cleared, doors open
#   assets/sounds/ability_use.wav    active ability triggered
#   assets/sounds/floor_descend.wav  descending to next floor
#   assets/sounds/boss_roar.wav      boss room enemy spawned
#   assets/sounds/music_loop.ogg     background music (loops)

import os
import pygame

_HERE   = os.path.dirname(os.path.abspath(__file__))
_SOUNDS_DIR = os.path.join(_HERE, "assets", "sounds")

_sfx: dict   = {}
_music_path  = None
_enabled     = True
_music_vol   = 0.5
_sfx_vol     = 0.7

_SFX_FILES = [
    "shoot", "melee_swing", "melee_hit",
    "player_hurt", "player_die",
    "enemy_die", "enemy_hit",
    "coin_pickup", "health_pickup",
    "room_enter", "door_unlock",
    "ability_use", "floor_descend", "boss_roar",
]


def init():
    """Initialise the mixer and pre-load all available sound files."""
    global _music_path
    if not pygame.mixer.get_init():
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        except pygame.error:
            return

    for name in _SFX_FILES:
        path = os.path.join(_SOUNDS_DIR, f"{name}.wav")
        if os.path.isfile(path):
            try:
                _sfx[name] = pygame.mixer.Sound(path)
                _sfx[name].set_volume(_sfx_vol)
            except pygame.error:
                pass

    music_path = os.path.join(_SOUNDS_DIR, "music_loop.ogg")
    if os.path.isfile(music_path):
        _music_path = music_path


def play(name: str):
    """Play a named sound effect; silently no-ops if not loaded."""
    if not _enabled:
        return
    sfx = _sfx.get(name)
    if sfx:
        sfx.play()


def play_music():
    """Start the background music loop."""
    if not _enabled or _music_path is None:
        return
    try:
        pygame.mixer.music.load(_music_path)
        pygame.mixer.music.set_volume(_music_vol)
        pygame.mixer.music.play(-1)
    except pygame.error:
        pass


def stop_music():
    pygame.mixer.music.stop()


def set_sfx_volume(vol: float):
    global _sfx_vol
    _sfx_vol = max(0.0, min(1.0, vol))
    for sfx in _sfx.values():
        sfx.set_volume(_sfx_vol)


def set_music_volume(vol: float):
    global _music_vol
    _music_vol = max(0.0, min(1.0, vol))
    pygame.mixer.music.set_volume(_music_vol)
