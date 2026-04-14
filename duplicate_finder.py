import hashlib
import os
import shutil
import csv
import subprocess
from datetime import datetime

# ═══════════════════════════════════════════════
#  ANSI COLOR & STYLE CODES
# ═══════════════════════════════════════════════
class C:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"

    # Foreground
    BLACK   = "\033[30m"
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    BLUE    = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN    = "\033[96m"
    WHITE   = "\033[97m"

    # Background
    BG_BLUE    = "\033[44m"
    BG_CYAN    = "\033[46m"
    BG_GREEN   = "\033[42m"
    BG_RED     = "\033[41m"
    BG_YELLOW  = "\033[43m"
    BG_MAGENTA = "\033[45m"
    BG_BLACK   = "\033[40m"
    BG_WHITE   = "\033[107m"

def paint(text, *styles):
    return "".join(styles) + str(text) + C.RESET

def header_bar(title):
    width = 60
    bar = "═" * width
    print()
    print(paint(f"╔{bar}╗", C.BOLD, C.CYAN))
    pad = (width - len(title)) // 2
    print(paint(f"║{' ' * pad}{title}{' ' * (width - pad - len(title))}║", C.BOLD, C.CYAN))
    print(paint(f"╚{bar}╝", C.BOLD, C.CYAN))
    print()

def section(title, color=C.BLUE):
    print(paint(f"\n  ▸ {title}", C.BOLD, color))
    print(paint("  " + "─" * 54, C.DIM, color))

def success(msg):
    print(paint(f"  ✔  {msg}", C.GREEN))

def warn(msg):
    print(paint(f"  ⚠  {msg}", C.YELLOW))

def error(msg):
    print(paint(f"  ✘  {msg}", C.RED))

def info(msg):
    print(paint(f"  ℹ  {msg}", C.CYAN))

def prompt(msg):
    return input(paint(f"\n  ❯  {msg}: ", C.BOLD, C.MAGENTA))

# ═══════════════════════════════════════════════
#  LOGGING SYSTEM
# ═══════════════════════════════════════════════
LOG_FILE = "log.txt"

def write_log(message):
    with open(LOG_FILE, "a") as f:
        time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        f.write(f"[{time}] {message}\n")

def log_info(message):
    write_log(message)
    info(paint(f"Logged → {message}", C.DIM))

# ═══════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════
DATA_FOLDER  = input(paint("  Enter folder path (default: hdfs_data): ", C.BOLD, C.MAGENTA)) or "hdfs_data"

if not os.path.exists(DATA_FOLDER):
    error(f"Folder not found → {paint(DATA_FOLDER, C.BOLD, C.YELLOW)}")
    exit()
TRASH_FOLDER = "deleted_files"
HDFS_FOLDER  = "/minProjectFolder"

if not os.path.exists(TRASH_FOLDER):
    os.makedirs(TRASH_FOLDER)

# ═══════════════════════════════════════════════
#  HASH FUNCTION (SHA-256)
# ═══════════════════════════════════════════════
def get_file_hash(file_path):
    hash_sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_sha256.update(chunk)
    return hash_sha256.hexdigest()

# ═══════════════════════════════════════════════
#  ANALYTICS COUNTERS
# ═══════════════════════════════════════════════
total_files     = 0
duplicate_files = 0
storage_saved   = 0.0

# ═══════════════════════════════════════════════
#  FIND DUPLICATES
# ═══════════════════════════════════════════════
def find_duplicates(folder_path):
    global total_files
    hash_map = {}
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            total_files += 1
            path = os.path.join(root, file)
            file_hash = get_file_hash(path)
            if file_hash in hash_map:
                hash_map[file_hash].append(path)
            else:
                hash_map[file_hash] = [path]
    return {k: v for k, v in hash_map.items() if len(v) > 1}

# ═══════════════════════════════════════════════
#  ROW COLOR CYCLING
# ═══════════════════════════════════════════════
ROW_COLORS = [C.WHITE, C.CYAN]

