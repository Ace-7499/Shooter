import pygame
pygame.mixer.pre_init(44100, -16, 2, 512)   # 必须在 mixer.init 之前！

import random
import math
from settings import *
from player import Player
from bullet import Bullet
from enemy import Enemy
from powerup import PowerUp
from effects import Explosion, Shockwave, Missile, PenetratingBullet
from clone import Clone
from clone_manager import update_clones
from collision_manager import (
    handle_bullet_collisions,
    handle_missile_collisions,
    handle_penetrating_collisions,
    player_hit_enemy,
    handle_powerup_collisions
)
from milestones import process_milestones
from high_score import load_highscore, save_highscore
from combo import ComboTracker

pygame.init()

from sound import (
    sfx_shoot, sfx_explosion, sfx_pickup,
    sfx_shockwave, sfx_combo, sfx_game_over
)

SND_SHOOT = sfx_shoot()
SND_EXPLODE = sfx_explosion()
SND_PICKUP = sfx_pickup()
SND_SHOCKWAVE = sfx_shockwave()
SND_COMBO = sfx_combo()
SND_GAME_OVER = sfx_game_over()

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Shooter")
clock = pygame.time.Clock()

_font_cache = {}

def get_font(size, bold=True):
    key = (size, bold)
    if key not in _font_cache:
        _font_cache[key] = pygame.font.SysFont("Arial", size, bold=bold)
    return _font_cache[key]

def draw_text(surface, text, size, x, y, color=WHITE):
    font = get_font(size)
    label = font.render(text, True, color)
    surface.blit(label, (x, y))

milestones = {
    'next_missile': MISSILE_MILESTONE_STEP,
    'next_pierce': PIERCE_MILESTONE_STEP,
    'next_clone': CLONE_SCORE_INTERVAL,
    'missile_count': 0,
}


