from pyscript import document, when, fetch
from urllib.parse import quote
import copy


# =========================
# 画面の取得
# =========================
canvas = document.getElementById("game_canvas")
ctx = canvas.getContext("2d")


# =========================
# 碁盤の初期設定
# =========================
COLS = 3
ROWS = 3
CELL = 150

grid_width = 2
grid_color = "#00ff00"
cell_color = "#505050"


# =========================
# ゲームデータ
# =========================
board = []
pieces = []
answer_board = []

initial_board = []

image_cache = {}
game_over = False

# =========================
# 色パレット
# =========================
PALETTE_COLORS = {
    "BLACK.PNG": "#000000",
    "WHITE.PNG": "#ffffff",
    "RED.PNG": "#ff0000",
    "ORANGE.PNG": "#ffa500",
    "BLUE.PNG": "#0000ff",
    "GRAY.PNG": "#969696",
    "YELLOW.PNG": "#ffff00",
    "MIZU.PNG": "#bce2e8",
    "DARKGRAY.PNG": "#505050"
}

selected_image = "BLUE.PNG"

palette_files = {}

erase_mode = False

# ヒント設定
hint_level = 0

answer_canvas = document.getElementById(
    "answer_canvas"
)

answer_ctx = answer_canvas.getContext("2d")


# =========================
# 画像パスの取得
# =========================
def get_image_path(folder, name):

    if folder.startswith("cells"):

        return f"cells/{folder}/{name}"

    elif folder.startswith("player"):

        return f"player/{folder}/{name}"

    elif folder.startswith("color"):

        return f"color/{folder}/{name}"

    elif folder.startswith("answer"):

        return f"answer/{folder}/{name}"

    return f"{folder}/{name}"


# =========================
# 画像読み込み
# =========================
async def load_image(path):

    if path in image_cache:
        return image_cache[path]

    img = document.createElement("img")

    img.src = quote(path, safe="/")

    try:

        await img.decode()

        image_cache[path] = img

        return img

    except Exception:

        print("画像が見つかりません:", path)

        return None


# =========================
# 碁盤の描画
# =========================
def draw_board():

    ctx.fillStyle = grid_color

    ctx.fillRect(
        0, 0,
        canvas.width,
        canvas.height
    )

    for y in range(ROWS):

        for x in range(COLS):

            px = grid_width + x * (CELL + grid_width)
            py = grid_width + y * (CELL + grid_width)

            # セルの背景
            ctx.fillStyle = cell_color

            ctx.fillRect(
                px, py,
                CELL, CELL
            )

            if not board:
                continue

            tile = board[y][x]

            if tile and tile.get("image_name"):

                path = get_image_path(
                    tile["folder"],
                    tile["image_name"]
                )

                img = image_cache.get(path)

                if img is not None:

                    ctx.drawImage(
                        img,
                        px, py,
                        CELL, CELL
                    )


# =========================
# 数字駒の描画
# =========================
def draw_pieces():

    size = int(CELL * 0.8)

    offset = (CELL - size) / 2

    for p in pieces:

        path = get_image_path(
            p["folder"],
            p["image_name"]
        )

        img = image_cache.get(path)

        if img is not None:

            px = (
                grid_width
                + p["x"] * (CELL + grid_width)
                + offset
            )

            py = (
                grid_width
                + p["y"] * (CELL + grid_width)
                + offset
            )

            ctx.drawImage(
                img,
                px, py,
                size, size
            )


# =========================
# 画面更新
# =========================
def draw_game():

    canvas.width = (
        COLS * CELL + (COLS + 1) * grid_width
    )

    canvas.height = (
        ROWS * CELL + (ROWS + 1) * grid_width
    )

    draw_board()
    draw_pieces()


