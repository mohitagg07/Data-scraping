import pdfplumber

def search_name(fname, target):
    path = f'output/pdfs/{fname}'
    with pdfplumber.open(path) as pdf:
        for pidx, page in enumerate(pdf.pages):
            tables = page.extract_tables()
            for t in tables:
                for r in t:
                    if any(target.lower() in str(cell).lower() for cell in r if cell):
                        print(f"{fname} p.{pidx+1}: {r}")

print("=== Searching Akarsh ===")
for f in ['BU_9d1526cf_media_to_upload1787824253.pdf', 'BU_6f02ee2e_media_to_upload1788180811.pdf', 'BU_cd35c29b_media_to_upload1788158001.pdf', 'BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf']:
    search_name(f, 'Akarsh')

print("\n=== Searching Sandhya ===")
for f in ['BU_9d1526cf_media_to_upload1787824253.pdf', 'BU_6f02ee2e_media_to_upload1788180811.pdf', 'BU_cd35c29b_media_to_upload1788158001.pdf', 'BCU_fb165d0e_M.Com_Merit_List_-_BCU_Students.pdf']:
    search_name(f, 'Sandhya')
