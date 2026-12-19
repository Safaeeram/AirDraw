
import cv2
import mediapipe as mp
import numpy as np
import time
import math

# =========================================
# SETTINGS
# =========================================

WIDTH, HEIGHT = 1000, 700

colors = [
    ("YELLOW", (0, 255, 255)),
    ("BLUE", (255, 0, 0)),
    ("RED", (0, 0, 255)),
    ("GREEN", (0, 255, 0)),
    ("PINK", (255, 0, 255)),
    ("WHITE", (255, 255, 255))
]

selected_color = colors[0][1]
selected_name = colors[0][0]

brush_sizes = [3, 7, 12]
brush_index = 1
brush_size = brush_sizes[brush_index]

eraser_size = 35

canvas = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)

undo_history = []
redo_history = []
MAX_HISTORY = 30

previous_x, previous_y = 0, 0
stroke_active = False

# Neon settings
neon_enabled = False
glow_intensity = 0.8

# Shape settings
shape_mode = "FREE"
shape_start = None
shape_end = None
shape_base = None

# Palette settings
hover_color = -1
hover_start = 0
color_selected = False
HOLD_TIME = 0.6

# =========================================
# HISTORY
# =========================================

def save_history():
    undo_history.append(canvas.copy())

    if len(undo_history) > MAX_HISTORY:
        undo_history.pop(0)

    redo_history.clear()


# =========================================
# NEON BRUSH
# =========================================

def neon_line(image, start, end, color, thickness):

    layer = np.zeros_like(image)

    cv2.line(
        layer, start, end,
        color, thickness * 2, cv2.LINE_AA
    )

    glow = cv2.GaussianBlur(layer, (0, 0), 12)

    result = cv2.addWeighted(
        image, 1.0,
        glow, glow_intensity, 0
    )

    result = cv2.addWeighted(
        result, 1.0,
        layer, 1.0, 0
    )

    image[:] = result


# =========================================
# STAR SHAPE
# =========================================

def draw_star(image, start, end, color, thickness):

    x1, y1 = start
    x2, y2 = end

    cx = (x1 + x2) // 2
    cy = (y1 + y2) // 2

    radius = max(5, int(math.hypot(x2-x1, y2-y1) / 2))

    points = []

    for i in range(10):

        angle = -math.pi / 2 + i * math.pi / 5

        r = radius if i % 2 == 0 else radius * 0.4

        px = int(cx + r * math.cos(angle))
        py = int(cy + r * math.sin(angle))

        points.append([px, py])

    points = np.array(points, dtype=np.int32)

    cv2.polylines(
        image, [points], True,
        color, thickness, cv2.LINE_AA
    )


# =========================================
# SHAPE DRAWING
# =========================================

def draw_shape(image, start, end):

    x1, y1 = start
    x2, y2 = end

    if shape_mode == "CIRCLE":

        radius = max(1, int(math.hypot(x2-x1, y2-y1)))

        cv2.circle(
            image, (x1, y1), radius,
            selected_color, brush_size, cv2.LINE_AA
        )

    elif shape_mode == "RECTANGLE":

        cv2.rectangle(
            image, (x1, y1), (x2, y2),
            selected_color, brush_size, cv2.LINE_AA
        )

    elif shape_mode == "LINE":

        cv2.line(
            image, (x1, y1), (x2, y2),
            selected_color, brush_size, cv2.LINE_AA
        )

    elif shape_mode == "STAR":

        draw_star(
            image, start, end,
            selected_color, brush_size
        )


def apply_neon_shape(image, start, end):

    layer = np.zeros_like(image)

    draw_shape(layer, start, end)

    glow = cv2.GaussianBlur(layer, (0, 0), 12)

    result = cv2.addWeighted(
        image, 1.0,
        glow, glow_intensity, 0
    )

    result = cv2.addWeighted(
        result, 1.0,
        layer, 1.0, 0
    )

    image[:] = result


# =========================================
# WELCOME SCREEN
# =========================================

def welcome_screen():

    screen = np.zeros((500, 800, 3), dtype=np.uint8)
    screen[:] = (35, 20, 55)

    cv2.putText(
        screen, "AIR DRAW", (245, 150),
        cv2.FONT_HERSHEY_DUPLEX, 2,
        (255, 255, 255), 4
    )

    cv2.putText(
        screen, "Draw in the air using your fingers!",
        (145, 230), cv2.FONT_HERSHEY_SIMPLEX,
        0.8, (0, 255, 255), 2
    )

    cv2.putText(
        screen, "Press ENTER to START",
        (250, 320), cv2.FONT_HERSHEY_SIMPLEX,
        0.8, (0, 255, 0), 2
    )

    cv2.putText(
        screen, "Press Q to EXIT",
        (300, 370), cv2.FONT_HERSHEY_SIMPLEX,
        0.7, (200, 200, 200), 2
    )

    cv2.imshow("AirDraw", screen)

    while True:

        key = cv2.waitKey(1) & 0xFF

        if key == 13:
            return True

        if key == ord('q'):
            return False


