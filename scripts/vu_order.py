"""Keep VU function and registry order reproducible across filesystems."""
import hashlib
import re

# Opaque program IDs only. The local compiler supplies all function bodies.
ORDER = (
    '2F272E07162E6BDD',
    '05D647508055C388',
    '5D0B28A344B57DCD',
    'C8F88B3BD48C9E76',
    '756B21D3E333C1A4',
    '8AD1DF220FC7E87C',
    '51C374A6686982A6',
    'BAF2019798667D46',
    '69E5FCF266A7527B',
    'ABE46620F0757B0B',
    '4DBFF74788D76F0C',
    '2E419519A2CCD908',
    'F442CE52D96A05AC',
    'B5FC07F3D789DED7',
    '78602A5B83FC5C94',
    '7B6F3FD151023587',
    '263C3D7D750BFFA5',
)
DIGESTS = {
    'vu1_000.cpp': '4688bd7d4161ff5fcb6b76fd6bbdae754d214fb4cdfd87bc13ffe6eab3501785',
    'vu1_table.cpp': 'f68883f011f76e80223a90de8aca638d869d791d7ea63b7c92b43420797e8e61',
}

def ordered(parts):
    by_id = {re.search(r'vu1_([A-F0-9]{16})',part)[1]:part for part in parts}
    if len(parts) != len(ORDER) or set(by_id) != set(ORDER):
        raise ValueError('Unexpected VU1 program set')
    return [by_id[k] for k in ORDER]

def normalize(folder):
    outputs = {}
    for name, sha in DIGESTS.items():
        path = folder / name
        text = path.read_text('ascii')
        if name == 'vu1_000.cpp':
            if not text.endswith('\n\n}\n'):
                raise ValueError('Unexpected VU1 namespace')
            parts = re.split(r'(?<=\n\n)(?=template <bool kSticky>|void vu1_[A-F0-9]{16}\()',text[:-2])
            result = parts[0] + ''.join(ordered(parts[1:])) + text[-2:]
        else:
            lines = text.splitlines(keepends=True)
            for prefix in ('void vu1_', '    {0x'):
                indices = [i for i,row in enumerate(lines) if row.startswith(prefix)]
                for i,row in zip(indices,ordered([lines[i] for i in indices])):
                    lines[i] = row
            result = ''.join(lines)
        data = result.encode('ascii')
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError('Unexpected generated '+name+'. Check the upstream revision and local VU inputs.')
        outputs[path] = data
    for path, data in outputs.items():
        if path.read_bytes() != data:
            path.write_bytes(data)