# =========================
# 問題一覧の読み込み
# =========================
async def load_map_list():

    message = document.getElementById(
        "game_message"
    )

    try:

        response = await fetch(
            "maps/map_list.json",
            cache="no-store"
        )

        if not response.ok:

            raise Exception("問題一覧が見つかりません")

        files = await response.json()

        select = document.getElementById(
            "map_select"
        )

        select.textContent = ""

        for filename in files:

            option = document.createElement("option")

            option.value = filename

            option.textContent = filename.removesuffix(
                ".json"
            )

            select.appendChild(option)

    except Exception as e:

        message.textContent = f"一覧読込エラー：{e}"


# =========================
# 問題読込
# =========================
@when("click", "#load_button")
async def load_map(event):

    global COLS, ROWS, CELL
    global grid_color, grid_width, cell_color
    global board, pieces, answer_board
    global initial_board
    global game_over

    message = document.getElementById(
        "game_message"
    )

    filename = document.getElementById(
        "map_select"
    ).value

    if not filename:

        message.textContent = "問題を選択してください"

        return

    try:

        response = await fetch(
            "maps/" + quote(filename, safe=""),
            cache="no-store"
        )

        if not response.ok:

            raise Exception(
                f"{filename}：HTTP {response.status}"
            )

        data = await response.json()

        COLS = data["cols"]
        ROWS = data["rows"]
        CELL = data["cell"]

        grid_width = data.get("grid_width", 2)

        r, g, b = data.get(
            "grid_color", [0, 255, 0]
        )

        grid_color = f"rgb({r},{g},{b})"

        r, g, b = data.get(
            "cell_color", [80, 80, 80]
        )

        cell_color = f"rgb({r},{g},{b})"

        board = data["board"]

        pieces = data["pieces"]

        answer_board = data["answer_board"]

        initial_board = copy.deepcopy(board)

        game_over = False

        set_hint_mode(0)

        # タイル画像読み込み
        for row in board:

            for tile in row:

                if tile and tile.get("image_name"):

                    await load_image(
                        get_image_path(
                            tile["folder"],
                            tile["image_name"]
                        )
                    )

        # 数字駒画像読み込み
        for p in pieces:

            await load_image(
                get_image_path(
                    p["folder"],
                    p["image_name"]
                )
            )

        draw_game()

        message.textContent = "問題読込完了"

    except Exception as e:

        message.textContent = f"読込エラー：{e}"


# =========================
# 色画像の読み込み
# =========================
async def load_palette_images():

    for name in PALETTE_COLORS:

        # 大文字・小文字の違いにも対応
        candidates = [
            name,
            name.removesuffix(".PNG") + ".png",
            name.lower()
        ]

        for filename in candidates:

            path = f"color/color1/{filename}"

            img = await load_image(path)

            if img is not None:

                palette_files[name] = filename

                break


# =========================
# 色パレットの作成
# =========================
def draw_palette():

    palette = document.getElementById(
        "color_palette"
    )

    palette.textContent = ""

    for name, color in PALETTE_COLORS.items():

        button = document.createElement("button")

        button.className = "color_button"

        button.style.backgroundColor = color

        button.setAttribute("data-color", name)

        if name == selected_image and not erase_mode:

            button.classList.add("selected")

        palette.appendChild(button)


# =========================
# 色の選択
# =========================
def select_color(name):

    global selected_image, erase_mode

    if name not in PALETTE_COLORS:
        return

    selected_image = name

    erase_mode = False

    document.getElementById(
        "erase_button"
    ).style.backgroundColor = "#dddddd"

    draw_palette()


# =========================
# 色パレットのクリック
# =========================
@when("click", "#color_palette")
def select_palette(event):

    name = event.target.getAttribute(
        "data-color"
    )

    if name:

        select_color(name)


# =========================
# 色を戻すボタン
# =========================
@when("click", "#erase_button")
def select_erase(event):

    global erase_mode

    erase_mode = not erase_mode

    button = document.getElementById(
        "erase_button"
    )

    if erase_mode:

        button.style.backgroundColor = "#ffff00"

        document.getElementById(
            "game_message"
        ).textContent = "色を戻すセルを選択してください"

    else:

        button.style.backgroundColor = "#dddddd"

        document.getElementById(
            "game_message"
        ).textContent = "色を塗るセルを選択してください"

    draw_palette()


