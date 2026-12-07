import os

rb = "C:\\$Recycle.Bin"
if os.path.exists(rb):
    print("Recycle Bin exists!")
    for sid in os.listdir(rb):
        sid_path = os.path.join(rb, sid)
        if os.path.isdir(sid_path):
            try:
                files = os.listdir(sid_path)
                print(f"SID {sid}: {len(files)} files")
                for f in files:
                    fp = os.path.join(sid_path, f)
                    try:
                        sz = os.path.getsize(fp)
                        # Check header to see if it's zip/xlsx
                        with open(fp, "rb") as bf:
                            head = bf.read(4)
                        is_zip = head == b"PK\x03\x04"
                        print(f"  {f} ({sz} bytes) - is_zip={is_zip}")
                    except Exception as e:
                        print(f"  {f} - {e}")
            except Exception as e:
                print(f"Cannot read {sid}: {e}")
else:
    print("Recycle Bin not found.")
