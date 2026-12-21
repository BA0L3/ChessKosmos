# chess_sound.py

import pygame
import os
import random

sounds = [None,
          'move_or_kill.mp3',
          'move_or_kill2.mp3',
          'notification.mp3',
          'warning.mp3',
          'heart_beat.mp3'
          ]
          

def sound_effect(ID):
    if ID in (0, 1, 2):
        ID = random.randint(1, 2)
    
    effect = pygame.mixer.Sound(os.path.join("assets", "sounds//simple", sounds[ID]))
    effect.play()