# =========================================
# COLOUR PALETTE
# =========================================

def draw_palette(frame, finger_x=None, finger_y=None, progress=0):

    for i, (name, color) in enumerate(colors):

        x1 = 20 + i * 105
        x2 = x1 + 85

        y1, y2 = 55, 125

        cv2.rectangle(
            frame, (x1, y1), (x2, y2), color, -1
        )

        if color == selected_color:

            cv2.rectangle(
                frame, (x1-4, y1-4),
                (x2+4, y2+4),
                (255, 255, 255), 3
            )

        cv2.putText(
            frame, name, (x1, y2+22),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45, (255, 255, 255), 1
        )

        if finger_x is not None and finger_y is not None:

            if x1 <= finger_x <= x2 and y1 <= finger_y <= y2:

                cv2.rectangle(
                    frame, (x1, y1), (x2, y2),
                    (255, 255, 255), 3
                )

                cv2.rectangle(
                    frame,
                    (x1, y2+28),
                    (x1 + int(85*progress), y2+34),
                    (0, 255, 0), -1
                )


# =========================================
# START APPLICATION
# =========================================

if not welcome_screen():
    cv2.destroyAllWindows()
    raise SystemExit

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not camera.isOpened():

    print("Camera could not be opened.")
    hands.close()
    cv2.destroyAllWindows()
    raise SystemExit


print("AirDraw started successfully!")

# =========================================
# MAIN LOOP
# =========================================

