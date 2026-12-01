"""Paint a mountain landscape using Python's built-in turtle module."""

import random
import turtle

WIDTH, HEIGHT = 900, 600


def lerp_color(c1, c2, t):
    """Blend two RGB tuples (0-1 floats) by fraction t."""
    return tuple(a + (b - a) * t for a, b in zip(c1, c2))


def filled_polygon(pen, points, color):
    pen.penup()
    pen.goto(points[0])
    pen.color(color)
    pen.begin_fill()
    pen.pendown()
    for p in points[1:]:
        pen.goto(p)
    pen.goto(points[0])
    pen.end_fill()
    pen.penup()


def draw_sky(pen):
    top = (0.25, 0.45, 0.80)
    bottom = (0.98, 0.78, 0.60)
    bands = 60
    band_h = HEIGHT / bands
    for i in range(bands):
        y = HEIGHT / 2 - i * band_h
        color = lerp_color(top, bottom, i / (bands - 1))
        filled_polygon(pen, [(-WIDTH / 2, y), (WIDTH / 2, y),
                             (WIDTH / 2, y - band_h - 1), (-WIDTH / 2, y - band_h - 1)], color)


def draw_sun(pen):
    pen.penup()
    pen.goto(250, 120)
    pen.dot(110, (1.0, 0.90, 0.65))
    pen.dot(80, (1.0, 0.95, 0.80))


def draw_mountain(pen, peak_x, peak_y, half_width, base_y, rock, shadow, snow_line):
    left = (peak_x - half_width, base_y)
    right = (peak_x + half_width, base_y)
    peak = (peak_x, peak_y)

    # Lit face and shadow face
    filled_polygon(pen, [left, peak, (peak_x + half_width * 0.15, base_y)], rock)
    filled_polygon(pen, [peak, right, (peak_x + half_width * 0.15, base_y)], shadow)

    # Snow cap with a jagged lower edge
    t = snow_line  # fraction down from the peak where snow ends
    sl = (peak_x - half_width * t, peak_y - (peak_y - base_y) * t)
    sr = (peak_x + half_width * t, peak_y - (peak_y - base_y) * t)
    jag = []
    steps = 6
    for i in range(steps + 1):
        x = sl[0] + (sr[0] - sl[0]) * i / steps
        y = sl[1] + (random.uniform(-18, 6) if 0 < i < steps else 0)
        jag.append((x, y))
    filled_polygon(pen, [peak] + [sl] + jag[1:-1] + [sr], (0.97, 0.97, 1.0))
    # Shadow on the right half of the snow
    mid = jag[steps // 2]
    filled_polygon(pen, [peak, mid] + jag[steps // 2 + 1:-1] + [sr], (0.80, 0.84, 0.95))


def draw_ground(pen):
    filled_polygon(pen, [(-WIDTH / 2, -140), (WIDTH / 2, -160),
                         (WIDTH / 2, -HEIGHT / 2), (-WIDTH / 2, -HEIGHT / 2)],
                   (0.30, 0.55, 0.30))
    filled_polygon(pen, [(-WIDTH / 2, -200), (WIDTH / 2, -230),
                         (WIDTH / 2, -HEIGHT / 2), (-WIDTH / 2, -HEIGHT / 2)],
                   (0.22, 0.45, 0.24))


def draw_tree(pen, x, y, size):
    filled_polygon(pen, [(x - 3, y), (x + 3, y), (x + 3, y - size * 0.3), (x - 3, y - size * 0.3)],
                   (0.35, 0.22, 0.12))
    for i in range(3):
        w = size * (0.45 - i * 0.1)
        base = y + i * size * 0.3
        filled_polygon(pen, [(x - w, base), (x + w, base), (x, base + size * 0.55)],
                       (0.08, 0.30 + i * 0.04, 0.15))


def draw_lake(pen):
    filled_polygon(pen, [(-120, -215), (180, -225), (230, -260), (-80, -275), (-160, -245)],
                   (0.45, 0.65, 0.85))
    pen.color((0.80, 0.90, 1.0))
    pen.pensize(2)
    for x, y, w in [(-60, -240, 50), (40, -252, 60), (120, -238, 40)]:
        pen.penup()
        pen.goto(x, y)
        pen.pendown()
        pen.goto(x + w, y)
    pen.penup()
    pen.pensize(1)


def main():
    random.seed(7)
    screen = turtle.Screen()
    screen.setup(WIDTH, HEIGHT)
    screen.title("Mountain")
    screen.colormode(1.0)
    screen.tracer(0)  # draw instantly

    pen = turtle.Turtle(visible=False)
    pen.speed(0)

    draw_sky(pen)
    draw_sun(pen)

    # Back range (hazy blue), then the main peaks in front
    draw_mountain(pen, -300, 60, 220, -150, (0.55, 0.60, 0.75), (0.45, 0.50, 0.66), 0.25)
    draw_mountain(pen, 330, 40, 240, -150, (0.55, 0.60, 0.75), (0.45, 0.50, 0.66), 0.25)
    draw_mountain(pen, 0, 220, 330, -160, (0.48, 0.42, 0.40), (0.33, 0.29, 0.30), 0.32)
    draw_mountain(pen, -190, 90, 200, -160, (0.42, 0.38, 0.36), (0.30, 0.27, 0.27), 0.22)

    draw_ground(pen)
    draw_lake(pen)

    for _ in range(25):
        x = random.choice([random.uniform(-440, -170), random.uniform(250, 440)])
        y = random.uniform(-280, -170)
        draw_tree(pen, x, y, random.uniform(35, 60))

    screen.update()
    screen.exitonclick()


if __name__ == "__main__":
    main()
