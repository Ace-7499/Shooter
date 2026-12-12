from settings import *
from effects import Missile, PenetratingBullet
from clone import Clone
from powerup import PowerUp

def process_milestones(score, player, missiles, penetrating_bullets, powerups, clones, m):
    while score >= m['next_missile']:
        if len(missiles) < MAX_MISSILES:
            missiles.append(Missile())
        m['next_missile'] += MISSILE_MILESTONE_STEP
        m['missile_count'] += 1
        if m['missile_count'] >= 3:
            if len(powerups) < 30:
                powerups.append(PowerUp(force_type=POWERUP_MISSILE))
            m['missile_count'] = 0

    while score >= m['next_pierce']:
        if len(penetrating_bullets) < MAX_PENETRATING:
            penetrating_bullets.append(
                PenetratingBullet(player.x + player.width // 2, player.y)
            )
        m['next_pierce'] += PIERCE_MILESTONE_STEP

    while score >= m['next_clone']:
        if len(clones) < MAX_CLONES:
            pos = 'front' if len(clones) % 2 == 0 else 'side'
            clones.append(Clone(player, pos))
        m['next_clone'] += CLONE_SCORE_INTERVAL