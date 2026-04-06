import pygame
import sys
import os
import math
import time

def get_path(filename):
    return os.path.join(os.path.dirname(__file__), filename)

sys.path.insert(0, os.path.dirname(__file__))

# ── Colours ──────────────────────────────────────────────────────────────────
BG_DARK      = (12,  14,  23)
BG_MID       = (20,  24,  40)
PANEL        = (28,  33,  55)
PANEL_LT     = (38,  45,  72)
ACCENT       = (99, 179, 237)
ACCENT2      = (237, 137,  54)
WHITE        = (255, 255, 255)
LIGHT        = (200, 210, 230)
DIM          = (100, 115, 145)
GREEN        = ( 72, 199, 142)
RED          = (252,  92,  92)
GOLD         = (255, 214,  10)
SHADOW       = (  0,   0,   0, 120)

DISK_PALETTE = [
    (252,  92,  92),   # 1 – coral red
    (255, 159,  67),   # 2 – amber
    (255, 214,  10),   # 3 – gold
    ( 46, 213, 115),   # 4 – green
]

# ── Geometry ─────────────────────────────────────────────────────────────────
W, H        = 1280, 720
PEG_X       = [320, 640, 960]   # centre x of each peg
PEG_TOP     = 180
PEG_BOT     = 550
PEG_W       = 12
BASE_Y      = 550
BASE_H      = 18
BASE_W      = 280

DISK_H      = 30
DISK_MIN_W  = 54
DISK_MAX_W  = 220
DISK_RADIUS = 10

HOVER_LIFT  = 18   # px the selected disk floats above its stack
FLOAT_Y     = PEG_TOP - 18   # y while dragging cross-peg

# ── Animation ─────────────────────────────────────────────────────────────────
FPS         = 60
ANIM_SPEED  = 6      # pixels per frame (for non-lerp movement)
LERP_FACTOR = 0.18   # 0–1; higher = snappier

def disk_width(size, n):
    """size: 1-based disk number (1=smallest); n=total disks."""
    t = (size - 1) / max(n - 1, 1)
    return int(DISK_MIN_W + t * (DISK_MAX_W - DISK_MIN_W))

def disk_y(slot, n_disks_on_peg, total_disks):
    """Bottom-edge y for disk at 'slot' (0=bottom) on a peg."""
    return BASE_Y - slot * (DISK_H + 4)

