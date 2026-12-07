import os
import shutil

src_dst = [
    (r"C:\$Recycle.Bin\S-1-5-21-1590635738-3572383135-184634835-1001\$R5JUQCI.xlsx", r"C:\Users\mohit\Downloads\sample  Bang North university  2026.xlsx"),
    (r"C:\$Recycle.Bin\S-1-5-21-1590635738-3572383135-184634835-1001\$RW6SXCK.xlsx", r"C:\Users\mohit\Downloads\without contact bang north university 2026.xlsx"),
    (r"C:\$Recycle.Bin\S-1-5-21-1590635738-3572383135-184634835-1001\$R1YP0LX.xlsx", r"C:\Users\mohit\Downloads\sample bang central university 2026.xlsx"),
    (r"C:\$Recycle.Bin\S-1-5-21-1590635738-3572383135-184634835-1001\$R0D42P7.xlsx", r"C:\Users\mohit\Downloads\without contact bang central degree 2026.xlsx"),
]

for s, d in src_dst:
    if os.path.exists(s):
        shutil.copy2(s, d)
        print(f"Restored: {d} ({os.path.getsize(d)} bytes)")
    else:
        print(f"Source not found: {s}")
