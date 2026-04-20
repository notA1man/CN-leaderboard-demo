import pygame
import sys
import os
import threading
import json
import socket
import ssl
import time
import math

DIR = os.path.dirname(__file__)
sys.path.append(os.path.join(DIR, "tower_of_hanoi"))

import hanoi_new


TCP_HOST   = "127.0.0.1"
TCP_PORT   = 5000
W, H       = 1280, 720
FPS        = 60


BG          = (10, 10, 18)
PANEL       = (20, 22, 35)
ACCENT_TOH  = (255, 180, 40)    
ACCENT_MID  = (130, 100, 255)   
WHITE       = (240, 240, 250)
GREY        = (120, 120, 140)
DARK_GREY   = (40, 44, 60)
RED         = (220, 70, 70)


def _tcp_request(payload):
    try:
        context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
        context.load_verify_locations("cert.pem")
        context.verify_mode = ssl.CERT_REQUIRED
        context.check_hostname = False
        context.load_cert_chain(certfile="cert.pem", keyfile="key.pem")

        with socket.create_connection((TCP_HOST, TCP_PORT), timeout=4.0) as sock:
            with context.wrap_socket(sock, server_hostname=TCP_HOST) as s:
                s.sendall(json.dumps(payload).encode('utf-8'))  
                data = s.recv(4096).decode('utf-8')
                if data:
                    return json.loads(data)
    except Exception as e:
        print(f"[TCP API] Request failed: {e}")
        return None

def fetch_leaderboard(game):
    result = _tcp_request({"action": "get", "game": game})
    if result:
        return result.get("leaderboard", [])
    return []

def submit_score(game, player: str, score: float) -> tuple[int | None, bool]:
    result = _tcp_request({"action": "submit", "game": game, "player": player, "score": score})
    if result:
        return result.get("rank"), result.get("is_personal_best", True)
    return None, False


# ============Font helpers ======
_font_cache: dict[int, pygame.font.Font] = {}
_bold_cache: dict[int, pygame.font.Font] = {}

def font(size: int) -> pygame.font.Font:
    if size not in _font_cache:
        _font_cache[size] = pygame.font.SysFont("consolas,monospace", size)
    return _font_cache[size]

def bold(size: int) -> pygame.font.Font:
    if size not in _bold_cache:
        _bold_cache[size] = pygame.font.SysFont("consolas,monospace", size, bold=True)
    return _bold_cache[size]



def draw_rect_border(surf, color, rect, width=2, radius=8):
    pygame.draw.rect(surf, color, rect, width, border_radius=radius)

def draw_filled_rect(surf, color, rect, radius=8):
    pygame.draw.rect(surf, color, rect, border_radius=radius)

def draw_text(surf, text, size, color, cx, cy, bold_=False):
    f = bold(size) if bold_ else font(size)
    s = f.render(text, True, color)
    surf.blit(s, s.get_rect(center=(cx, cy)))
    return s.get_rect(center=(cx, cy))