# ─────────────────────────────────────────────────────────────────────────────
class Disk:
    def __init__(self, size, total):
        self.size  = size          # 1=smallest
        self.total = total
        self.w     = disk_width(size, total)
        self.color = DISK_PALETTE[(size - 1) % len(DISK_PALETTE)]

        self.x     = float(PEG_X[0])   # visual centre-x
        self.y     = float(PEG_BOT)    # visual centre-y (top edge)
        self.tx    = self.x             # target x
        self.ty    = self.y             # target y
        self.moving = False

    def set_target(self, tx, ty):
        self.tx, self.ty = float(tx), float(ty)
        self.moving = True

    def update(self):
        if self.moving:
            self.x += (self.tx - self.x) * LERP_FACTOR
            self.y += (self.ty - self.y) * LERP_FACTOR
            if abs(self.tx - self.x) < 0.8 and abs(self.ty - self.y) < 0.8:
                self.x, self.y = self.tx, self.ty
                self.moving = False

    def draw(self, surf, selected=False, alpha=255):
        cx = int(self.x)
        cy = int(self.y)
        r  = DISK_RADIUS
        w  = self.w
        h  = DISK_H

        # shadow
        shadow_surf = pygame.Surface((w + 10, h + 8), pygame.SRCALPHA)
        pygame.draw.rect(shadow_surf, (0, 0, 0, 60),
                         (5, 6, w, h), border_radius=r)
        surf.blit(shadow_surf, (cx - w//2 - 5, cy - h//2))

        # body
        rect = pygame.Rect(cx - w//2, cy - h//2, w, h)
        col  = self.color
        if selected:
            col = tuple(min(255, c + 55) for c in col)
        pygame.draw.rect(surf, col, rect, border_radius=r)

        # highlight strip
        hi_rect = pygame.Rect(cx - w//2 + 4, cy - h//2 + 3, w - 8, 6)
        hi_col  = tuple(min(255, c + 80) for c in col)
        pygame.draw.rect(surf, hi_col, hi_rect, border_radius=3)

        # border glow when selected
        if selected:
            glow = pygame.Rect(cx - w//2 - 2, cy - h//2 - 2, w + 4, h + 4)
            pygame.draw.rect(surf, WHITE, glow, width=2, border_radius=r+2)

        # size label
        font = pygame.font.SysFont("consolas", 13, bold=True)
        lbl  = font.render(str(self.size), True, (0, 0, 0, 200))
        surf.blit(lbl, lbl.get_rect(center=(cx, cy)))


# ─────────────────────────────────────────────────────────────────────────────
class Peg:
    def __init__(self, idx):
        self.idx   = idx
        self.cx    = PEG_X[idx]
        self.disks = []   # bottom → top

    def push(self, disk: Disk):
        slot = len(self.disks)
        tx   = float(self.cx)
        ty   = float(BASE_Y - slot * (DISK_H + 4) - DISK_H // 2)
        disk.set_target(tx, ty)
        self.disks.append(disk)

    def pop(self) -> Disk:
        return self.disks.pop() if self.disks else None

    def peek(self):
        return self.disks[-1] if self.disks else None

    def can_place(self, disk: Disk):
        top = self.peek()
        return top is None or disk.size < top.size

    def draw(self, surf, hovered=False, selected=False):
        # base
        bx = self.cx - BASE_W // 2
        base_color = ACCENT if selected else (ACCENT2 if hovered else PANEL_LT)
        pygame.draw.rect(surf, base_color,
                         (bx, BASE_Y, BASE_W, BASE_H), border_radius=6)

        # peg rod
        rod_color  = ACCENT if selected else (ACCENT2 if hovered else DIM)
        rx         = self.cx - PEG_W // 2
        pygame.draw.rect(surf, rod_color,
                         (rx, PEG_TOP, PEG_W, PEG_BOT - PEG_TOP), border_radius=4)

        # peg label
        names = ["I", "II", "III"]
        font  = pygame.font.SysFont("georgia", 15, bold=True)
        lbl   = font.render(names[self.idx], True, DIM)
        surf.blit(lbl, lbl.get_rect(center=(self.cx, BASE_Y + BASE_H + 16)))


# ─────────────────────────────────────────────────────────────────────────────
def draw_background(surf):
    surf.fill(BG_DARK)
    # subtle grid lines
    for x in range(0, W, 40):
        pygame.draw.line(surf, (255, 255, 255, 6), (x, 0), (x, H))
    for y in range(0, H, 40):
        pygame.draw.line(surf, (255, 255, 255, 6), (0, y), (W, y))

    # top gradient panel
    panel = pygame.Surface((W, 90), pygame.SRCALPHA)
    for i in range(90):
        alpha = int(140 * (1 - i / 90))
        pygame.draw.line(panel, (20, 24, 60, alpha), (0, i), (W, i))
    surf.blit(panel, (0, 0))

    # bottom panel
    bp = pygame.Surface((W, 100), pygame.SRCALPHA)
    for i in range(100):
        alpha = int(140 * (i / 100))
        pygame.draw.line(bp, (10, 12, 30, alpha), (0, i), (W, i))
    surf.blit(bp, (0, H - 100))


def draw_hud(surf, moves, optimal, elapsed, n_disks, win=False):
    font_big   = pygame.font.SysFont("georgia", 26, bold=True)
    font_small = pygame.font.SysFont("consolas", 14)

    # Title
    title = font_big.render("TOWERS  OF  HANOI", True, WHITE)
    surf.blit(title, title.get_rect(center=(W // 2, 38)))

    # Stats bar
    mins = int(elapsed) // 60
    secs = int(elapsed) % 60
    stats = [
        ("MOVES", str(moves)),
        ("OPTIMAL", str(optimal)),
        ("TIME",  f"{mins:02d}:{secs:02d}"),
        ("DISKS",  str(n_disks)),
    ]
    bw, bh, by = 120, 44, 66
    total_w    = len(stats) * bw + (len(stats) - 1) * 10
    sx         = (W - total_w) // 2

    for i, (label, val) in enumerate(stats):
        bx = sx + i * (bw + 10)
        pygame.draw.rect(surf, PANEL, (bx, by, bw, bh), border_radius=8)
        pygame.draw.rect(surf, PANEL_LT, (bx, by, bw, bh), width=1, border_radius=8)
        lbl  = font_small.render(label, True, DIM)
        surf.blit(lbl, lbl.get_rect(center=(bx + bw//2, by + 12)))
        vcol = GOLD if (label == "MOVES" and win) else (
               GREEN if (label == "MOVES" and moves <= optimal and moves > 0)
               else WHITE)
        vf   = pygame.font.SysFont("consolas", 18, bold=True)
        vlbl = vf.render(val, True, vcol)
        surf.blit(vlbl, vlbl.get_rect(center=(bx + bw//2, by + 32)))


def draw_hint(surf, msg, color=LIGHT):
    font = pygame.font.SysFont("consolas", 15)
    lbl  = font.render(msg, True, color)
    surf.blit(lbl, lbl.get_rect(center=(W // 2, H - 28)))


def draw_win_overlay(surf, moves, optimal, elapsed):
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 160))
    surf.blit(overlay, (0, 0))

    box_w, box_h = 420, 260
    bx = (W - box_w) // 2
    by = (H - box_h) // 2
    pygame.draw.rect(surf, PANEL, (bx, by, box_w, box_h), border_radius=18)
    pygame.draw.rect(surf, ACCENT, (bx, by, box_w, box_h), width=2, border_radius=18)

    f1 = pygame.font.SysFont("georgia", 36, bold=True)
    f2 = pygame.font.SysFont("consolas", 17)
    f3 = pygame.font.SysFont("consolas", 14)

    t1 = f1.render("PUZZLE SOLVED!", True, GOLD)
    surf.blit(t1, t1.get_rect(center=(W//2, by + 55)))

    mins = int(elapsed) // 60
    secs = int(elapsed) % 60
    perf = "PERFECT!" if moves == optimal else f"{moves - optimal} extra move{'s' if moves-optimal>1 else ''}"
    perf_col = GREEN if moves == optimal else ACCENT2

    lines = [
        (f"Moves: {moves}  /  Optimal: {optimal}", WHITE),
        (perf, perf_col),
        (f"Time: {mins:02d}:{secs:02d}", LIGHT),
        ("Click anywhere to play again", DIM),
    ]
    y = by + 105
    for text, col in lines:
        lbl = f2.render(text, True, col) if text != lines[-1][0] else f3.render(text, True, col)
        surf.blit(lbl, lbl.get_rect(center=(W//2, y)))
        y += 36


def draw_menu(surf, hover_3, hover_4):
    draw_background(surf)

    f_title = pygame.font.SysFont("georgia", 44, bold=True)
    f_sub   = pygame.font.SysFont("consolas", 16)
    f_hint  = pygame.font.SysFont("consolas", 13)

    title = f_title.render("TOWERS  OF  HANOI", True, WHITE)
    surf.blit(title, title.get_rect(center=(W//2, 130)))

    sub = f_sub.render("Move all disks to the rightmost peg.", True, DIM)
    surf.blit(sub, sub.get_rect(center=(W//2, 185)))

    rule1 = f_hint.render("- Only one disk at a time", True, DIM)
    rule2 = f_hint.render("- Never place a larger disk on a smaller one", True, DIM)
    surf.blit(rule1, rule1.get_rect(center=(W//2, 220)))
    surf.blit(rule2, rule2.get_rect(center=(W//2, 242)))

    # Buttons
    btns = [(3, hover_3, W//2 - 130), (4, hover_4, W//2 + 10)]
    for n, hov, bx in btns:
        by_  = 300
        bw_  = 120
        bh_  = 56
        col  = ACCENT if hov else PANEL_LT
        pygame.draw.rect(surf, col, (bx, by_, bw_, bh_), border_radius=12)
        pygame.draw.rect(surf, ACCENT, (bx, by_, bw_, bh_), width=2, border_radius=12)
        bf   = pygame.font.SysFont("georgia", 28, bold=True)
        bsf  = pygame.font.SysFont("consolas", 12)
        nb   = bf.render(str(n), True, WHITE)
        lb   = bsf.render("DISKS", True, DIM)
        surf.blit(nb, nb.get_rect(center=(bx + bw_//2, by_ + 20)))
        surf.blit(lb, lb.get_rect(center=(bx + bw_//2, by_ + 42)))

    hint = f_hint.render("Click a button to start", True, DIM)
    surf.blit(hint, hint.get_rect(center=(W//2, 395)))


# ─────────────────────────────────────────────────────────────────────────────
def peg_at_mouse(mx):
    """Return peg index (0-2) if mouse x is over that peg's base, else -1."""
    for i, cx in enumerate(PEG_X):
        if abs(mx - cx) < BASE_W // 2:
            return i
    return -1


def play(n_disks):
    pygame.display.set_caption("Towers of Hanoi")
    surf  = pygame.display.set_mode((W, H), pygame.SCALED | pygame.FULLSCREEN)
    clock = pygame.time.Clock()

    pegs  = [Peg(i) for i in range(3)]
    total = n_disks
    disks = [Disk(size, total) for size in range(total, 0, -1)]  # biggest first

    # Stack them on peg 0
    for i, d in enumerate(disks):
        d.x  = float(PEG_X[0])
        d.y  = float(BASE_Y - i * (DISK_H + 4) - DISK_H // 2)
        d.tx, d.ty = d.x, d.y
        pegs[0].disks.append(d)

    optimal   = (2 ** n_disks) - 1
    moves     = 0
    start_t   = time.time()
    selected  = None   # (peg_idx, Disk)
    win       = False
    win_time  = None
    hint_msg  = "Click a peg to pick up its top disk"
    hint_col  = LIGHT

    def snap_selected_back():
        nonlocal selected, hint_msg, hint_col
        if selected:
            peg_idx, disk = selected
            slot = len(pegs[peg_idx].disks)
            ty   = BASE_Y - slot * (DISK_H + 4) - DISK_H // 2
            disk.set_target(PEG_X[peg_idx], ty)
            pegs[peg_idx].disks.append(disk)
            selected  = None
            hint_msg  = "Click a peg to pick up its top disk"
            hint_col  = LIGHT

    running = True
    while running:
        dt  = clock.tick(FPS) / 1000.0
        mx, my = pygame.mouse.get_pos()
        hovered_peg = peg_at_mouse(mx)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return None

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if win:
                    return win_time

                if selected is None:
                    # Pick up
                    if hovered_peg >= 0 and pegs[hovered_peg].peek():
                        disk = pegs[hovered_peg].pop()
                        disk.set_target(PEG_X[hovered_peg], FLOAT_Y)
                        selected  = (hovered_peg, disk)
                        hint_msg  = "Click destination peg  |  Click same peg to cancel"
                        hint_col  = ACCENT
                    else:
                        hint_msg  = "No disk there!"
                        hint_col  = RED
                else:
                    src_idx, disk = selected
                    if hovered_peg < 0:
                        snap_selected_back()
                    elif hovered_peg == src_idx:
                        snap_selected_back()
                    elif pegs[hovered_peg].can_place(disk):
                        pegs[hovered_peg].push(disk)
                        selected = None
                        moves   += 1
                        hint_msg = "Click a peg to pick up its top disk"
                        hint_col = LIGHT
                        # Win check
                        if len(pegs[2].disks) == n_disks:
                            win      = True
                            win_time = time.time() - start_t
                    else:
                        hint_msg  = "Can't place a larger disk on a smaller one!"
                        hint_col  = RED

        # Update animations
        for d in disks:
            d.update()

        # Float selected disk near cursor
        if selected:
            _, disk = selected
            tx = float(mx)
            ty = float(FLOAT_Y + (my - FLOAT_Y) * 0.12)   # subtle y follow
            disk.x += (tx - disk.x) * 0.35
            disk.y += (ty - disk.y) * 0.35

        # ── Draw ─────────────────────────────────────────────────────────────
        draw_background(surf)

        # Pegs
        for i, peg in enumerate(pegs):
            is_sel  = selected is not None and selected[0] == i
            is_hov  = (hovered_peg == i and selected is None)
            is_dest = (selected is not None and hovered_peg == i and i != selected[0])
            peg.draw(surf, hovered=is_dest, selected=is_sel)

        # Disks (bottom to top, per peg)
        for peg in pegs:
            for d in peg.disks:
                d.draw(surf)

        # Selected disk on top
        if selected:
            _, disk = selected
            disk.draw(surf, selected=True)

        draw_hud(surf, moves, optimal, time.time() - start_t, n_disks, win)
        draw_hint(surf, hint_msg, hint_col)

        if win:
            draw_win_overlay(surf, moves, optimal, win_time)

        pygame.display.flip()

    return None
