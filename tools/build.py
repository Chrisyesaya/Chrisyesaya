"""Draws every picture in assets/. The words of the profile live in README.md, not here.

    pip install -r tools/requirements.txt
    python tools/build.py
"""
import badges
import evening
import machines
import night

if __name__ == "__main__":
    for scene in (evening, machines, night):
        scene.draw(phone=False)
        scene.draw(phone=True)
    for folder, shelf in (("tech", badges.BADGES), ("links", badges.LINKS)):
        for name, badge in shelf.items():
            badges.draw(name, badge, folder)