def draw_text_left(surf, text, size, color, x, cy, bold_=False):
    f = bold(size) if bold_ else font(size)
    s = f.render(text, True, color)
    surf.blit(s, (x, cy - s.get_height() // 2))


class NameEntry:
    def __init__(self, prompt="Enter name:", max_len=16):
        self.prompt  = prompt
        self.text    = ""
        self.max_len = max_len
        self.done    = False
        self.blink   = 0

    def handle(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN and self.text:
                self.done = True
            elif event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif len(self.text) < self.max_len and event.unicode.isprintable():
                self.text += event.unicode

    def draw(self, surf):
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        surf.blit(overlay, (0, 0))

        bx, by, bw, bh = W//2 - 220, H//2 - 80, 440, 160
        draw_filled_rect(surf, PANEL, (bx, by, bw, bh), radius=12)
        draw_rect_border(surf, ACCENT_MID, (bx, by, bw, bh), radius=12)
        draw_text(surf, self.prompt, 20, WHITE, W//2, by + 36, bold_=True)

        ibx, iby, ibw, ibh = W//2 - 160, by + 60, 320, 44
        draw_filled_rect(surf, DARK_GREY, (ibx, iby, ibw, ibh), radius=6)
        self.blink = (self.blink + 1) % 60
        cursor = "|" if self.blink < 30 else " "
        draw_text(surf, self.text + cursor, 22, WHITE, W//2, iby + 22)
        draw_text(surf, "Press ENTER to confirm", 14, GREY, W//2, by + 128)


class LeaderboardPanel:
    def __init__(self, game: str, title: str, accent, x, y, w, h):
        self.game   = game
        self.title  = title
        self.accent = accent
        self.rect   = pygame.Rect(x, y, w, h)
        self.entries: list = []
        self.loading = True
        self._fetch()

    def _fetch(self):
        def _bg():
            self.entries = fetch_leaderboard(self.game)
            self.loading = False
        threading.Thread(target=_bg, daemon=True).start()

    def refresh(self):
        self.loading = True
        self._fetch()

    def draw(self, surf, t):
        r = self.rect
        draw_filled_rect(surf, PANEL, r, radius=10)
        draw_rect_border(surf, self.accent, r, width=2, radius=10)

        draw_text(surf, self.title, 17, self.accent, r.centerx, r.top + 22, bold_=True)

        sub = "fastest solve (s)"
        draw_text(surf, sub, 13, GREY, r.centerx, r.top + 40)

        pygame.draw.line(surf, self.accent, (r.left+16, r.top+52), (r.right-16, r.top+52), 1)

        if self.loading:
            dots = "." * (1 + (int(t * 2) % 3))
            draw_text(surf, "Loading" + dots, 16, GREY, r.centerx, r.centery)
            return

        if not self.entries:
            draw_text(surf, "No scores yet!", 15, GREY, r.centerx, r.centery)
            return

        row_h = 32
        start_y = r.top + 66
        medals = ["1st", "2nd", "3rd"]

        for i, e in enumerate(self.entries[:8]):
            ry = start_y + i * row_h
            if ry + row_h > r.bottom - 10: break

            if i % 2 == 0:
                draw_filled_rect(surf, DARK_GREY, (r.left+8, ry, r.width-16, row_h-2), radius=4)

            rank_str = medals[i] if i < 3 else f"#{i+1}"
            draw_text_left(surf, rank_str, 14, self.accent, r.left+16, ry + row_h//2)

            name = e["player"][:14]
            draw_text_left(surf, name, 14, WHITE, r.left+60, ry + row_h//2)

            sc = e["score"]
            score_str = f"{sc:.2f}s"

            sf = bold(14).render(score_str, True, self.accent)
            surf.blit(sf, (r.right - sf.get_width() - 16, ry + row_h//2 - sf.get_height()//2))


import random
_stars = [(random.randint(0, W), random.randint(0, H), random.uniform(0.3, 1.5)) for _ in range(120)]

def draw_bg(surf, t):
    w, h = surf.get_size()
    r1, g1, b1 = int(12 + 8 * math.sin(t * 0.5)), int(15 + 10 * math.cos(t * 0.3)), int(25 + 15 * math.sin(t * 0.4))
    r2, g2, b2 = int(20 + 10 * math.cos(t * 0.6)), int(20 + 8 * math.sin(t * 0.7)), int(40 + 20 * math.cos(t * 0.2))
    
    bg_surf = pygame.Surface((w, h))
    for y in range(h):
        ratio = y / h
        r, g, b = int(r1 * (1 - ratio) + r2 * ratio), int(g1 * (1 - ratio) + g2 * ratio), int(b1 * (1 - ratio) + b2 * ratio)
        pygame.draw.line(bg_surf, (r, g, b), (0, y), (w, y))
    surf.blit(bg_surf, (0, 0))

    for sx, sy, speed in _stars:
        alpha = int(128 + 80 * math.sin(t * speed + sx))
        col_val = max(80, min(255, alpha))
        r_sz = 2 if speed > 1.0 else 1
        pygame.draw.circle(surf, (col_val, col_val, col_val+20), (sx, sy), r_sz)


class Button:
    def __init__(self, text, cx, cy, w, h, color, hover_color):
        self.text        = text
        self.rect        = pygame.Rect(cx - w//2, cy - h//2, w, h)
        self.color       = color
        self.hover_color = hover_color
        self._hovered    = False

    def draw(self, surf):
        col = self.hover_color if self._hovered else self.color
        
        if self._hovered:
            pulse = int(6 * math.sin(pygame.time.get_ticks() / 150))
            r = self.rect.inflate(pulse, pulse)
            draw_filled_rect(surf, (10, 10, 15), r.move(0, 4), radius=10)
            draw_filled_rect(surf, col, r, radius=10)
            draw_text(surf, self.text, 19, BG, r.centerx, r.centery, bold_=True)
        else:
            draw_filled_rect(surf, (10, 10, 15), self.rect.move(0, 4), radius=8)
            draw_filled_rect(surf, col, self.rect, radius=8)
            draw_text(surf, self.text, 18, BG, self.rect.centerx, self.rect.centery, bold_=True)

    def update(self, mx, my):
        self._hovered = self.rect.collidepoint(mx, my)

    def clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and self.rect.collidepoint(event.pos))


class ResultScreen:
    def __init__(self, game_id: str, score: float, accent):
        self.game_id   = game_id
        self.score     = score
        self.accent    = accent
        self.name_box  = NameEntry("Your name:")
        self.submitted = False
        self.rank      = None
        self.is_pb     = True
        self.done      = False

        self.label = "TOWER OF HANOI"
        self.score_label = f"Solved in {score:.2f}s"

        self.btn_home = Button("Back to Home", W//2, H//2 + 100, 200, 44, DARK_GREY, GREY)

    def handle(self, event):
        if not self.submitted:
            self.name_box.handle(event)
            if self.name_box.done:
                self._submit()
        else:
            if self.btn_home.clicked(event):
                self.done = True

    def _submit(self):
        self.submitted = True
        def _bg():
            rank, pb = submit_score(self.game_id, self.name_box.text, self.score)
            if rank is None:
                self.rank = "error"
                self.is_pb = False
            else:
                self.rank = rank
                self.is_pb = pb
        threading.Thread(target=_bg, daemon=True).start()

    def draw(self, surf, t):
        draw_bg(surf, t)
        mx, my = pygame.mouse.get_pos()
        cx = W // 2

        draw_text(surf, "GAME OVER", 42, self.accent, cx, 160, bold_=True)
        draw_text(surf, self.label, 20, WHITE, cx, 210)
        draw_text(surf, self.score_label, 28, WHITE, cx, 260, bold_=True)

        if not self.submitted:
            self.name_box.draw(surf)
        else:
            if self.rank is None:
                draw_text(surf, "Submitting...", 18, GREY, cx, H//2)
            elif self.rank == "error":
                draw_text(surf, "Server offline! Try again later.", 22, RED, cx, H//2 - 20, bold_=True)
                self.btn_home.update(mx, my)
                self.btn_home.draw(surf)
            else:
                if self.is_pb: draw_text(surf, f"You ranked  #{self.rank}  !", 24, self.accent, cx, H//2 - 20, bold_=True)
                else: draw_text(surf, f"Not your best!", 22, (250, 200, 80), cx, H//2 - 20, bold_=True)
                self.btn_home.update(mx, my)
                self.btn_home.draw(surf)


class HomeScreen:
    def __init__(self):
        LP_W, LP_H = 380, 400
        LP_Y       = 185
        GAP = 20
        START_X = (W - (3 * LP_W + 2 * GAP)) // 2

        self.lb_easy = LeaderboardPanel("toh_easy", "TOWER OF HANOI: EASY", ACCENT_TOH, START_X, LP_Y, LP_W, LP_H)
        self.lb_med  = LeaderboardPanel("toh_medium", "TOWER OF HANOI: MEDIUM", (100, 240, 140), START_X + LP_W + GAP, LP_Y, LP_W, LP_H)
        self.lb_hard = LeaderboardPanel("toh_hard", "TOWER OF HANOI: HARD", RED, START_X + 2 * (LP_W + GAP), LP_Y, LP_W, LP_H)

        btn_y = LP_Y + LP_H + 30
        self.btn_easy = Button("Play Easy", START_X + LP_W//2, btn_y, 200, 50, ACCENT_TOH, (255, 210, 80))
        self.btn_med  = Button("Play Medium", START_X + LP_W + GAP + LP_W//2, btn_y, 200, 50, (80, 210, 120), (100, 240, 140))
        self.btn_hard = Button("Play Hard", START_X + 2*(LP_W + GAP) + LP_W//2, btn_y, 200, 50, RED, (255, 100, 100))
        self.btn_ref  = Button("Refresh", W//2 - 80, btn_y + 60, 140, 50, DARK_GREY, GREY)
        self.btn_quit = Button("Quit", W//2 + 80, btn_y + 60, 140, 50, RED, (255, 100, 100))

        self.launch: str | None = None

    def handle(self, event):
        if self.btn_easy.clicked(event): self.launch = "toh_easy"
        if self.btn_med.clicked(event):  self.launch = "toh_medium"
        if self.btn_hard.clicked(event): self.launch = "toh_hard"
        if self.btn_quit.clicked(event): self.launch = "quit"
        if self.btn_ref.clicked(event):
            self.lb_easy.refresh()
            self.lb_med.refresh()
            self.lb_hard.refresh()

    def draw(self, surf, t):
        draw_bg(surf, t)
        mx, my = pygame.mouse.get_pos()

        title = bold(46).render("CN Leaderboard", True, WHITE)
        surf.blit(title, title.get_rect(centerx=W//2, top=28))

        sub = font(16).render("Tower of Hanoi", True, GREY)
        surf.blit(sub, sub.get_rect(centerx=W//2, top=84))

        pygame.draw.line(surf, ACCENT_MID, (W//2 - 240, 112), (W//2 + 240, 112), 1)

        self.lb_easy.draw(surf, t)
        self.lb_med.draw(surf, t)
        self.lb_hard.draw(surf, t)

        for btn in (self.btn_easy, self.btn_med, self.btn_hard, self.btn_ref, self.btn_quit):
            btn.update(mx, my)
            btn.draw(surf)

def run():
    pygame.init()
    screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.FULLSCREEN)
    pygame.display.set_caption("Arcade Mini V2")
    clock  = pygame.time.Clock()

    state  = "home"   # either home or result
    home   = HomeScreen()
    result = None
    t      = 0.0

    while True:
        dt = clock.tick(FPS) / 1000.0
        t += dt
        events = pygame.event.get()

        for event in events:
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()

        if state == "home":
            for e in events: home.handle(e)
            home.draw(screen, t)

            if home.launch:
                gid = home.launch
                home.launch = None
                
                if gid == "quit":
                    pygame.quit(); sys.exit()
                elif gid in ("toh_easy", "toh_medium", "toh_hard"):
                    diff_map = {"toh_easy": 3, "toh_medium": 4, "toh_hard": 5}
                    disks = diff_map[gid]
                    score = None
                    while True:
                        res = hanoi_new.play(disks)
                        if res is None: break
                        if res != "replay":
                            score = res
                            break
                    pygame.display.set_mode((W, H), pygame.SCALED | pygame.FULLSCREEN)
                    if score is not None:
                        result = ResultScreen(gid, score, ACCENT_TOH)
                        state = "result"

        elif state == "result":
            for e in events: result.handle(e)
            result.draw(screen, t)

            if result.done:
                home   = HomeScreen()   # refresh leaderboards
                state  = "home"
                result = None

        pygame.display.flip()

if __name__ == "__main__":
    run()