# =========================
# 指定座標の数字駒取得
# =========================
def get_piece_at(x, y):

    for p in pieces:

        if p["x"] == x and p["y"] == y:

            return p

    return None


# =========================
# クリック座標をセル座標に変換
# =========================
def get_cell_position(event):

    rect = canvas.getBoundingClientRect()

    if rect.width <= 0 or rect.height <= 0:
        return None

    mx = (
        (event.clientX - rect.left)
        * canvas.width / rect.width
    )

    my = (
        (event.clientY - rect.top)
        * canvas.height / rect.height
    )

    mx -= grid_width
    my -= grid_width

    pitch = CELL + grid_width

    gx = int(mx // pitch)
    gy = int(my // pitch)

    if not (0 <= gx < COLS and 0 <= gy < ROWS):

        return None

    # 格子線上のクリックは無視
    if mx % pitch >= CELL or my % pitch >= CELL:

        return None

    return gx, gy


# =========================
# セルの色を戻す
# =========================
def restore_cell(gx, gy):

    if not initial_board:
        return

    board[gy][gx] = copy.deepcopy(
        initial_board[gy][gx]
    )

    draw_game()
    finish_if_clear()

# =========================
# 碁盤クリック・タップ
# =========================
@when("click", "#game_canvas")
def handle_click(event):

    if not board or game_over:
        return

    pos = get_cell_position(event)

    if pos is None:
        return

    gx, gy = pos

    # =========================
    # ブロック表示ヒント
    # =========================
    if hint_level == 1:

        if get_piece_at(gx, gy) is not None:

            apply_block_hint(gx, gy)

        return


    # =========================
    # 数字駒から色を選択
    # =========================
    piece = get_piece_at(gx, gy)

    if piece is not None:

        color_name = piece.get(
            "keyword", ""
        ).strip().upper()

        if color_name in PALETTE_COLORS:

            # 色戻しモードを解除して色を選択
            select_color(color_name)

    # =========================
    # 色を戻すモード
    # =========================
    if erase_mode:

        restore_cell(gx, gy)

        return


    # 選択した色画像
    filename = palette_files.get(
        selected_image
    )

    if not filename:

        document.getElementById(
            "game_message"
        ).textContent = (
            f"色画像が見つかりません：{selected_image}"
        )

        return


    # セルを塗る
    board[gy][gx] = {
        "folder": "color1",
        "image_name": filename
    }

    draw_game()

    finish_if_clear()


# =========================
# 右クリックで色を戻す
# =========================
@when("contextmenu", "#game_canvas")
def handle_right_click(event):

    event.preventDefault()

    if not board or game_over:
        return

    pos = get_cell_position(event)

    if pos is not None:

        gx, gy = pos

        restore_cell(gx, gy)


# =========================
# クリア判定
# =========================
def check_clear():

    if not board or not answer_board:
        return False

    if len(answer_board) != ROWS:
        return False

    if any(len(row) != COLS for row in answer_board):
        return False

    for y in range(ROWS):

        for x in range(COLS):

            b = board[y][x]
            a = answer_board[y][x]

            board_name = (
                b.get("image_name", "").lower()
                if b else ""
            )

            answer_name = (
                a.get("image_name", "").lower()
                if a else ""
            )

            if board_name != answer_name:

                return False

    return True


# =========================
# クリア処理
# =========================
def finish_if_clear():

    global game_over

    if game_over:
        return

    if check_clear():

        game_over = True

        document.getElementById(
            "game_message"
        ).textContent = "クリア！"

        document.getElementById(
            "win_popup"
        ).showModal()


# =========================
# クリアポップを閉じる
# =========================
@when("click", "#win_close_button")
def close_win_popup(event):

    document.getElementById(
        "win_popup"
    ).close()


# =========================
# リスタート
# =========================
@when("click", "#reset_button")
def restart_game(event):

    global board
    global game_over

    if not initial_board:
        return

    board = copy.deepcopy(initial_board)

    game_over = False

    set_hint_mode(0)

    select_color("BLUE.PNG")

    document.getElementById(
        "game_message"
    ).textContent = "最初からスタート"

    draw_game()

# =========================
# 正解タイルの取得
# =========================
def get_answer_tile(x, y):

    tile = copy.deepcopy(answer_board[y][x])

    if tile and tile.get("folder") == "color1":

        name = tile["image_name"].upper()

        tile["image_name"] = palette_files.get(
            name, tile["image_name"]
        )

    return tile


# =========================
# 完成図の描画
# =========================
def draw_answer_board():

    if not answer_board:
        return

    answer_canvas.width = canvas.width
    answer_canvas.height = canvas.height

    answer_ctx.fillStyle = grid_color

    answer_ctx.fillRect(
        0, 0,
        answer_canvas.width,
        answer_canvas.height
    )

    for y in range(ROWS):

        for x in range(COLS):

            px = grid_width + x * (CELL + grid_width)
            py = grid_width + y * (CELL + grid_width)

            answer_ctx.fillStyle = cell_color

            answer_ctx.fillRect(
                px, py,
                CELL, CELL
            )

            tile = get_answer_tile(x, y)

            if tile and tile.get("image_name"):

                path = get_image_path(
                    tile["folder"],
                    tile["image_name"]
                )

                img = image_cache.get(path)

                if img is not None:

                    answer_ctx.drawImage(
                        img,
                        px, py,
                        CELL, CELL
                    )


# =========================
# ヒントの選択
# =========================
def set_hint_mode(level):

    global hint_level

    hint_level = level

    document.getElementById(
        "hint_select"
    ).value = str(level)

    document.getElementById(
        "answer_area"
    ).hidden = (level != 2)

    if level == 2:

        draw_answer_board()

    elif level == 1:

        document.getElementById(
            "game_message"
        ).textContent = "数字駒を選択してください"


# =========================
# ヒントボタン操作
# =========================
@when("change", "#hint_select")
def change_hint(event):

    if not board:

        set_hint_mode(0)

        return

    set_hint_mode(int(event.target.value))


# =========================
# 同色の連続したセルを取得
# =========================
def get_connected_cells(sx, sy):

    start = answer_board[sy][sx]

    if not start or not start.get("image_name"):
        return []

    target = start["image_name"].lower()

    visited = set()

    queue = [(sx, sy)]

    cells = []

    while queue:

        x, y = queue.pop(0)

        if (x, y) in visited:
            continue

        visited.add((x, y))

        tile = answer_board[y][x]

        if not tile:
            continue

        if tile.get("image_name", "").lower() != target:
            continue

        cells.append((x, y))

        for dx, dy in [
            (1, 0), (-1, 0),
            (0, 1), (0, -1)
        ]:

            nx = x + dx
            ny = y + dy

            if 0 <= nx < COLS and 0 <= ny < ROWS:

                queue.append((nx, ny))

    return cells


# =========================
# ブロック表示
# =========================
def apply_block_hint(gx, gy):

    cells = get_connected_cells(gx, gy)

    for x, y in cells:

        board[y][x] = get_answer_tile(x, y)

    set_hint_mode(0)

    draw_game()

    document.getElementById(
        "game_message"
    ).textContent = "ブロックを表示しました"

    finish_if_clear()

# =========================
# ガイドを開く
# =========================
@when("click", "#guide_button")
def show_guide(event):

    document.getElementById(
        "guide_popup"
    ).showModal()


# =========================
# ガイドを閉じる
# =========================
@when("click", "#guide_close")
def close_guide(event):

    document.getElementById(
        "guide_popup"
    ).close()

# =========================
# ゲーム開始
# =========================
draw_game()

draw_palette()

await load_palette_images()

await load_map_list()
