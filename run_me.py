"""ERROR 404: protect the important bits more.   Open this file and press Run.

We send one photo twice over the same noisy channel, with the same number of bits:
  1. Equal protection: every bit-plane gets the same LDPC code.
  2. Our plan (UEP):   dynamic programming gives stronger codes to the important planes.
"""
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from codes import LDPC
from uep import allocate, ldpc_ber, ldpc_menu

# ---------------- Change these and press Run again ----------------
PHOTO = "flood"      # flood, collapse, fire, mars, cameraman, moon, coins
p = 0.10             # share of flipped bits: 0.02, 0.03, 0.05, 0.08, 0.10, 0.12, 0.15
# ------------------------------------------------------------------


def channel(bits):
    """Binary symmetric channel: flip each bit with probability p."""
    flips = np.random.random(bits.size) < p
    return bits ^ flips


def send(planes, plan):
    """Encode each bit-plane with its code, add noise, decode."""
    received, bits_sent, dropped = np.zeros_like(planes), 0, False
    for i, code in enumerate(plan):
        if code.name == "Drop":                  # not sent: fill with the middle value
            received[i] = 0 if dropped else 1
            dropped = True
            continue
        coded = code.encode(planes[i])
        bits_sent += coded.size
        received[i] = code.decode(channel(coded), p)
    return received, bits_sent


def psnr(a, b):
    """Image quality in dB. Higher is better."""
    mse = np.mean((a.astype(float) - b) ** 2)
    return 10 * np.log10(255 ** 2 / mse) if mse else np.inf


# Step 1: read the photo and split each pixel into 8 bits (row 0 = most important bit)
photo = np.array(Image.open(Path(__file__).parent / "images" / f"{PHOTO}.png"))
planes = np.unpackbits(photo.reshape(-1, 1), axis=1).T

# Step 2: choose a code for each bit-plane, at most 14 bits per pixel
equal_plan = [LDPC(896, 512)] * 8
our_plan = allocate(ldpc_menu(), ldpc_ber(p))    # minimise  sum of 4^q x error rate

print(f"\nPhoto: {PHOTO}    p = {p}\n\nBit-plane   Cost of an error   Equal            Ours")
for i, (a, b) in enumerate(zip(equal_plan, our_plan)):
    q = 7 - i
    print(f"    {q}       {4 ** q:>10,}         {a.name:<16} {b.name}")

# Step 3: send the photo with both plans and measure the quality
results = [("Original", photo)]
print()
for name, plan in (("Equal protection", equal_plan), ("Our plan (UEP)", our_plan)):
    received, bits_sent = send(planes, plan)
    image = np.packbits(received.T, axis=1).reshape(photo.shape)
    quality = psnr(photo, image)
    label = "exact copy" if np.isinf(quality) else f"{quality:.1f} dB"
    print(f"{name:<18} {bits_sent:,} bits sent    PSNR = {label}")
    results.append((f"{name}\n{label}", image))

# Step 4: show the three photos
fig, axes = plt.subplots(1, 3, figsize=(14, 6), num="ERROR 404")
for ax, (title, image) in zip(axes, results):
    ax.imshow(image, cmap="gray", vmin=0, vmax=255)
    ax.set_title(title, fontsize=17)
    ax.axis("off")
fig.suptitle(f"Same photo, same bit budget, {p:.0%} of bits flipped", fontsize=15)
plt.tight_layout(rect=(0, 0, 1, 0.95))
plt.show()