def row_color(index):
    return ROW_COLORS[index % len(ROW_COLORS)]

# ═══════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════
header_bar("  HDFS  DUPLICATE  FILE  FINDER  ")

write_log("=" * 50)
write_log(f"SESSION START — scanning folder: {DATA_FOLDER}")

info(f"Scanning folder: {paint(DATA_FOLDER, C.BOLD, C.YELLOW)}")
duplicates = find_duplicates(DATA_FOLDER)
write_log(f"SCAN COMPLETE — {len(duplicates)} duplicate group(s) found")

# ── CSV SETUP ──
csv_file   = open("duplicates.csv", "w", newline="")
csv_writer = csv.writer(csv_file)
csv_writer.writerow(["Group", "File Name", "Type", "Size(KB)"])

# ── TABLE ──
section("Duplicate Files Found", C.MAGENTA)

col_w = [6, 26, 10, 10]
divider = (
    paint("  ┌" + "─" * col_w[0] + "┬" + "─" * col_w[1] + "┬" + "─" * col_w[2] + "┬" + "─" * col_w[3] + "┐", C.DIM, C.MAGENTA)
)
row_div = (
    paint("  ├" + "─" * col_w[0] + "┼" + "─" * col_w[1] + "┼" + "─" * col_w[2] + "┼" + "─" * col_w[3] + "┤", C.DIM, C.MAGENTA)
)
bottom  = (
    paint("  └" + "─" * col_w[0] + "┴" + "─" * col_w[1] + "┴" + "─" * col_w[2] + "┴" + "─" * col_w[3] + "┘", C.DIM, C.MAGENTA)
)

def fmt_row(g, name, typ, size, idx=0):
    rc = row_color(idx)
    border = paint("│", C.MAGENTA)
    g_s    = paint(f" {str(g):<{col_w[0]-1}}", C.BOLD, C.YELLOW)
    n_s    = paint(f" {name:<{col_w[1]-1}}", rc)
    t_s    = paint(f" {typ:<{col_w[2]-1}}", C.CYAN)
    sz_s   = paint(f" {size:<{col_w[3]-1}}", C.GREEN)
    return f"  {border}{g_s}{border}{n_s}{border}{t_s}{border}{sz_s}{border}"

# Header row
border = paint("│", C.MAGENTA)
print(divider)
print(f"  {border}"
      + paint(f" {'Group':<{col_w[0]-1}}", C.BOLD, C.WHITE)
      + border
      + paint(f" {'File Name':<{col_w[1]-1}}", C.BOLD, C.WHITE)
      + border
      + paint(f" {'Type':<{col_w[2]-1}}", C.BOLD, C.WHITE)
      + border
      + paint(f" {'Size KB':<{col_w[3]-1}}", C.BOLD, C.WHITE)
      + border)
print(row_div)

group_no  = 1
row_index = 0

if not duplicates:
    warn("No duplicate files found.")
else:
    for files in duplicates.values():
        duplicate_files += len(files)
        for i, file in enumerate(files):
            file_name = os.path.basename(file)
            file_type = file_name.split(".")[-1] if "." in file_name else "—"
            size_kb   = os.path.getsize(file) / 1024
            if i != 0:
                storage_saved += size_kb
            print(fmt_row(group_no, file_name[:col_w[1]-2], file_type, f"{size_kb:.2f}", row_index))
            csv_writer.writerow([group_no, file_name, file_type, f"{size_kb:.2f}"])
            row_index += 1
        group_no += 1
        if group_no <= len(duplicates):
            print(row_div)

print(bottom)
print()
print(paint(f"  Total duplicate groups: ", C.DIM) + paint(str(group_no - 1), C.BOLD, C.YELLOW))
csv_file.close()
success("Report saved → duplicates.csv")

# ═══════════════════════════════════════════════
#  INTERACTIVE DELETION
# ═══════════════════════════════════════════════
section("Resolve Duplicates", C.CYAN)

