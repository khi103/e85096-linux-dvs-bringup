"""Make the ten printable, non-flashing DVS targets. No font or external images."""
from pathlib import Path

DOC=Path(__file__).resolve().parents[1]/'docs'
# Standard seven-segment notation. Fiducials and their key never encode the digit.
SEGMENTS=('abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg','abcdfg')
CENTRES=((50,36),(74,58),(74,102),(50,124),(26,102),(26,58),(50,80))
MARKS=((12,20),(88,20),(12,140),(88,140))


def blocks(digit):
    for x,y in MARKS:
        yield x,y,14,1
        yield x,y,6,0
    yield 31,20,9,1
    for name in SEGMENTS[digit]:
        x,y=CENTRES[ord(name)-97]
        for t in (-12,0,12):
            yield (x+t if x==50 else x),(y if x==50 else y+t),9,1


def pdf():
    objects=[b'<< /Type /Catalog /Pages 2 0 R /PageLayout /SinglePage >>',
             ('<< /Type /Pages /Count 10 /Kids ['+' '.join(f'{i} 0 R' for i in range(3,23,2))+'] >>').encode()]
    for digit in range(10):
        commands=['0 g 0 0 400 640 re f']
        for x,y,width,value in blocks(digit):
            commands.append(f'{value} g {4*x-2*width} {640-4*y-2*width} {4*width} {4*width} re f')
        data=('\n'.join(commands)+'\n').encode()
        objects.append(('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 400 640] '
                        f'/Resources << >> /Contents {4+digit*2} 0 R >>').encode())
        objects.append(f'<< /Length {len(data)} >>\nstream\n'.encode()+data+b'endstream')
    obj=bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
    offsets=[b'0000000000 65535 f \n']
    for i,body in enumerate(objects,1):
        offsets.append(f'{len(obj):010} 00000 n \n'.encode())
        obj.extend(f'{i} 0 obj\n'.encode()+body+b'\nendobj\n')
    end=len(obj)
    obj.extend(f'xref\n0 {len(offsets)}\n'.encode()+b''.join(offsets))
    obj.extend(f'trailer\n<< /Root 1 0 R /Size {len(offsets)} >>\nstartxref\n{end}\n%%EOF\n'.encode())
    return bytes(obj)


if __name__=='__main__':
    (DOC/'dvs-digits.pdf').write_bytes(pdf())
