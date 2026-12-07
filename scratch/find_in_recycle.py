import os
import struct

rb = "C:\\$Recycle.Bin"
matched_files = {}

for sid in os.listdir(rb):
    sid_path = os.path.join(rb, sid)
    if not os.path.isdir(sid_path):
        continue
    try:
        files = os.listdir(sid_path)
    except Exception:
        continue
    
    for f in files:
        if f.startswith("$I"):
            info_path = os.path.join(sid_path, f)
            data_file = "$R" + f[2:]
            data_path = os.path.join(sid_path, data_file)
            try:
                with open(info_path, "rb") as bf:
                    raw = bf.read()
                # Check version (header is 8 bytes)
                orig_name = ""
                if len(raw) >= 28:
                    # Version 2 (Windows 10/11)
                    name_len = struct.unpack("<I", raw[24:28])[0]
                    orig_name = raw[28:28 + name_len * 2].decode("utf-16le", errors="ignore").rstrip("\x00")
                if not orig_name and len(raw) > 24:
                    # Version 1 fallback
                    orig_name = raw[24:].decode("utf-16le", errors="ignore").rstrip("\x00")
                
                orig_lower = orig_name.lower()
                if any(w in orig_lower for w in ["north", "central", "without contact", "sample bang"]):
                    exists = os.path.exists(data_path)
                    sz = os.path.getsize(data_path) if exists else 0
                    print(f"MATCH: {orig_name}")
                    print(f"  Data path: {data_path} (exists={exists}, size={sz})")
                    matched_files[orig_name] = data_path
            except Exception as e:
                pass

print(f"\nTotal matched files: {len(matched_files)}")