for idx, files in enumerate(duplicates.values(), start=1):
    print()
    print(paint(f"  ┌─ Group {idx} ", C.BOLD, C.BLUE) + paint("─" * (40 - len(str(idx))), C.BLUE))
    for i, file in enumerate(files, start=1):
        tag = paint(f"  [{i}]", C.BOLD, C.YELLOW)
        print(f"{tag} {paint(os.path.basename(file), C.WHITE)}")
    print(paint("  └" + "─" * 44, C.BLUE))

    choice = prompt("Enter number to KEEP (Enter = skip)")

    if choice.strip() == "":
        warn("Skipped.")
        write_log(f"SKIP: Group {idx} — no action taken")
        continue

    try:
        choice = int(choice)
        if 1 <= choice <= len(files):
            keep_file = files[choice - 1]
            keep_name = os.path.basename(keep_file)
            success(f"Keeping → {paint(keep_name, C.BOLD, C.GREEN)}")
            write_log(f"KEEP: {keep_name}")

            for i, file in enumerate(files):
                if i != (choice - 1):
                    file_name = os.path.basename(file)

                    # Move to trash
                    dest = os.path.join(TRASH_FOLDER, file_name)
                    shutil.move(file, dest)
                    warn(f"Moved to trash → {paint(file_name, C.YELLOW)}")
                    write_log(f"DELETE: {file_name} (moved to trash)")

                    # Delete from HDFS
                    hdfs_path = f"{HDFS_FOLDER}/{file_name}"
                    try:
                        subprocess.run(
                            ["hdfs", "dfs", "-rm", hdfs_path],
                            check=True,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL
                        )
                        success(f"Deleted from HDFS → {paint(file_name, C.CYAN)}")
                        write_log(f"HDFS DELETE: {file_name}")
                    except Exception:
                        error(f"HDFS delete failed → {paint(file_name, C.RED)}")
                        write_log(f"HDFS DELETE FAILED: {file_name}")
        else:
            error("Invalid choice — number out of range.")
            write_log(f"ERROR: Invalid choice '{choice}' for Group {idx}")
    except ValueError:
        error("Invalid input — please enter a number.")
        write_log(f"ERROR: Non-numeric input for Group {idx}")

# ── SUMMARY STATS ──
section("Smart Analytics Summary", C.YELLOW)

stats_w = 44
print(paint("  ┌" + "─" * stats_w + "┐", C.YELLOW))

def stat_row(label, value, val_color=C.CYAN):
    lbl = paint(f"  {label}", C.WHITE)
    val = paint(str(value), C.BOLD, val_color)
    inner = f" {label:<28}{value}"
    pad   = stats_w - 1 - len(f" {label:<28}{str(value)}")
    border = paint("│", C.YELLOW)
    return f"  {border} {paint(f'{label:<28}', C.WHITE)}{paint(str(value), C.BOLD, val_color)}{' ' * max(0, pad)}{border}"

print(stat_row("Total Files Scanned:",   total_files,             C.CYAN))
print(paint("  ├" + "─" * stats_w + "┤", C.YELLOW))
print(stat_row("Duplicate Groups:",       group_no - 1,            C.MAGENTA))
print(paint("  ├" + "─" * stats_w + "┤", C.YELLOW))
print(stat_row("Duplicate Files:",        duplicate_files,         C.RED))
print(paint("  ├" + "─" * stats_w + "┤", C.YELLOW))
print(stat_row("Storage Saved:",          f"{storage_saved:.2f} KB", C.GREEN))
print(paint("  └" + "─" * stats_w + "┘", C.YELLOW))

write_log(f"SUMMARY — scanned:{total_files} groups:{group_no-1} dupes:{duplicate_files} saved:{storage_saved:.2f}KB")

# ── DONE ──
print()
print(paint("  ╔══════════════════════════════════════╗", C.BOLD, C.GREEN))
print(paint("  ║          All done! Stay clean.       ║", C.BOLD, C.GREEN))
print(paint("  ╚══════════════════════════════════════╝", C.BOLD, C.GREEN))
print()