try:

    while True:

        success, frame = camera.read()

        if not success:
            break

        frame = cv2.flip(frame, 1)
        frame = cv2.resize(frame, (WIDTH, HEIGHT))

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        result = hands.process(rgb)

        finger_x = None
        finger_y = None
        progress = 0

        action_active = False

        if result.multi_hand_landmarks:

            for hand_landmarks in result.multi_hand_landmarks:

                mp_draw.draw_landmarks(
                    frame,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS
                )

                lm = hand_landmarks.landmark

                index_tip = lm[8]
                index_pip = lm[6]

                middle_tip = lm[12]
                middle_pip = lm[10]

                x = int(index_tip.x * WIDTH)
                y = int(index_tip.y * HEIGHT)

                finger_x = x
                finger_y = y

                index_up = index_tip.y < index_pip.y
                middle_up = middle_tip.y < middle_pip.y

                # =================================
                # COLOUR SELECTION
                # =================================

                if index_up and not middle_up and 45 <= y <= 145:

                    current_color = -1

                    for i in range(len(colors)):

                        x1 = 20 + i * 105
                        x2 = x1 + 85

                        if x1 <= x <= x2 and 55 <= y <= 125:
                            current_color = i
                            break

                    if current_color != -1:

                        if hover_color != current_color:

                            hover_color = current_color
                            hover_start = time.time()
                            color_selected = False

                        elapsed = time.time() - hover_start
                        progress = min(elapsed / HOLD_TIME, 1)

                        if elapsed >= HOLD_TIME and not color_selected:

                            selected_name, selected_color = colors[current_color]

                            color_selected = True

                            print("Selected:", selected_name)

                    else:

                        hover_color = -1
                        color_selected = False

                    previous_x, previous_y = 0, 0
                    stroke_active = False

                # =================================
                # DRAWING
                # =================================

                elif index_up and middle_up and y > 150:

                    action_active = True

                    if shape_mode == "FREE":

                        if not stroke_active:
                            save_history()
                            stroke_active = True

                        if previous_x == 0 and previous_y == 0:
                            previous_x, previous_y = x, y

                        if neon_enabled:

                            neon_line(
                                canvas,
                                (previous_x, previous_y),
                                (x, y),
                                selected_color,
                                brush_size
                            )

                        else:

                            cv2.line(
                                canvas,
                                (previous_x, previous_y),
                                (x, y),
                                selected_color,
                                brush_size,
                                cv2.LINE_AA
                            )

                        previous_x, previous_y = x, y

                    else:

                        previous_x, previous_y = 0, 0

                        if shape_start is None:

                            save_history()

                            shape_start = (x, y)
                            shape_base = canvas.copy()

                        shape_end = (x, y)

                # =================================
                # ERASER
                # =================================

                elif index_up and not middle_up and y > 150:

                    action_active = True

                    if not stroke_active:
                        save_history()
                        stroke_active = True

                    cv2.circle(
                        canvas, (x, y),
                        eraser_size, (0, 0, 0), -1
                    )

                    previous_x, previous_y = 0, 0

                else:

                    previous_x, previous_y = 0, 0

                cv2.circle(
                    frame, (x, y), 10,
                    (0, 255, 255), -1
                )

        else:

            previous_x, previous_y = 0, 0

        # =================================
        # FINISH SHAPE
        # =================================

        if not action_active:

            stroke_active = False

            if shape_start is not None and shape_end is not None:

                canvas[:] = shape_base

                if neon_enabled:

                    apply_neon_shape(
                        canvas, shape_start, shape_end
                    )

                else:

                    draw_shape(
                        canvas, shape_start, shape_end
                    )

                shape_start = None
                shape_end = None
                shape_base = None

        # =================================
        # PREVIEW SHAPE
        # =================================

        display_canvas = canvas.copy()

        if shape_start is not None and shape_end is not None:

            if neon_enabled:

                apply_neon_shape(
                    display_canvas, shape_start, shape_end
                )

            else:

                draw_shape(
                    display_canvas, shape_start, shape_end
                )

        # =================================
        # DISPLAY
        # =================================

        output = cv2.add(frame, display_canvas)

        draw_palette(
            output, finger_x, finger_y, progress
        )

        cv2.putText(
            output, "AIR DRAW",
            (750, 45),
            cv2.FONT_HERSHEY_DUPLEX,
            0.8, (255, 255, 255), 2
        )

        cv2.putText(
            output, f"Colour: {selected_name}",
            (20, 190),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7, selected_color, 2
        )

        cv2.putText(
            output, f"Brush: {brush_size}",
            (20, 225),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6, (255, 255, 255), 2
        )

        cv2.putText(
            output, f"MODE: {shape_mode}",
            (20, 260),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6, (0, 255, 255), 2
        )

        neon_status = "ON" if neon_enabled else "OFF"

        cv2.putText(
            output, f"NEON: {neon_status}",
            (20, 295),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 0, 255) if neon_enabled else (255, 255, 255),
            2
        )

        cv2.putText(
            output,
            "Draw: Index + Middle | Erase: Index only",
            (20, HEIGHT-55),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55, (255, 255, 255), 2
        )

        cv2.putText(
            output,
            "F:Free O:Circle R:Rectangle T:Star L:Line",
            (20, HEIGHT-25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55, (0, 255, 255), 2
        )

        cv2.imshow("AirDraw", output)

        # =================================
        # KEYBOARD CONTROLS
        # =================================

        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break

        elif key == ord('f'):

            shape_mode = "FREE"
            shape_start = None
            shape_end = None

        elif key == ord('o'):

            shape_mode = "CIRCLE"
            shape_start = None
            shape_end = None

        elif key == ord('r'):

            shape_mode = "RECTANGLE"
            shape_start = None
            shape_end = None

        elif key == ord('t'):

            shape_mode = "STAR"
            shape_start = None
            shape_end = None

        elif key == ord('l'):

            shape_mode = "LINE"
            shape_start = None
            shape_end = None

        # Neon toggle
        elif key == ord('n'):

            neon_enabled = not neon_enabled

            print(
                "Neon:",
                "ON" if neon_enabled else "OFF"
            )

        # Brush size
        elif key == ord('1'):

            brush_index = 0
            brush_size = brush_sizes[brush_index]

        elif key == ord('2'):

            brush_index = 1
            brush_size = brush_sizes[brush_index]

        elif key == ord('3'):

            brush_index = 2
            brush_size = brush_sizes[brush_index]

        # Clear
        elif key == ord('c'):

            if np.any(canvas):

                save_history()
                canvas[:] = 0

        # Undo
        elif key == ord('z'):

            if undo_history:

                redo_history.append(canvas.copy())
                canvas = undo_history.pop()

                shape_start = None
                shape_end = None
                stroke_active = False

                print("Undo successful!")

        # Redo
        elif key == ord('y'):

            if redo_history:

                undo_history.append(canvas.copy())
                canvas = redo_history.pop()

                shape_start = None
                shape_end = None
                stroke_active = False

                print("Redo successful!")

        # Save
        elif key == ord('s'):

            filename = f"AirDraw_{int(time.time())}.png"

            cv2.imwrite(filename, canvas)

            print("Saved:", filename)

        # Glow intensity
        elif key in (ord('+'), ord('=')):

            glow_intensity = min(
                2.0, glow_intensity + 0.2
            )

            print("Glow intensity:", glow_intensity)

        elif key == ord('-'):

            glow_intensity = max(
                0.2, glow_intensity - 0.2
            )

            print("Glow intensity:", glow_intensity)

finally:

    camera.release()
    hands.close()
    cv2.destroyAllWindows()

    print("AirDraw closed!")






