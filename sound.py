import pygame
import numpy as np

SAMPLE_RATE = 44100

def _to_sound(wave_float, vol):
    wave = (wave_float * np.clip(vol, 0, 1) * 32767).astype(np.int16)
    stereo = np.column_stack((wave, wave))
    return pygame.sndarray.make_sound(stereo)

def sfx_shoot():
    dur = 0.08
    n = int(SAMPLE_RATE * dur)
    t = np.arange(n) / SAMPLE_RATE
    freq = np.linspace(900, 500, n)
    raw = np.sign(np.sin(2 * np.pi * freq * t))
    env = np.linspace(1, 0, n) ** 2
    return _to_sound(raw * env, 0.20)

def sfx_explosion():
    dur = 0.4
    n = int(SAMPLE_RATE * dur)
    noise = np.random.uniform(-1, 1, n)
    kernel = np.ones(10) / 10
    noise = np.convolve(noise, kernel, mode='same')
    env = np.linspace(1, 0, n) ** 1.5
    return _to_sound(noise * env, 0.35)

def sfx_pickup():
    dur = 0.15
    n = int(SAMPLE_RATE * dur)
    t = np.arange(n) / SAMPLE_RATE
    freq = np.linspace(600, 1200, n)
    raw = np.sin(2 * np.pi * freq * t)
    env = np.linspace(1, 0, n)
    return _to_sound(raw * env, 0.2)

def sfx_shockwave():
    dur = 0.5
    n = int(SAMPLE_RATE * dur)
    t = np.arange(n) / SAMPLE_RATE
    low = np.sin(2 * np.pi * 80 * t)
    noise = np.random.uniform(-1, 1, n) * 0.2
    raw = low + noise
    env = np.linspace(1, 0, n) ** 1.2
    return _to_sound(raw * env, 1.00)

def sfx_combo():
    dur = 0.12
    n = int(SAMPLE_RATE * dur)
    t = np.arange(n) / SAMPLE_RATE
    freq = np.linspace(800, 1600, n)
    raw = np.sin(2 * np.pi * freq * t)
    env = np.linspace(1, 0, n) ** 2
    return _to_sound(raw * env, 0.50)

def sfx_game_over():
    dur = 0.8
    n = int(SAMPLE_RATE * dur)
    t = np.arange(n) / SAMPLE_RATE
    freq = np.linspace(600, 200, n)
    raw = np.sign(np.sin(2 * np.pi * freq * t))
    env = np.linspace(1, 0, n) ** 0.5
    return _to_sound(raw * env, 0.40)