def main():
    running = True
    game_over = False
    paused = False
    score = 0
    high_score = load_highscore()

    player = Player()
    bullets = []
    enemies = []
    enemy_bullets = []          # ← 新增
    powerups = []
    explosions = []
    shockwaves = []
    missiles = []
    penetrating_bullets = []
    clones = []

    enemy_spawn_timer = 0
    powerup_spawn_timer = 0
    powerup_spawn_delay = 150

    shoot_cooldown = 0
    shockwave_cooldown = 0
    rapid_timer = 0
    double_score_timer = 0

    combo = ComboTracker()

    while running:
        clock.tick(60)

        frame_gain = 0
        killed_this_frame = False

        # ---------- 事件 ----------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE and not game_over:
                    paused = not paused

            if game_over and event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                game_over = False
                paused = False
                score = 0
                combo.reset()
                milestones['next_missile'] = MISSILE_MILESTONE_STEP
                milestones['next_pierce'] = PIERCE_MILESTONE_STEP
                milestones['next_clone'] = CLONE_SCORE_INTERVAL
                milestones['missile_count'] = 0
                player = Player()
                bullets.clear()
                enemies.clear()
                enemy_bullets.clear()          # ← 新增
                powerups.clear()
                explosions.clear()
                shockwaves.clear()
                missiles.clear()
                penetrating_bullets.clear()
                clones.clear()
                enemy_spawn_timer = 0
                powerup_spawn_timer = 0
                shoot_cooldown = 0
                shockwave_cooldown = 0
                rapid_timer = 0
                double_score_timer = 0

        # ---------- 按键控制 ----------
        keys = pygame.key.get_pressed()
        if not game_over and not paused:
            dx = 0
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                dx = -player.speed
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                dx = player.speed
            player.move(dx)

            current_delay = RAPID_FIRE_DELAY if rapid_timer > 0 else SHOOT_DELAY
            if (keys[pygame.K_RETURN] or keys[pygame.K_SPACE]) and shoot_cooldown <= 0:
                bx = player.x + player.width // 2
                by = player.y
                bullets.append(Bullet(bx, by))
                SND_SHOOT.play()
                shoot_cooldown = current_delay

            # 冲击波
            if (keys[pygame.K_v] or keys[pygame.K_b]) and shockwave_cooldown <= 0:
                cx = player.x + player.width // 2
                cy = player.y + player.height // 2
                shockwaves.append(Shockwave(cx, cy))
                SND_SHOCKWAVE.play()

                for e in enemies[:]:
                    if math.hypot(e.x - cx, e.y - cy) <= SHOCKWAVE_RADIUS:
                        explosions.append(Explosion(e.x + e.width // 2, e.y + e.height // 2))
                        enemies.remove(e)
                        points = 2 * ENEMY_SCORE_BASE if double_score_timer > 0 else ENEMY_SCORE_BASE
                        frame_gain += points
                        killed_this_frame = True

                shockwave_cooldown = SHOCKWAVE_COOLDOWN

        if shoot_cooldown > 0:
            shoot_cooldown -= 1
        if shockwave_cooldown > 0:
            shockwave_cooldown -= 1

        # ---------- 游戏更新 ----------
        if not game_over and not paused:
            if rapid_timer > 0:
                rapid_timer -= 1
            if double_score_timer > 0:
                double_score_timer -= 1

            # 玩家子弹移动
            for b in bullets[:]:
                b.move()
                if b.off_screen():
                    bullets.remove(b)

            # 动态生成延迟
            current_spawn_delay = max(10, 40 - (score // 1000) * 2)

            enemy_spawn_timer += 5
            if enemy_spawn_timer >= current_spawn_delay:
                enemy_type = random.choices(
                    [ENEMY_NORMAL, ENEMY_HOMING, ENEMY_DRUNK, ENEMY_TORNADO, ENEMY_HEAVY],
                    weights=[40, 10, 20, 10, 20]
                )[0]
                enemies.append(Enemy(enemy_type))
                enemy_spawn_timer = 0

            # 敌人移动（传入 player 和 enemy_bullets）
            ptx = player.x + player.width // 2
            pty = player.y + player.height // 2
            for e in enemies[:]:
                e.move(target_x=ptx, target_y=pty,
                       player=player, enemy_bullets=enemy_bullets)
                if e.off_screen():
                    enemies.remove(e)

            # 敌人子弹移动
            for eb in enemy_bullets[:]:
                eb.move()
                if eb.off_screen():
                    enemy_bullets.remove(eb)

            # 道具生成和移动
            powerup_spawn_timer += 5
            if powerup_spawn_timer >= powerup_spawn_delay:
                powerups.append(PowerUp())
                powerup_spawn_timer = 0
            for p in powerups[:]:
                p.move()
                if p.off_screen():
                    powerups.remove(p)

            # 导弹移动
            for m in missiles[:]:
                m.move(enemies)
                if m.off_screen():
                    missiles.remove(m)

            # 穿透子弹移动
            for pb in penetrating_bullets[:]:
                pb.move(enemies)
                if pb.off_screen() or pb.pierce_count <= 0:
                    penetrating_bullets.remove(pb)

            # 克隆更新
            gain = update_clones(clones, enemies, double_score_timer, explosions, rapid_timer)
            if gain > 0:
                frame_gain += gain
                killed_this_frame = True

            # 子弹 / 导弹 / 穿透碰撞
            gain = handle_bullet_collisions(bullets, enemies, double_score_timer, explosions)
            if gain > 0:
                frame_gain += gain
                killed_this_frame = True

            gain = handle_missile_collisions(missiles, enemies, double_score_timer, explosions)
            if gain > 0:
                frame_gain += gain
                killed_this_frame = True

            gain = handle_penetrating_collisions(penetrating_bullets, enemies, double_score_timer, explosions)
            if gain > 0:
                frame_gain += gain
                killed_this_frame = True

            # 玩家撞敌人
            if player_hit_enemy(player, enemies):
                if not game_over:
                    game_over = True
                    SND_GAME_OVER.play()
                    if score > high_score:
                        high_score = score
                        save_highscore(high_score)

            # 玩家被敌人子弹击中
            if not game_over:
                for eb in enemy_bullets:
                    if player.rect.colliderect(eb.rect):
                        game_over = True
                        SND_GAME_OVER.play()
                        if score > high_score:
                            high_score = score
                            save_highscore(high_score)
                        break

            # 道具碰撞
            rapid_timer, double_score_timer, picked = handle_powerup_collisions(
                player, powerups, rapid_timer, double_score_timer, missiles, clones
            )
            if picked:
                SND_PICKUP.play()

            # 爆炸音效：一帧最多响一次
            if killed_this_frame:
                SND_EXPLODE.play()

            # Combo 结算
            base_per_kill = ENEMY_SCORE_BASE * (2 if double_score_timer > 0 else 1)
            kills = frame_gain // base_per_kill if frame_gain > 0 else 0

            old_multiplier = combo.multiplier
            multiplier = combo.feed(kills)
            if multiplier > old_multiplier:
                SND_COMBO.play()
            score += frame_gain * multiplier

            process_milestones(score, player, missiles, penetrating_bullets, powerups, clones, milestones)

            # 特效更新
            for sw in shockwaves:
                sw.update()
            shockwaves = [sw for sw in shockwaves if sw.life]
            for exp in explosions:
                exp.update()
            explosions = [exp for exp in explosions if not exp.finished()]

        # ---------- 绘制 ----------
        screen.fill(BLACK)
        for e in enemies:
            e.draw(screen)

        player_color = BLUE if rapid_timer > 0 else GREEN if double_score_timer > 0 else YELLOW
        player.draw(screen, player_color)

        for b in bullets:
            b.draw(screen)
        for eb in enemy_bullets:          # ← 新增
            eb.draw(screen)
        for p in powerups:
            p.draw(screen)
        for m in missiles:
            m.draw(screen)
        for pb in penetrating_bullets:
            pb.draw(screen)
        for c in clones:
            c.draw(screen)
        for sw in shockwaves:
            sw.draw(screen)
        for exp in explosions:
            exp.draw(screen)

        # UI
        draw_text(screen, f"Score: {score}", 24, 10, 10)
        draw_text(screen, f"Missile milestone: {milestones['missile_count']}/3", 18, 10, 36, PURPLE)
        y_offset = 60
        if rapid_timer > 0:
            draw_text(screen, f"RAPID: {rapid_timer // 60 + 1}s", 20, 10, y_offset, BLUE)
            y_offset += 25
        if double_score_timer > 0:
            draw_text(screen, f"DOUBLE: {double_score_timer // 60 + 1}s", 20, 10, y_offset, GREEN)
            y_offset += 25
        if shockwave_cooldown > 0:
            draw_text(screen, f"SHOCKWAVE: {shockwave_cooldown // 60 + 1}s", 20, 10, y_offset, CYAN)

        if game_over:
            draw_text(screen, "GAME OVER", 50, WIDTH // 2 - 140, HEIGHT // 2 - 40, RED)
            draw_text(screen, "Press R to Restart", 30, WIDTH // 2 - 120, HEIGHT // 2 + 20)
        if paused:
            draw_text(screen, "PAUSED", 50, WIDTH // 2 - 100, HEIGHT // 2 - 40, WHITE)
            draw_text(screen, "Press Esc to resume", 24, WIDTH // 2 - 115, HEIGHT // 2 + 20)
        draw_text(screen, f"Best: {high_score}", 20, WIDTH - 180, 10, YELLOW)

        # Combo UI
        if combo.count >= 3:
            color = ORANGE if combo.multiplier < 4 else RED
            bar_w = 220
            bar_h = 8
            bar_x = WIDTH - bar_w - 20
            bar_y = 70
            ratio = combo.timer / combo.window

            draw_text(screen, f"COMBO x{combo.multiplier}  ({combo.count})",
                      22, WIDTH - bar_w - 20, 40, color)
            pygame.draw.rect(screen, (60, 60, 60), (bar_x, bar_y, bar_w, bar_h))
            pygame.draw.rect(screen, color, (bar_x, bar_y, int(bar_w * ratio), bar_h))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()