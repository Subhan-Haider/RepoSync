from pathlib import Path
import struct
import sys
import pefile

icon = Path('assets/Branchport.ico').read_bytes()
count = struct.unpack_from('<H', icon, 4)[0]
frames = set()
for i in range(count):
    length, offset = struct.unpack_from('<II', icon, 14 + i * 16)
    frames.add(icon[offset:offset+length])
if len(frames) != 10:
    raise SystemExit('Expected ten distinct Branchport icon sizes')
for path in sys.argv[1:]:
    with pefile.PE(path, fast_load=True) as pe:
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_RESOURCE']])
        resources = next(e for e in pe.DIRECTORY_ENTRY_RESOURCE.entries if e.id == 3)
        embedded = set()
        for entry in resources.directory.entries:
            for language in entry.directory.entries:
                data = language.data.struct
                embedded.add(pe.get_data(data.OffsetToData, data.Size))
        if not frames.issubset(embedded):
            raise SystemExit('Missing Branchport icon frames in ' + path)
        print('Verified ten Branchport icon sizes in', path)
