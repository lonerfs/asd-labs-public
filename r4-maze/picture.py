import struct

from maze import STEPS


def save_maze(destination, maze, path, path_color):
    """Save a 24-bit BMP with one colored tile per maze cell."""
    route = set()
    row, col = maze.start
    for direction in path or "":
        dr, dc = STEPS[direction]
        row, col = row + dr, col + dc
        route.add((row, col))

    tile = max(1, min(16, 1024 // max(maze.height, maze.width)))
    width, height = maze.width * tile, maze.height * tile
    padding = b"\0" * ((-width * 3) % 4)
    image_size = (width * 3 + len(padding)) * height
    colors = {4: (38, 48, 62), 2: (249, 249, 246), 10: (48, 145, 75), 9: (204, 65, 77)}
    colors = {code: bytes(reversed(rgb)) * tile for code, rgb in colors.items()}
    path_pixels = bytes(reversed(path_color)) * tile

    with destination.open("wb") as file:
        file.write(struct.pack("<2sIHHI", b"BM", 54 + image_size, 0, 0, 54))
        file.write(struct.pack("<IiiHHIIiiII", 40, width, height, 1, 24, 0,
                               image_size, 2835, 2835, 0, 0))
        for row in range(maze.height - 1, -1, -1):
            pixels = [
                path_pixels if code == 2 and (row, col) in route else colors[code]
                for col, code in enumerate(maze.rows[row])
            ]
            file.write((b"".join(pixels) + padding) * tile)
