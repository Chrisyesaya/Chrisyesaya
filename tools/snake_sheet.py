"""Puts the generated contribution snake on the white sheet of the profile page, with the same side margins."""
import re, sys
src, out = sys.argv[1:]
t = open(src).read(); head = re.search(r"<svg[^>]*>", t)[0]
x, y, w, h = map(float, re.search(r'viewBox="([^"]+)"', head)[1].split())
left, right = 0, w - 32                      # the grid itself starts at 0 and the file leaves 16 units on each side
x0 = left - (right - left) * .0524; W = (right - left) * 1.1048
new = re.sub(r'viewBox="[^"]+"', f'viewBox="{x0:.2f} {y:g} {W:.2f} {h:g}" preserveAspectRatio="none"', head)
new = re.sub(r'width="[^"]+"', f'width="{W:.0f}"', new, count=1)
open(out, "w").write(t.replace(head, new + f'<rect x="{x0-1:.2f}" y="{y:g}" width="{W+2:.2f}" height="{h:g}" fill="#fff"/>', 1))
