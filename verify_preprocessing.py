"""Recreate the 256 x 256 reference from the bundled NASA source and check its pixels."""
from pathlib import Path
from PIL import Image
import numpy as np
from run import IMAGE_HASH, ROOT
import hashlib


def main():
    src=ROOT/'data/source/PIA24428_original.png'
    with Image.open(src) as im:
        assert im.size==(2048,1536),im.size
        prepared=im.convert('L').crop((256,0,1792,1536)).resize((256,256),Image.Resampling.LANCZOS)
    with Image.open(ROOT/'data/reference.png') as reference:
        assert np.array_equal(np.asarray(prepared),np.asarray(reference)),'preprocessing pixel mismatch'
    assert hashlib.sha256((ROOT/'data/reference.png').read_bytes()).hexdigest()==IMAGE_HASH
    print('Preprocessing verified: identical pixels; reference PNG SHA-256', IMAGE_HASH)


if __name__=='__main__':main()
